<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>把 C 函数源码直接变成标准 ISO 5807 流程图。</strong>
  <br />
  <em>不需要能编译通过，不需要头文件，不需要宏定义 —— 丢一个 <code>.c</code> 文件进去就能出图。</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-开发与发布"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja-JP.md">日本語</a> | <a href="README.ko-KR.md">한국어</a> | <a href="README.es-ES.md">Español</a> | <a href="README.tr-TR.md">Türkçe</a> | <a href="README.ru-RU.md">Русский</a> | <a href="README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="../docs/images/web_ui.png" alt="cflowchart 实时编辑界面：左侧 C 代码，右侧流程图，下方接口变量表" width="880" />
</p>

---

**接手一个两万行的充电机工程，保护逻辑埋在层层 `if` 和一片 `goto cleanup` 里，从哪开始看？**

cflowchart 为车载电源、充电机、电机控制这类以 C 为主、控制流复杂、大量使用 `goto cleanup` 与状态机 `switch` 的嵌入式固件而生。它用 tree-sitter 做**容错语法解析**，只取语句结构、不做语义分析：代码带编译器扩展照样解析，未定义宏无影响，语法有错局部跳过、其余照常出图。

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **目标不是画一张看着复杂的图 —— 而是一张能一眼看清「分支怎么走、变量从哪来、改完动没动控制流」的图。**

<p align="center"><sub>
<a href="#-功能">功能</a> · <a href="#-效果">效果</a> · <a href="#-快速开始">快速开始</a> · <a href="#-实时编辑代码与流程图联动">实时编辑</a> · <a href="#-对比两个版本diff">控制流 diff</a> · <a href="#-命令行与-python-api">用法</a> · <a href="#-架构">架构</a> · <a href="#-已知限制">限制</a> · <a href="#-路线图">路线图</a>
</sub></p>

---

## ✨ 功能

