# 已知限制与技术决策记录

这份文档记录两类内容：一是工具画不出来的东西，二是做取舍时的理由。目的是让后来接手的人不用重新踩一遍坑。

---

## 1. tree-sitter 版本为什么锁死在 0.23.x

**现象**

在启用了代码完整性策略（WDAC / AppLocker / Smart App Control）的 Windows 机器上，安装 `tree-sitter>=0.25` 后导入即失败：

```
ImportError: DLL load failed while importing _binding:
应用程序控制策略已阻止此文件。
```

**排查过程**

1. 确认策略状态：

   ```powershell
   Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard |
       Select-Object CodeIntegrityPolicyEnforcementStatus
   ```

   返回 `2` 表示策略已**强制执行**（0=关闭，1=仅审计）。

2. 排除"所有原生扩展都被拦"的可能：另外安装 `orjson`（同样含 `.pyd`），导入完全正常。说明不是一刀切，而是针对特定二进制。

3. 降级验证：`tree-sitter==0.23.2` + `tree-sitter-c==0.23.4` 导入和解析均正常。

**结论**

`tree-sitter` 0.25+ 的 wheel 里的 `_binding.cp3xx-win_amd64.pyd` 没有可信签名，被策略拦截。

**处置**

- `pyproject.toml` 中对两个包做 `==` 精确锁定。
- 若将来必须升级，先在目标机器上跑通这条命令再改版本：

  ```bash
  python -c "from tree_sitter import Language, Parser; import tree_sitter_c; \
             print(Parser(Language(tree_sitter_c.language())).parse(b'void f(){}').root_node.type)"
  ```

  输出 `translation_unit` 才算通过。

---

## 2. 只做语法解析，不做语义分析

**决策**：不使用 libclang，不使用 pycparser，只走 tree-sitter 的语法树。

**理由**

车载电源固件的代码里有大量非标准结构，会让语义级解析器直接罢工：

```c
__interrupt void isr_adc(void)              // TI C2000
{
    #pragma CODE_SECTION(isr_adc, ".isr")   // TI/英飞凌
    __attribute__((ramfunc))                // GCC
    uint16_t raw = ADC_RESULT;              // 厂商寄存器宏
    __asm(" NOP");                          // 内联汇编
}
```

libclang 要求 `-I` 头文件路径齐全、所有宏有定义，缺一个就整段 AST 失败。pycparser 要求先 `cpp` 预处理，预处理完又会因为 `#pragma` 残留而崩。

而流程图只需要**语句的嵌套结构**，不需要知道 `ADC_RESULT` 是什么类型。tree-sitter 遇到不认识的东西会插一个 ERROR 节点继续往下走，这对我们的需求刚好够用且更稳。

**代价**

看不到宏里的控制流。比如：

```c
#define CHECK(x) do { if (!(x)) goto fail; } while (0)
```

图上只有一个 `CHECK(...)` 处理框，看不到里面的 `if`。

这个代价是**可以接受**的，因为 review 控制环时，宏的展开细节通常在别的地方看，流程图要的是整体骨架。

---

## 3. 短路求值不展开

```c
if (a && b && c) { ... }
```

严格的控制流图会拆成三个判断节点：

```
a? --T--> b? --T--> c? --T--> body
```

本工具画成单个菱形，标签是 `a && b && c`。

**理由**：算法代码里 `if (vout > OVP && iout < OCP && !fault)` 这种条件极常见，拆开后菱形会排成一条长链，图宽到没法看，而信息量没有增加。

---

## 4. break / continue 不产生独立节点

`break` 和 `continue` 被解析成一条指向汇合点的边（虚线），而不是一个写着 "break" 的矩形框。

**理由**：一个 5 分支的 switch 加 5 个 break 框，图上会多 5 个零信息量的节点。

**副作用**：如果 `break` 前面有条件判断，那条虚线起点是判断节点而非 break 语句本身，源行号指向条件所在行。

---

## 5. 无 else 的 if 需要汇合点

```c
if (a) { x = 1; }
y = 2;
```

假分支也必须落到 `y = 2` 之前，所以会插入一个小的汇合节点（图上是一个小圆点）。

这些点看起来像噪音，但删掉它们会导致图在语义上不完整 —— 假分支的边会直接悬空或错误地指向别处。

---

## 6. 画不出来的结构