> [!TIP]
> 只想先看长什么样？跳到[效果](#-效果)；准备上手，直接看[快速开始](#-快速开始)。

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 容错解析，不要求能编译</h3>
      <p>tree-sitter 只读语句结构：<code>__interrupt</code>、<code>#pragma CODE_SECTION</code>、<code>__attribute__</code>、未定义宏、写到一半的语法都能出图，不会整段失败。</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 实时编辑，代码与流程图联动</h3>
      <p>左边写代码，右边即时出图，输入停下 260 ms 重算；点任意节点跳到源码行。语法没写完时保留上一张好图，不崩。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 接口变量表</h3>
      <p>列出形参、函数外变量与返回值，逐个标「输入 / 输出 / 读写」；代码和流程图同步上色。判定由三张规则表驱动，方向和类型还能手动改。</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8：跟着一个变量走</h3>
      <p>光标停在变量上按一下，代码区同名标识符套琥珀环，流程图提到它的节点保留原色 + 琥珀边框，其余淡出；Esc 退出。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 控制流 diff，不只看文本改了哪行</h3>
      <p>对齐语句后比较每个分支点的出边，判断这次改动是「只改了阈值」还是「动了保护结构」；<code>--fail-on flow</code> 可当 PR 门禁。</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 三种交付形态</h3>
      <p>Windows 免安装 exe + 启动器、Docker / wheel 部署、单文件 HTML（可内嵌 Mermaid 离线看）。纯本地，代码不出机器。</p>
    </td>
  </tr>
</table>

---

## 🧭 效果

**goto 统一错误处理** —— 车载代码里最常见的保护逻辑写法，三条 `goto` 汇聚到 `shutdown` 标签：

<details>
<summary>展开流程图（长图）</summary>

![goto cleanup](../docs/images/example_goto.png)

</details>

**switch 状态机** —— 含空 case 的 fallthrough 连线：

![switch state machine](../docs/images/example_switch.png)

**do-while 重试循环** —— 含 `break` 提前退出：

<details>
<summary>展开流程图（长图）</summary>

![do-while retry](../docs/images/example_do_while.png)

</details>

**嵌套 if/else-if 的 PI 调节器**：

<details>
<summary>展开流程图（长图）</summary>

![PI regulator](../docs/images/example_pi_loop.png)

</details>

---

## 🚀 快速开始

### 1. 拿到它：三种形态

| 你要做什么 | 拿这个 | 需要什么 |
|---|---|---|
| 自己电脑上用，双击就开 | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64；exe 免依赖，`start-web.bat` 要 Python 3.10+ |
| 部署到服务器、局域网共享 | `cflowchart-0.7.1-web.zip` | Docker，或 Python 3.9+ |
| 只把一张图发给别人看 | `-F html --inline-mermaid` 出的单文件 HTML | 只要浏览器 |

都在 [Releases](https://github.com/CallGuodg/cflowchart/releases) 页面，附带 `SHA256SUMS.txt`：

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Windows 包（exe + 启动器）

解压得到一个文件夹，里面有两个入口，任选其一：

| 入口 | 起什么 | 依赖 | 会被安全策略拦吗 |
|---|---|---|---|
| `cflowchart.exe` | 本地服务 + 浏览器 | 无（自带 Python） | **会**，见下方说明 |
| `start-web.bat` | 同上，参数、界面完全一致 | Python 3.10+ | 不会 |

不知道选哪个就双击 `start-web.bat`。它会按顺序找当前 Python 里已装的同版本包、同目录的 wheel、旁边的源码树，然后用 `python -m cflowchart.cli serve` 起服务。

exe 自带解释器，方便的是没装 Python 的机器；命令行用法在同一目录下：

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

第一次用先跑自检，它会告诉你三件可能出问题的事（内置界面资源、C 解析器、Graphviz）到底通不通：

```bat
cflowchart.exe doctor
```

```text
cflowchart   0.7.1
python       3.13.14  (frozen bundle)
platform     win32
web assets   ok  (C:\Users\you\AppData\Local\Temp\_MEIxxxx\cflowchart\web_assets, mermaid 3.2 MB)
parser       ok  (tree-sitter 0.23.2, tree-sitter-c 0.23.4; 6 nodes from a one-line function)
graphviz     not found  -- only -F svg needs it; -F mermaid, -F html and `serve` work without it
```

exe 是单文件、免安装、不写注册表，删掉文件就算卸载。

> [!WARNING]
> **双击 exe 弹「智能应用控制已阻止可能不安全的应用」怎么办**
>
> 这台机器开了 Windows 11 的 Smart App Control，且处于强制模式。它在内核层
> 只放行「有签名 + 有微软信誉」的可执行文件，**未签名的一律拦，包括本机刚
> 编译出来的**；没有白名单、没有排除项。改文件名、换目录、加杀软例外、
> 右键「解除锁定」、以管理员运行，全都不起作用。
>
> 解决办法：用 `start-web.bat`，或 `pip install` 那个 wheel。同一份代码、
> 同一个 Web UI、同样的参数，只是走 `python.exe`（已签名）加载，不受该策略
> 约束。关闭 Smart App Control 也能解决，但**一旦关闭只能重装系统才能再开**，
> 公司电脑通常也不允许，不建议为内部工具动它。

### 3. 部署 Web UI

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

打开 `http://<服务器地址>:8765/`。包里带一个平台无关的 wheel，没有 Docker 的机器直接：

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

局域网共享、systemd 服务、Nginx 反代与安全边界，见包内 `DEPLOY.md`。

### 4. pip 安装（任何平台）

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. 从源码

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

装完 `cflowchart` 提示找不到命令，是 Python 的 `Scripts` 目录不在 PATH：

```bash
# 方式一：用模块方式调用，永远可用
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# 方式二：把 Scripts 目录加进 PATH（Windows 下形如）
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. 出 SVG 需要 Graphviz

`-F dot` / `-F mermaid` / `-F html` / `serve` 都不需要它；只有 `-F svg` 要把 DOT 光栅化：

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

装在默认位置但忘了勾选"加入 PATH"也能找到：程序会自己查
`%ProgramFiles%\Graphviz\bin`、`%LOCALAPPDATA%\Programs\Graphviz\bin`、
`/opt/homebrew/bin`、`/usr/local/bin`。

> [!NOTE]
> **依赖版本已锁定**：`tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`。
> 0.25 以上版本的 wheel 带一个未签名的原生扩展，在启用代码完整性策略（WDAC）的 Windows 机器上会报
> `DLL load failed ... 应用程序控制策略已阻止该文件`。原因和排查过程见 [docs/limitations.md](../docs/limitations.md)。

---

## 🖥 实时编辑：代码与流程图联动

```bash
python -m cflowchart.cli serve      # 自动打开 http://127.0.0.1:8765/
cflowchart serve -p 8800 --no-browser
```

左边写代码，右边即时出图，**改一个字符图就跟着变**（输入停止 260 ms 后重算）。

- **粘贴即用**：整段函数可以，光粘函数体也行（自动包一个合成函数）
- **多函数切换**：右上角下拉框自动列出文件里所有函数
- **点图跳源码**：点任意节点，编辑器跳到并选中它对应的那几行（这是 IR 里带源码行号带来的直接收益）
- **语法没写完也不崩**：解析失败时保留上一张好图，状态栏报错，继续输入会自动恢复
- **离线可用**：Mermaid 由本地服务提供，不连外网
- **纯本地**：只监听 `127.0.0.1`，代码不上传、不落盘，刷新后靠 localStorage 恢复上次内容
- **两种刷新方式**：`自动`跟随输入，`手动`改完再刷新并把差异画在图上（下一节）
- **接口变量表**：函数下方列出所有跨越函数边界的变量——形参、文件级 / 外部变量、返回值，
  逐个标方向与类型，代码和流程图同步上色，见下
- **表和图都能改**：类型与方向是下拉菜单，改完立刻同步到代码高亮和流程图（记在本地，下次还在）
- **`Shift+F8` 跟着变量走**：光标停在某个变量上按一下，代码区和流程图同时把它标出来

### 接口变量：谁进来、谁出去

函数下方那张表回答的是一个具体问题：**这个函数到底改了哪些调用方看得见的东西**。

只看形参是不够的。控制代码里大量接口是文件级状态（`g_duty`、`g_fault`、CAN 缓冲），
一个二十行、没有参数的 task 照样读三个全局量、写两个。所以判据有两条：

1. **是不是这个函数自己定义的** —— 不是（形参也为「不是」，但单独归类），就可能是接口；
2. **函数体到底读它还是写它** —— 决定方向，不是看它是不是指针。

| 写成什么样 | 判定 | 理由 |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | 输出 | 只有指针才能这么写，改的是调用方的内存 |
| `*acc += 1` / `(*p)++` | 读写 | 先读后写，所以既是输入也是输出 |
| `p = q` / `c.f = x`（形参） | 不动调用方 | 改的是局部副本，会在说明列标出 |
| `g.f = x`（文件级变量） | 输出 | 同一份共享状态，别的函数读得到 |
| 只出现在右侧、条件里 | 输入 | |
| 一次都没出现 | 未使用 | 多半是重构剩下的参数 |

「来源」列区分三种：`参数`、`文件级`（这段代码里能找到它的声明，类型一并填上）、
`外部`（声明不在这儿，类型显示 `—`）。返回值单独一行，说明列写清它来自哪几行、哪个表达式。

以下不算接口变量：函数调用名、局部变量（含 `for (int i = ...)`）、结构体成员名、标签、
全大写常量与 `#define`（`OCP_LIMIT` 是限值不是信号）。把指针地址交给别的函数时，
方向不猜，只标注「地址传给 `Adc_Read()`，可能被写」。

颜色在三个地方一致：代码里浅蓝底 = 输入、浅绿底 = 输出、蓝底加绿下划线 = 读写；
流程图里引用到这些变量的节点用同样的填充与边框；表格里的标签同色系。点表格任意一行，
编辑器跳到它出现的行。右侧「复制表格」给的是制表符分隔，可直接粘进 Excel；「MD」给
Markdown 表格，贴进文档或 PR。

> [!NOTE]
> 这是语法层的判断，不是类型检查，也不是调用图：把指针传给**别的函数**再由它写回，
> 这里看不见，只能标注地址外传。`struct` 按值传参的成员赋值算局部修改，因为调用方拿不到。

#### 判错了怎么办：改一张表

判定规则没有散落在 `if` 里，而是三张表，都在 `src/cflowchart/interface.py` 开头：

| 表 | 管什么 |
| --- | --- |
| `CANDIDATE_RULES` | 哪些名字根本不进表：形参、函数内定义、宏、全大写常量、被调函数 |
| `WRITE_FORMS` / `LOCAL_FORMS` | 赋值左边长什么样算「写到调用方内存」，什么只动本地副本 |
| `DIRECTION_RULES` | 证据 → 方向，从上往下取第一条命中，最后一条兜底「未使用」 |

加一条规则 = 往表里加一行。扫描器、网页上的表格、「规则」面板读的是同一批对象，
所以不会出现文档说一套、代码做另一套。界面上点「规则」看到的正是这三张表（含优先级顺序）。

#### 类型和方向可以改

规则表是启发式，读代码的人常常比它清楚。表格里的 `类型` 和 `方向` 两列都是下拉菜单：

- 方向：输入 / 输出 / 读写 / 未使用，外加「↺ 恢复推断（读写）」回到工具的判断；
- 类型：基本类型、定宽整数、指针三组常用写法，外加「自定义…」；
- 改动按函数存进 localStorage：下次敲字、下次打开页面都还在；改过的格子带 `●`，
  说明列写「方向人工指定（推断为读写）」，原始判断不丢；
- 方向一改，请求带上 `overrides` 重新出图 —— 代码高亮和流程图填充一起变，
  不会出现表里写「输入」、图上还是绿色；
- 类型只是给人看和导出的标签，不参与任何分析；
- `return` 那一行不给改：方向就是函数签名定死的输出。

#### Shift+F8：跟着一个变量走

光标停在变量上按 `Shift+F8`（或点代码区右上角的「⌖ 高亮」）：代码区里所有同名标识符
套上琥珀色圈，流程图里提到它的节点保留原色并加琥珀边框，其余节点淡出；标题栏出现
`g_duty · 代码 4 · 图 4 · Esc`。再按一次或按 `Esc` 取消。匹配按整词（`out` 不会点亮
`outer`），只作用在当前函数范围内；如果高亮的位置不在视野里，会自动滚过去。

### 改完代码，按 ⟳ 刷新看差异

真实用法很少是"一边打字一边盯图"，更多是：改完一版，回头确认**这次有没有动到分支**。
所以界面上有两个模式：

| 模式 | 行为 |
|---|---|
| 自动（默认） | 停止输入 260 ms 后重算，图始终是当前代码 |
| 手动 | 不自动重算；改完按 `⟳ 刷新`（或 `Ctrl+Enter`）重绘，并把与基线的差异**直接画在这张图上** |

![web diff](../docs/images/web_diff.png)

- 绿色 = 新增语句，琥珀 = 语句文本变了，虚线红框 = 基线里有、现在已删除的语句
  （删掉的语句在新图里没有位置，所以单独放在一个带标题的虚线区里，而不是悄悄消失）
- 底部条给出计数和结论：「控制流已改变」/「仅语句文本变化」/「与基线一致」
- 点计数标签跳到对应节点（同类多处时连续点会轮换），点「明细」逐条列出改动，再点行直接定位节点并选中源码
- 「⚑ 基线」把当前代码重新定为起点；否则基线一直是进手动模式时看到的那一版，越改差异越累积
- 还没刷新时标题栏出现「未刷新」、图整体变淡 —— 宁可显示一张旧的图，也不假装它是最新的

为什么不并排两张图给人用眼睛比：并排能看出"哪里不一样"，但看不出"分支还在不在"。
把差异画在同一张图上，少一次对照，也多一个必须解释清楚的结论（控制流到底变没变）。

### 单文件 HTML 也能离线

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB，Mermaid 走 CDN
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB，无网可看
```

默认走 CDN 是为了文件小；内网和产线机器上用 `--inline-mermaid` 把 Mermaid 打包进去，双击就能看。

---

## 🔀 对比两个版本：diff

代码 review 时真正要回答的问题不是"改了几行"，而是**分支结构有没有变**。
阈值从 48.0 V 改到 46.0 V、悄悄少一个保护判断，在文本 diff 里看起来一样小，但完全不是一回事。

![control-flow diff](../docs/images/diff.png)

```bash
cflowchart diff examples/protection_v1.c examples/protection_v2.c
```

```
--- examples/protection_v1.c  run_protection  (17 nodes, 2 branches)
+++ examples/protection_v2.c  run_protection  (24 nodes, 4 branches)
summary: +6 -0 ~1 (1 text, 0 branch) | nodes 17 -> 24 | branches 2 -> 4
control flow: CHANGED

  old  new  kind      change
+ -    L20  process   static uint8_t ovp_cnt = 0  [added]
~ L21  L22  decision  vout_mv > 46000  (was: vout_mv > 48000)
+ -    L23  decision  ++ovp_cnt >= 2  [added]
+ -    L28  process   ovp_cnt = 0  [added]
+ -    L31  decision  temp_dc > 900  [added]
```

| 输出 | 用途 |
|---|---|
| `-F text`（默认） | 终端与 CI 日志，一行一个变动，带旧/新行号 |
| `-F html` | 左右并排的前后对比图，节点按 added / removed / changed 着色 |
| `-F mermaid` `-F dot` `-F svg` `-F json` | 贴 PR 评论、喂给别的工具 |

```bash
# 分支结构变了才返回 1，只改阈值不拦
cflowchart diff old.c new.c --fail-on flow

# 任何差异都返回 1
cflowchart diff old.c new.c --fail-on change

# 和 git 配合（历史版本从 git 里取）
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### 怎么区分"改文本"和"改结构"

两步，都在 CFG 上做：

1. **先按语句文本对齐**（LCS）。所以行号整体平移、上下补注释、别处插几行，都不影响对应关系。
2. **再比较每个分支点的出边**（T / F / case 的走向）。只有一个后继的语句不比"下一条是哪句"，
   因为那只说明旁边插了行，不代表控制流变了 —— 这一条是误报的主要来源，也是最难做对的地方。

分类只有四种：`+` 新增、`-` 删除、`~` 文本变了、`~` 分支去向变了。最后一行给出结论：
`control flow: CHANGED` 还是 `unchanged`。

有一个容易搞错的地方：**条件被换成另一个条件**，和**同一个条件改了阈值**，图的形状一模一样，
区别只在条件文本，所以靠相似度分开：

| 变化 | 相似度 | 判为 |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | 同一句改了阈值：文本变化，不算结构变化（`--fail-on flow` 不拦） |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | 删掉一条分支 + 新增一条：结构变化 |

阈值定在 0.7：短条件共享的语法（`> `、`.0f`）太多，用 0.5 会把"换了保护条件"误报成"改了个数"，
而这正是这套工具最不能漏的一类改动。

---

## 🚫 为什么不用现成工具

| 工具 | 问题 |
|---|---|
| Doxygen + graphviz | 出的是调用图，不是函数内部流程图 |
| cflow | 文本式调用树，不出图 |
| 各类在线 AI 工具 | 图不可复现、结构经常出错、代码出去了 |
| libclang 系方案 | 要求代码能完整编译；TI C2000 的 `__interrupt`、`#pragma CODE_SECTION`、英飞凌 `__attribute__` 一遇上就整段失败 |

本工具用 tree-sitter 做**容错语法解析**，只取语句结构，不做语义分析：

- 代码带编译器扩展 → 照样解析
- 有未定义宏 → 无影响
- 语法有错 → 局部跳过，其余照常出图

---

## 🌐 支持的控制流

| 结构 | 状态 | 备注 |
|---|---|---|
| `if` / `else if` / `else` | ✅ | 带 T/F 分支标签 |
| `for` | ✅ | 初始化、条件、步进分离 |
| `while` | ✅ | 回边正确 |
| `do-while` | ✅ | 条件在循环体之后 |
| `switch` / `case` / `default` | ✅ | **含空 case 的 fallthrough** |
| `break` / `continue` | ✅ | 正确绑定到最近的循环或 switch |
| `goto` / 标签 | ✅ | 支持前向与后向跳转，多 goto 汇聚 |
| `return` | ✅ | 多个 return 共用一个出口 |
| 嵌套组合 | ✅ | break 在 switch 内不误连到外层循环 |
| 注释 | ✅ | 自动忽略，不产生节点 |
| 裸语句块 | ✅ | 只粘贴函数体也能出图 |
| 编译器扩展关键字 | ✅ | 容错跳过 |

---

## 🎛 命令行与 Python API

### 命令行

```bash
# 列出文件里所有函数
cflowchart motor.c -l

# 默认输出 DOT 到 stdout
cflowchart motor.c

# 指定函数，出 SVG
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# 出可交互的单文件网页（Mermaid 走 CDN，文件 3 KB）
cflowchart motor.c -f isr_adc -F html -o isr.html

# 内网/产线机器：把 Mermaid 打包进 HTML，无网也能看
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# 打开实时编辑界面
cflowchart serve

# 整个文件所有函数批量出图
cflowchart motor.c -a -F svg -o out/

# 直接分析粘贴的代码片段
cflowchart - -F mermaid < snippet.c

# 结构自检：检查孤立节点、缺失出口等
cflowchart motor.c -f ctrl_loop --check --stats

# 装好后自检：资源、解析器、Graphviz 是否就绪
python -m cflowchart.cli doctor

# 对比两个版本：分支结构变没变
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| 参数 | 说明 |
|---|---|
| `-f, --function` | 目标函数名 |
| `-i, --index` | 按序号选择函数，默认 0 |
| `-l, --list` | 列出所有函数定义 |
| `-a, --all` | 全部函数批量出图（需配合 `-o`） |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | 输出文件或目录 |
| `--check` | 报告图结构问题 |
| `--stats` | 打印节点和分支统计 |
| `--wrap` | 标签换行宽度 |
| `--splines` | 连线走线方式，默认 `polyline` |
| `--inline-mermaid` | `-F html` 时把 Mermaid 内嵌进页面（离线可用，约 3.3 MB） |
| `serve` | 子命令：启动实时编辑界面（`-p` 端口 / `--host` / `--no-browser`） |
| `diff` | 子命令：对比两版函数的控制流（见上一节） |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# 每个节点都带源码行号，可回跳定位
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 设计取舍

这几条是刻意的决定，不是没做完：

**1. 宏不展开。**
`duty = MAX(a, b);` 在图上就是一个"调用 MAX"的处理框，而不会展开成三元表达式。
理由：工程师 review 控制环时，需要的粒度就是"调用了 MAX"，展开反而不可读。

**2. 短路求值不拆分。**
`if (a && b && c)` 画成一个菱形显示完整条件，不是三个嵌套菱形。
严格 CFG 会拆成三个判断节点，但那样的图没法看。

**3. `break` / `continue` 不单独画节点。**
直接从分支边缘连到汇合点（虚线），避免图上多出一堆只写 `break` 的框。

**4. 无 `else` 的 `if` 会有一个小圆点汇合节点。**
这是结构正确的必要条件 —— 假分支总得有个落点。它很小，不抢视觉。

**5. 默认 `polyline` 走线，不是 `ortho`。**
正交走线看起来更"工程"，但实测标签会被推到空白处、线段会穿过方框。`--splines ortho` 可切回。

---

## 🔧 架构

核心资产是中间那层 CFG，不是画图。加新的输出格式（PlantUML、draw.io、Visio XML）只需要写一个 renderer，不碰分析代码；
Web 界面同理，它只是又一个 CFG 的消费者 —— 浏览器里不做任何 C 解析，所以界面永远不可能和命令行得出不同的图。

```
C 源码
  │
  ├─ parser.py      tree-sitter 解析，定位函数定义
  │                   ↓
  ├─ ir.py          CFG 数据模型（Node / Edge，每个节点带源码行号）
  │                   ↓
  ├─ cfg.py         AST → CFG 递归下降构建
  │                   · break/continue 延迟解析（目标节点尚未创建）
  │                   · goto 目标预扫描（支持前向跳转）
  │                   ↓
  ├─ interface.py   函数边界：哪些变量进、哪些出（三张规则表 + 语法扫描）
  │                   · CANDIDATE_RULES  谁不算接口
  │                   · WRITE_FORMS      哪种赋值写到调用方
  │                   · DIRECTION_RULES  证据 → 方向，表驱动
  │                   ↓
  ├─ diff.py        两个 CFG 的结构对比（语句对齐 + 出边比较）
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         本地 HTTP 服务：POST /api/render → Mermaid + 节点行号
                    （带 baseline 时先用 diff.py 对比，把差异一起画进图里；
                      带 overrides 时先改方向再上色；GET /api/rules 给出规则表）
                    web_assets/ 前端（无框架、无构建步骤）+ 本地 Mermaid 包

packaging/          分发层，不参与运行时
  ├─ cflowchart.spec  PyInstaller onefile 配置（图标、版本信息、资源收集）
  ├─ build.py         一次构建全部产物 + 校验归档内容
  ├─ Dockerfile       Web UI 镜像（python:3.12-slim，非 root，健康检查）
  └─ DEPLOY.md        部署手册：Docker / systemd / 局域网 / 安全边界
```

**静态解析与展示严格分层**：parser / ir / cfg / interface / diff 是确定性的静态分析，同一段代码每次得到同一张图；
renderer 和 Web UI 只是消费者。浏览器里不做任何 C 解析，所以界面永远不可能和命令行得出不同的图。

---

## ⚠ 已知限制

- **不展开宏**，所以 `#define` 里的控制流不可见。
- **`goto` 标签只在同一函数内解析**，跨函数自然不支持（C 也不允许）。
- **`switch` 里嵌套 `case` 在 `if` 内部**（Duff's device 之类）会退化处理。
- **函数指针调用、内联汇编**当作普通处理语句。
- **超长函数**（几百个节点）出的图会很宽，建议先用 `--stats` 看规模。
- 复杂图建议出 SVG 后在看图工具里缩放，而不是 PNG。
- **Web 界面的面板宽度不持久保存于服务端**，只存在浏览器 localStorage 里；换浏览器要重新拖一次。
- **Web 界面一次只画一个函数**，多函数请用下拉框切换或用 `-a` 批量出图。
- **Web 的对比基线只活在当前标签页里**：代码本身存 localStorage，基线不存（它可能很大），刷新页面即作废；
  基线也跟着函数走，切函数就清空。
- **diff 按语句文本对齐**：整段重写（比如换了一个实现思路）会显示成「一片删除 + 一片新增」，而不是逐行改动 —— 这种情况看文本 diff 更合适。
- **diff 的「分支去向变了」只对真实分支点做判断**：给某个分支里加一条语句，算「新增一条语句」，不算「分支变了」。这是刻意压掉误报的结果，判断依据是 `--fail-on flow` 该不该拦住这次合并。

---

## 🤝 开发与发布

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162 个测试用例，覆盖每个容易出错的形状，以及开发中修掉的真实 bug（`goto` 之后的代码丢失、注释被当成语句、
Mermaid 短标签漏转义、空圆节点、case 边标签重复、暗色主题下文字失读、换了保护条件被当成改阈值、
`p = q` 被误判成写出参），防止回归。

前端没有构建步骤：改 `web_assets/app.js` 或 `app.css` 后刷新页面即可，服务每次请求都从磁盘读。

### 分支模型

四条分支单向流动，规则三条：

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──拉出──▶  release/*
```

- `feature/*` 只能合并到 `develop`
- `main` 只能从 `develop` 合并
- `release/*` 只能从 `main` 拉出

完整规则、校验矩阵、发版步骤，以及如何把分支方向检查升级成服务端强制拦截，
见 [`docs/branching.md`](../docs/branching.md)。提交前建议启用本地守卫：

```bash
git config core.hooksPath .githooks
```

### 打包发布

```bash
python packaging/build.py          # 一次出全部：exe、wheel、sdist、两个 zip、SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

`dist/` 里的东西就是 Releases 页面上传的内容。两件事值得知道：

- **exe 是 PyInstaller onefile**，spec 在 `packaging/cflowchart.spec`。构建脚本会解包产物，
  确认 `web_assets`（含 3.3 MB 的 Mermaid）和两个 tree-sitter 扩展真的在里面 ——
  少一个照样能构建成功，只在用户点下去时才炸。
- **构建机不一定能运行自己产出的 exe**。启用了应用程序控制策略的机器会拦掉任何未签名 exe，
  这时脚本自动改用模块方式生成随包的离线 demo，并打印一行说明，不中断构建。
- `doctor` 子命令就是为"装完之后到底行不行"准备的，它真的去解析一段 C、真的去读一遍界面资源，
  而不是检查文件在不在。

---

## 🗺 路线图

- [ ] 多函数联合视图（调用链 + 内部控制流）
- [x] 交互式界面：左右联动编辑、点节点跳源码（`cflowchart serve`）
- [ ] 按路径高亮（从入口到选中节点的路径着色）
- [ ] VS Code 插件：右键函数直接出图
- [x] `--diff` 模式：对比两个版本函数的控制流差异（code review 场景）
- [x] 把 diff 接进 Web 界面（`-F html` 左右并排；`serve` 手动刷新后在图上叠加差异）
- [x] 打包分发：Windows 单文件 exe、wheel、Docker 部署包、GitHub Release
- [ ] 圈复杂度 / 嵌套深度报告

---

<p align="center">
  <strong>别盯着代码猜控制流。丢进去，让它画出来。</strong>
</p>

<p align="center">
  <sub><a href="../LICENSE">MIT License</a> · © Hanson</sub>
</p>