| 结构 | 表现 |
|---|---|
| Duff's device（`switch` 里嵌 `case` 在循环内） | 退化成一个普通 switch，控制流不准 |
| 函数指针调用 | 当成普通处理语句，不追踪目标 |
| `setjmp` / `longjmp` | 不可见，当成普通函数调用 |
| 计算跳转（`goto *ptr`） | 退化成普通节点，无目标边 |
| 宏内部的 `goto` | 不可见 |
| C++ / C# / Rust | 不支持，只解析 C |

---

## 7. diff 的匹配规则与失效场景

`cflowchart diff` 对齐两个版本的方式是"按语句文本做 LCS"，然后比较分支点的出边。
这决定了它在哪些情况下给不出有用结果：

| 场景 | 结果 | 说明 |
|---|---|---|
| 整体缩进、加注释、上下插无关代码 | 无差异 | 行号不算差异，这是设计目标 |
| `x > 5` → `x > 9` | `~` 文本变了，结构未变 | `--fail-on flow` 不拦 |
| 给某个分支里加一条语句 | `+` 新增，结构未变 | 见下面的取舍说明 |
| 删掉一个 `if`、多一个 `else`、多一个 `case` | 结构变了 | `--fail-on flow` 会拦 |
| 两个语句对调 | 结构变了 | 分支去向变了 |
| 整个函数重写 | 一片 `-` 一片 `+` | 文本 diff 更合适，这里帮不上 |
| 变量改名 | 每处都是 `~` 文本变了 | 按文本匹配，改名等于换语句 |
| 语句文本相同但出现多次（如两个 `return 0;`） | 可能对错位置 | LCS 会选最长公共子序列，重复语句定位不唯一 |

**为什么"给分支里加一条语句"不算结构变化**：图的分支点数量、T/F 去向都没变，
变化的是一条分支上执行的语句 —— 这一条已经作为 `+` 单独列出来了。
如果把"分支上的语句变了"也算结构变化，那么任何一次插入都会让它上下所有判断节点一起变红，
`--fail-on flow` 就退化成"任何改动都拦"，失去意义。

如果你们希望"分支体被改动"也拦，判断依据是 diff 输出里有没有 `+` / `-` 落在 decision 的子树内，
这个能力目前没有实现。

---

## 8. 图太大怎么办

节点超过约 60 个时，单页图会非常宽。

建议顺序：

1. `--stats` 先看规模，确认是不是函数本身就该拆分
2. 出 SVG（矢量，可无限缩放）而不是 PNG
3. `--wrap 30` 减小标签宽度，能显著压缩图的横向尺寸
4. 用 `-F json` 拿结构化数据，接自己的可视化

如果一个大函数本身逻辑就复杂到画不清，这通常是有价值的信号 —— 该拆函数了。

---

## 9. 分发形态各自的边界

| 形态 | 边界 |
|---|---|
| `cflowchart.exe` | 单文件 PyInstaller 包，启动要解压到临时目录，首屏约 1–2 秒；只支持 Windows x64 |
| wheel | 平台无关，但依赖 `tree-sitter` 的预编译轮子，目标 Python 版本太新（如 3.14 刚发布时）可能只有源码包 |
| Docker 镜像 | 基于 `python:3.12-slim`；tree-sitter 0.23.2 在 3.12 有 manylinux 轮子，换到 3.13 就需要编译器 |
| 单文件 HTML | 只读，不能在页面上改代码；文件约 3.3 MB（Mermaid 内联） |

### 被应用程序控制策略拦下的 exe

启用了 WDAC / AppLocker 的 Windows 机器会拒绝任何未签名的可执行文件：

```
应用程序控制策略已阻止此文件。 (WinError 4551)
```

这不是打包出错，是策略按签名判断的结果，换个目录、换个用户都一样。
两条可用的路：

1. `pip install cflowchart-0.7.0-py3-none-any.whl` —— 用已签名的 `python.exe` 加载同一套代码
2. 直接用源码：`python -m cflowchart.cli serve`

界面和命令行行为完全一致，因为 exe 里跑的本来就是这份代码。

### exe 里没有 Graphviz

`-F svg` 靠外部 `dot` 二进制，没有被塞进 exe（Graphviz 本体约 20 MB，且多数机器装着）。
没装时程序会打印安装命令，并提示改用 `-F html --inline-mermaid`（自带 Mermaid、离线可看）。
`-F dot` / `-F mermaid` / `-F html` / `serve` 都不需要 Graphviz。
