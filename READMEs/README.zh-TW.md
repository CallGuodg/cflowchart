<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>把 C 函式原始碼直接變成標準 ISO 5807 流程圖。</strong>
  <br />
  <em>不需要能編譯通過，不需要標頭檔，不需要巨集定義 —— 丟一個 <code>.c</code> 檔進去就能出圖。</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-開發與發佈"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja-JP.md">日本語</a> | <a href="README.ko-KR.md">한국어</a> | <a href="README.es-ES.md">Español</a> | <a href="README.tr-TR.md">Türkçe</a> | <a href="README.ru-RU.md">Русский</a> | <a href="README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="../docs/images/web_ui.png" alt="cflowchart 即時編輯介面：左側 C 程式碼，右側流程圖，下方介面變數表" width="880" />
</p>

---

**接手一個兩萬行的充電機工程，保護邏輯埋在層層 `if` 和一片 `goto cleanup` 裡，從哪開始看？**

cflowchart 為車載電源、充電機、馬達控制這類以 C 為主、控制流複雜、大量使用 `goto cleanup` 與狀態機 `switch` 的嵌入式韌體而生。它用 tree-sitter 做**容錯語法解析**，只取語句結構、不做語意分析：程式碼帶編譯器擴充照樣解析，未定義巨集無影響，語法有錯局部跳過、其餘照常出圖。

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **目標不是畫一張看著複雜的圖 —— 而是一張能一眼看清「分支怎麼走、變數從哪來、改完動沒動控制流」的圖。**

<p align="center"><sub>
<a href="#-功能">功能</a> · <a href="#-效果">效果</a> · <a href="#-快速開始">快速開始</a> · <a href="#-即時編輯程式碼與流程圖聯動">即時編輯</a> · <a href="#-對比兩個版本diff">控制流 diff</a> · <a href="#-命令列與-python-api">用法</a> · <a href="#-架構">架構</a> · <a href="#-已知限制">限制</a> · <a href="#-路線圖">路線圖</a>
</sub></p>

---

## ✨ 功能

> [!TIP]
> 只想先看長什麼樣？跳到[效果](#-效果)；準備上手，直接看[快速開始](#-快速開始)。

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 容錯解析，不要求能編譯</h3>
      <p>tree-sitter 只讀語句結構：<code>__interrupt</code>、<code>#pragma CODE_SECTION</code>、<code>__attribute__</code>、未定義巨集、寫到一半的語法都能出圖，不會整段失敗。</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 即時編輯，程式碼與流程圖聯動</h3>
      <p>左邊寫程式碼，右邊即時出圖，輸入停下 260 ms 重算；點任意節點跳到原始碼行。語法沒寫完時保留上一張好圖，不崩潰。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 介面變數表</h3>
      <p>列出形參、函式外變數與回傳值，逐個標「輸入 / 輸出 / 讀寫」；程式碼和流程圖同步上色。判定由三張規則表驅動，方向和型別還能手動改。</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8：跟著一個變數走</h3>
      <p>游標停在變數上按一下，程式碼區同名識別字套琥珀環，流程圖提到它的節點保留原色 + 琥珀邊框，其餘淡出；Esc 退出。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 控制流 diff，不只看文字改了哪行</h3>
      <p>對齊語句後比較每個分支點的出邊，判斷這次改動是「只改了閾值」還是「動了保護結構」；<code>--fail-on flow</code> 可當 PR 門檻。</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 三種交付形態</h3>
      <p>Windows 免安裝 exe + 啟動器、Docker / wheel 部署、單檔 HTML（可內嵌 Mermaid 離線看）。純本機，程式碼不出機器。</p>
    </td>
  </tr>
</table>

---

## 🧭 效果

**goto 統一錯誤處理** —— 車載程式碼裡最常見的保護邏輯寫法，三條 `goto` 匯聚到 `shutdown` 標籤：

<details>
<summary>展開流程圖（長圖）</summary>

![goto cleanup](../docs/images/example_goto.png)

</details>

**switch 狀態機** —— 含空 case 的 fallthrough 連線：

![switch state machine](../docs/images/example_switch.png)

**do-while 重試迴圈** —— 含 `break` 提前退出：

<details>
<summary>展開流程圖（長圖）</summary>

![do-while retry](../docs/images/example_do_while.png)

</details>

**巢狀 if/else-if 的 PI 調節器**：

<details>
<summary>展開流程圖（長圖）</summary>

![PI regulator](../docs/images/example_pi_loop.png)

</details>

---

## 🚀 快速開始

### 1. 拿到它：三種形態

| 你要做什麼 | 拿這個 | 需要什麼 |
|---|---|---|
| 在自己電腦上用，雙擊就開 | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64；exe 免相依，`start-web.bat` 要 Python 3.10+ |
| 部署到伺服器、區域網路共享 | `cflowchart-0.7.1-web.zip` | Docker，或 Python 3.9+ |
| 只把一張圖發給別人看 | `-F html --inline-mermaid` 出的單檔 HTML | 只要瀏覽器 |

都在 [Releases](https://github.com/CallGuodg/cflowchart/releases) 頁面，附帶 `SHA256SUMS.txt`：

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Windows 套件（exe + 啟動器）

解壓縮得到一個資料夾，裡面有兩個入口，任選其一：

| 入口 | 啟動什麼 | 相依 | 會被安全策略攔嗎 |
|---|---|---|---|
| `cflowchart.exe` | 本機服務 + 瀏覽器 | 無（自帶 Python） | **會**，見下方說明 |
| `start-web.bat` | 同上，參數、介面完全一致 | Python 3.10+ | 不會 |

不知道選哪個就雙擊 `start-web.bat`。它會依序找目前 Python 裡已安裝的同版本套件、同目錄的 wheel、旁邊的原始碼樹，然後用 `python -m cflowchart.cli serve` 啟動服務。

exe 自帶直譯器，方便的是沒裝 Python 的機器；命令列用法在同一目錄下：

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

第一次用先跑自檢，它會告訴你三件可能出問題的事（內建介面資源、C 解析器、Graphviz）到底通不通：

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

exe 是單檔、免安裝、不寫登錄檔，刪掉檔案就算解除安裝。

> [!WARNING]
> **雙擊 exe 彈「智慧型應用程式控制已封鎖可能不安全的應用程式」怎麼辦**
>
> 這台機器開了 Windows 11 的 Smart App Control，且處於強制模式。它在核心層
> 只放行「有簽章 + 有微軟信譽」的可執行檔，**未簽章的一律攔，包括本機剛
> 編譯出來的**；沒有允許清單、沒有排除項目。改檔名、換目錄、加防毒例外、
> 右鍵「解除封鎖」、以系統管理員執行，全都沒用。
>
> 解決辦法：用 `start-web.bat`，或 `pip install` 那個 wheel。同一份程式碼、
> 同一個 Web UI、同樣的參數，只是走 `python.exe`（已簽章）載入，不受該策略
> 約束。關閉 Smart App Control 也能解決，但**一旦關閉只能重裝系統才能再開**，
> 公司電腦通常也不允許，不建議為內部工具動它。

### 3. 部署 Web UI

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

打開 `http://<伺服器位址>:8765/`。套件裡帶一個平台無關的 wheel，沒有 Docker 的機器直接：

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

區域網路共享、systemd 服務、Nginx 反向代理與安全邊界，見套件內 `DEPLOY.md`。

### 4. pip 安裝（任何平台）

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. 從原始碼

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

裝完 `cflowchart` 提示找不到命令，是 Python 的 `Scripts` 目錄不在 PATH：

```bash
# 方式一：用模組方式呼叫，永遠可用
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# 方式二：把 Scripts 目錄加進 PATH（Windows 下形如）
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. 出 SVG 需要 Graphviz

`-F dot` / `-F mermaid` / `-F html` / `serve` 都不需要它；只有 `-F svg` 要把 DOT 光柵化：

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

裝在預設位置但忘了勾「加入 PATH」也能找到：程式會自己查
`%ProgramFiles%\Graphviz\bin`、`%LOCALAPPDATA%\Programs\Graphviz\bin`、
`/opt/homebrew/bin`、`/usr/local/bin`。

> [!NOTE]
> **相依版本已鎖定**：`tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`。
> 0.25 以上版本的 wheel 帶一個未簽章的原生擴充，在啟用程式碼完整性策略（WDAC）的 Windows 機器上會報
> `DLL load failed ... 應用程式控制策略已封鎖該檔案`。原因和排查過程見 [docs/limitations.md](../docs/limitations.md)。

---

## 🖥 即時編輯：程式碼與流程圖聯動

```bash
python -m cflowchart.cli serve      # 自動開啟 http://127.0.0.1:8765/
cflowchart serve -p 8800 --no-browser
```

左邊寫程式碼，右邊即時出圖，**改一個字元圖就跟著變**（輸入停止 260 ms 後重算）。

- **貼上即用**：整段函式可以，只貼函式主體也行（自動包一個合成函式）
- **多函式切換**：右上角下拉選單自動列出檔案裡所有函式
- **點圖跳原始碼**：點任意節點，編輯器跳到並選取它對應的那幾行（這是 IR 裡帶原始碼行號帶來的直接收益）
- **語法沒寫完也不崩**：解析失敗時保留上一張好圖，狀態列報錯，繼續輸入會自動恢復
- **離線可用**：Mermaid 由本機服務提供，不連外網
- **純本機**：只監聽 `127.0.0.1`，程式碼不上傳、不落盤，重新整理後靠 localStorage 恢復上次內容
- **兩種重新整理方式**：`自動`跟隨輸入，`手動`改完再重新整理並把差異畫在圖上（下一節）
- **介面變數表**：函式下方列出所有跨越函式邊界的變數——形參、檔案層級 / 外部變數、回傳值，
  逐個標方向和型別，程式碼和流程圖同步上色，見下
- **表和圖都能改**：型別與方向是下拉選單，改完立刻同步到程式碼高亮和流程圖（記在本機，下次還在）
- **`Shift+F8` 跟著變數走**：游標停在某個變數上按一下，程式碼區和流程圖同時把它標出來

### 介面變數：誰進來、誰出去

函式下方那張表回答的是一個具體問題：**這個函式到底改了哪些呼叫方看得見的東西**。

只看形參是不夠的。控制程式碼裡大量介面是檔案層級狀態（`g_duty`、`g_fault`、CAN 緩衝），
一個二十行、沒有參數的 task 照樣讀三個全域量、寫兩個。所以判據有兩條：

1. **是不是這個函式自己定義的** —— 不是（形參也為「不是」，但單獨歸類），就可能是介面；
2. **函式主體到底讀它還是寫它** —— 決定方向，不是看它是不是指標。

| 寫成什麼樣 | 判定 | 理由 |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | 輸出 | 只有指標才能這麼寫，改的是呼叫方的記憶體 |
| `*acc += 1` / `(*p)++` | 讀寫 | 先讀後寫，所以既是輸入也是輸出 |
| `p = q` / `c.f = x`（形參） | 不動呼叫方 | 改的是局部副本，會在說明欄標出 |
| `g.f = x`（檔案層級變數） | 輸出 | 同一份共享狀態，別的函式讀得到 |
| 只出現在右側、條件裡 | 輸入 | |
| 一次都沒出現 | 未使用 | 多半是重構剩下的參數 |

「來源」欄區分三種：`參數`、`檔案層級`（這段程式碼裡能找到它的宣告，型別一併填上）、
`外部`（宣告不在這兒，型別顯示 `—`）。回傳值單獨一行，說明欄寫清它來自哪幾行、哪個運算式。

以下不算介面變數：函式呼叫名、局部變數（含 `for (int i = ...)`）、結構體成員名、標籤、
全大寫常數與 `#define`（`OCP_LIMIT` 是限值不是訊號）。把指標位址交給別的函式時，
方向不猜，只標註「位址傳給 `Adc_Read()`，可能被寫」。

顏色在三個地方一致：程式碼裡淺藍底 = 輸入、淺綠底 = 輸出、藍底加綠底線 = 讀寫；
流程圖裡引用到這些變數的節點用同樣的填充與邊框；表格裡的標籤同色系。點表格任意一行，
編輯器跳到它出現的行。右側「複製表格」給的是定位字元分隔，可直接貼進 Excel；「MD」給
Markdown 表格，貼進文件或 PR。

> [!NOTE]
> 這是語法層的判斷，不是型別檢查，也不是呼叫圖：把指標傳給**別的函式**再由它寫回，
> 這裡看不見，只能標註位址外傳。`struct` 按值傳參的成員賦值算局部修改，因為呼叫方拿不到。

#### 判錯了怎麼辦：改一張表

判定規則沒有散落在 `if` 裡，而是三張表，都在 `src/cflowchart/interface.py` 開頭：

| 表 | 管什麼 |
| --- | --- |
| `CANDIDATE_RULES` | 哪些名字根本不進表：形參、函式內定義、巨集、全大寫常數、被呼叫函式 |
| `WRITE_FORMS` / `LOCAL_FORMS` | 賦值左邊長什麼樣算「寫到呼叫方記憶體」，什麼只動本地副本 |
| `DIRECTION_RULES` | 證據 → 方向，從上往下取第一條命中，最後一條兜底「未使用」 |

加一條規則 = 往表裡加一行。掃描器、網頁上的表格、「規則」面板讀的是同一批物件，
所以不會出現文件說一套、程式碼做另一套。介面上點「規則」看到的正是這三張表（含優先順序）。

#### 型別和方向可以改

規則表是啟發式，讀程式碼的人常常比它清楚。表格裡的 `型別` 和 `方向` 兩欄都是下拉選單：

- 方向：輸入 / 輸出 / 讀寫 / 未使用，外加「↺ 恢復推斷（讀寫）」回到工具的判斷；
- 型別：基本型別、定寬整數、指標三組常用寫法，外加「自訂…」；
- 改動按函式存進 localStorage：下次打字、下次開啟頁面都還在；改過的格子帶 `●`，
  說明欄寫「方向人工指定（推斷為讀寫）」，原始判斷不丟；
- 方向一改，請求帶上 `overrides` 重新出圖 —— 程式碼高亮和流程圖填充一起變，
  不會出現表裡寫「輸入」、圖上還是綠色；
- 型別只是給人看和匯出的標籤，不參與任何分析；
- `return` 那一行不給改：方向就是函式簽章定死的輸出。

#### Shift+F8：跟著一個變數走

游標停在變數上按 `Shift+F8`（或點程式碼區右上角的「⌖ 高亮」）：程式碼區裡所有同名識別字
套上琥珀色圈，流程圖裡提到它的節點保留原色並加琥珀邊框，其餘節點淡出；標題欄出現
`g_duty · 程式碼 4 · 圖 4 · Esc`。再按一次或按 `Esc` 取消。比對按整詞（`out` 不會點亮
`outer`），只作用在目前函式範圍內；如果高亮的位置不在視野裡，會自動捲過去。

### 改完程式碼，按「重新整理」看差異

真實用法很少是「一邊打字一邊盯圖」，更多是：改完一版，回頭確認**這次有沒有動到分支**。
所以介面上有兩個模式：

| 模式 | 行為 |
|---|---|
| 自動（預設） | 停止輸入 260 ms 後重算，圖始終是目前程式碼 |
| 手動 | 不自動重算；改完按 `⟳ 重新整理`（或 `Ctrl+Enter`）重繪，並把與基線的差異**直接畫在這張圖上** |

![web diff](../docs/images/web_diff.png)

- 綠色 = 新增語句，琥珀 = 語句文字變了，虛線紅框 = 基線裡有、現在已刪除的語句
  （刪掉的語句在新圖裡沒有位置，所以單獨放在一個帶標題的虛線區裡，而不是悄悄消失）
- 底部列給出計數和結論：「控制流已改變」/「僅語句文字變化」/「與基線一致」
- 點計數標籤跳到對應節點（同類多處時連續點會輪換），點「明細」逐條列出改動，再點列直接定位節點並選取原始碼
- 「⚑ 基線」把目前程式碼重新定為起點；否則基線一直是進手動模式時看到的那一版，越改差異越累積
- 還沒重新整理時標題欄出現「未重新整理」、圖整體變淡 —— 寧可顯示一張舊的圖，也不假裝它是最新的

為什麼不並排兩張圖給人用眼睛比：並排能看出「哪裡不一樣」，但看不出「分支還在不在」。
把差異畫在同一張圖上，少一次對照，也多一個必須解釋清楚的結論（控制流到底變沒變）。

### 單檔 HTML 也能離線

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB，Mermaid 走 CDN
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB，無網可看
```

預設走 CDN 是為了檔案小；內網和產線機器上用 `--inline-mermaid` 把 Mermaid 打包進去，雙擊就能看。

---

## 🔀 對比兩個版本：diff

程式碼 review 時真正要回答的問題不是「改了幾個字元」，而是**分支結構有沒有變**。
閾值從 48.0 V 改到 46.0 V、悄悄少一個保護判斷，在文字 diff 裡看起來一樣小，但完全不是一回事。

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

| 輸出 | 用途 |
|---|---|
| `-F text`（預設） | 終端機與 CI 日誌，一行一個變動，帶舊/新行號 |
| `-F html` | 左右並排的前後對比圖，節點按 added / removed / changed 著色 |
| `-F mermaid` `-F dot` `-F svg` `-F json` | 貼 PR 留言、餵給別的工具 |

```bash
# 分支結構變了才回傳 1，只改閾值不攔
cflowchart diff old.c new.c --fail-on flow

# 任何差異都回傳 1
cflowchart diff old.c new.c --fail-on change

# 和 git 配合（歷史版本從 git 裡取）
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### 怎麼區分「改文字」和「改結構」

兩步，都在 CFG 上做：

1. **先按語句文字對齊**（LCS）。所以行號整體平移、上下補註解、別處插幾行，都不影響對應關係。
2. **再比較每個分支點的出邊**（T / F / case 的走向）。只有一個後繼的語句不比「下一條是哪句」，
   因為那只說明旁邊插了行，不代表控制流變了 —— 這一條是誤報的主要來源，也是最難做對的地方。

分類只有四種：`+` 新增、`-` 刪除、`~` 文字變了、`~` 分支去向變了。最後一行給出結論：
`control flow: CHANGED` 還是 `unchanged`。

有一個容易搞錯的地方：**條件被換成另一個條件**，和**同一個條件改了閾值**，圖的形狀一模一樣，
區別只在條件文字，所以靠相似度分開：

| 變化 | 相似度 | 判為 |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | 同一句改了閾值：文字變化，不算結構變化（`--fail-on flow` 不攔） |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | 刪掉一條分支 + 新增一條：結構變化 |

閾值定在 0.7：短條件共享的語法（`> `、`.0f`）太多，用 0.5 會把「換了保護條件」誤報成「改了個數字」，
而這正是這套工具最不能漏的一類改動。

---

## 🚫 為什麼不用現成工具

| 工具 | 問題 |
|---|---|
| Doxygen + graphviz | 出的是呼叫圖，不是函式內部流程圖 |
| cflow | 文字式呼叫樹，不出圖 |
| 各類線上 AI 工具 | 圖不可重現、結構經常出錯、程式碼出去了 |
| libclang 系方案 | 要求程式碼能完整編譯；TI C2000 的 `__interrupt`、`#pragma CODE_SECTION`、英飛凌 `__attribute__` 一遇上就整段失敗 |

本工具用 tree-sitter 做**容錯語法解析**，只取語句結構，不做語意分析：

- 程式碼帶編譯器擴充 → 照樣解析
- 有未定義巨集 → 無影響
- 語法有錯 → 局部跳過，其餘照常出圖

---

## 🌐 支援的控制流

| 結構 | 狀態 | 備註 |
|---|---|---|
| `if` / `else if` / `else` | ✅ | 帶 T/F 分支標籤 |
| `for` | ✅ | 初始化、條件、步進分離 |
| `while` | ✅ | 回邊正確 |
| `do-while` | ✅ | 條件在迴圈主體之後 |
| `switch` / `case` / `default` | ✅ | **含空 case 的 fallthrough** |
| `break` / `continue` | ✅ | 正確綁定到最近的迴圈或 switch |
| `goto` / 標籤 | ✅ | 支援前向與後向跳轉，多 goto 匯聚 |
| `return` | ✅ | 多個 return 共用一個出口 |
| 巢狀組合 | ✅ | break 在 switch 內不誤連到外層迴圈 |
| 註解 | ✅ | 自動忽略，不產生節點 |
| 裸語句區塊 | ✅ | 只貼函式主體也能出圖 |
| 編譯器擴充關鍵字 | ✅ | 容錯跳過 |

---

## 🎛 命令列與 Python API

### 命令列

```bash
# 列出檔案裡所有函式
cflowchart motor.c -l

# 預設輸出 DOT 到 stdout
cflowchart motor.c

# 指定函式，出 SVG
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# 出可互動的單檔網頁（Mermaid 走 CDN，檔案 3 KB）
cflowchart motor.c -f isr_adc -F html -o isr.html

# 內網/產線機器：把 Mermaid 打包進 HTML，無網也能看
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# 開啟即時編輯介面
cflowchart serve

# 整個檔案所有函式批次出圖
cflowchart motor.c -a -F svg -o out/

# 直接分析貼上的程式碼片段
cflowchart - -F mermaid < snippet.c

# 結構自檢：檢查孤立節點、缺失出口等
cflowchart motor.c -f ctrl_loop --check --stats

# 裝好後自檢：資源、解析器、Graphviz 是否就緒
python -m cflowchart.cli doctor

# 對比兩個版本：分支結構變沒變
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| 參數 | 說明 |
|---|---|
| `-f, --function` | 目標函式名 |
| `-i, --index` | 按序號選擇函式，預設 0 |
| `-l, --list` | 列出所有函式定義 |
| `-a, --all` | 全部函式批次出圖（需配合 `-o`） |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | 輸出檔案或目錄 |
| `--check` | 報告圖結構問題 |
| `--stats` | 印出節點和分支統計 |
| `--wrap` | 標籤換行寬度 |
| `--splines` | 連線走線方式，預設 `polyline` |
| `--inline-mermaid` | `-F html` 時把 Mermaid 內嵌進頁面（離線可用，約 3.3 MB） |
| `serve` | 子命令：啟動即時編輯介面（`-p` 埠 / `--host` / `--no-browser`） |
| `diff` | 子命令：對比兩版函式的控制流（見上一節） |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# 每個節點都帶原始碼行號，可回跳定位
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 設計取捨

這幾條是刻意的決定，不是沒做完：

**1. 巨集不展開。**
`duty = MAX(a, b);` 在圖上就是一個「呼叫 MAX」的處理框，而不會展開成三元運算式。
理由：工程師 review 控制環時，需要的粒度就是「呼叫了 MAX」，展開反而不可讀。

**2. 短路求值不拆分。**
`if (a && b && c)` 畫成一個菱形顯示完整條件，不是三個巢狀菱形。
嚴格 CFG 會拆成三個判斷節點，但那樣的圖沒法看。

**3. `break` / `continue` 不單獨畫節點。**
直接從分支邊緣連到匯合點（虛線），避免圖上多出一堆只寫 `break` 的框。

**4. 無 `else` 的 `if` 會有一個小圓點匯合節點。**
這是結構正確的必要條件 —— 假分支總得有落點。它很小，不搶視覺。

**5. 預設 `polyline` 走線，不是 `ortho`。**
正交走線看起來更「工程」，但實測標籤會被推到空白處、線段會穿過方框。`--splines ortho` 可切回。

---

## 🔧 架構

核心資產是中間那層 CFG，不是畫圖。加新的輸出格式（PlantUML、draw.io、Visio XML）只需要寫一個 renderer，不碰分析程式碼；
Web 介面同理，它只是又一個 CFG 的消費者 —— 瀏覽器裡不做任何 C 解析，所以介面永遠不可能和命令列得出不同的圖。

```
C 原始碼
  │
  ├─ parser.py      tree-sitter 解析，定位函式定義
  │                   ↓
  ├─ ir.py          CFG 資料模型（Node / Edge，每個節點帶原始碼行號）
  │                   ↓
  ├─ cfg.py         AST → CFG 遞迴下降建構
  │                   · break/continue 延遲解析（目標節點尚未建立）
  │                   · goto 目標預掃描（支援前向跳轉）
  │                   ↓
  ├─ interface.py   函式邊界：哪些變數進、哪些出（三張規則表 + 語法掃描）
  │                   · CANDIDATE_RULES  誰不算介面
  │                   · WRITE_FORMS      哪種賦值寫到呼叫方
  │                   · DIRECTION_RULES  證據 → 方向，表驅動
  │                   ↓
  ├─ diff.py        兩個 CFG 的結構對比（語句對齊 + 出邊比較）
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         本機 HTTP 服務：POST /api/render → Mermaid + 節點行號
                    （帶 baseline 時先用 diff.py 對比，把差異一起畫進圖裡；
                      帶 overrides 時先改方向再上色；GET /api/rules 給出規則表）
                    web_assets/ 前端（無框架、無建置步驟）+ 本機 Mermaid 套件

packaging/          分發層，不參與執行期
  ├─ cflowchart.spec  PyInstaller onefile 設定（圖示、版本資訊、資源收集）
  ├─ build.py         一次建置全部產物 + 驗證封存內容
  ├─ Dockerfile       Web UI 映像（python:3.12-slim，非 root，健康檢查）
  └─ DEPLOY.md        部署手冊：Docker / systemd / 區域網路 / 安全邊界
```

**靜態解析與展示嚴格分層**：parser / ir / cfg / interface / diff 是確定性的靜態分析，同一段程式碼每次得到同一張圖；
renderer 和 Web UI 只是消費者。瀏覽器裡不做任何 C 解析，所以介面永遠不可能和命令列得出不同的圖。

---

## ⚠ 已知限制

- **不展開巨集**，所以 `#define` 裡的控制流不可見。
- **`goto` 標籤只在同一函式內解析**，跨函式自然不支援（C 也不允許）。
- **`switch` 裡巢狀 `case` 在 `if` 內部**（Duff's device 之類）會退化處理。
- **函式指標呼叫、內聯組語**當作普通處理語句。
- **超長函式**（幾百個節點）出的圖會很寬，建議先用 `--stats` 看規模。
- 複雜圖建議出 SVG 後在看圖工具裡縮放，而不是 PNG。
- **Web 介面的面板寬度不持久保存於伺服器端**，只存在瀏覽器 localStorage 裡；換瀏覽器要重新拖一次。
- **Web 介面一次只畫一個函式**，多函式請用下拉選單切換或用 `-a` 批次出圖。
- **Web 的對比基線只活在目前分頁裡**：程式碼本身存 localStorage，基線不存（它可能很大），重新整理頁面即作廢；
  基線也跟著函式走，切函式就清空。
- **diff 按語句文字對齊**：整段重寫（比如換了一個實作思路）會顯示成「一片刪除 + 一片新增」，而不是逐行改動 —— 這種情況看文字 diff 更合適。
- **diff 的「分支去向變了」只對真實分支點做判斷**：給某個分支裡加一條語句，算「新增一條語句」，不算「分支變了」。這是刻意壓掉誤報的結果，判斷依據是 `--fail-on flow` 該不該攔住這次合併。

---

## 🤝 開發與發佈

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162 個測試案例，覆蓋每個容易出錯的形狀，以及開發中修掉的真實 bug（`goto` 之後的程式碼遺失、註解被當成語句、
Mermaid 短標籤漏轉義、空圓節點、case 邊標籤重複、暗色主題下文字失讀、換了保護條件被當成改閾值、
`p = q` 被誤判成寫出參），防止回歸。

前端沒有建置步驟：改 `web_assets/app.js` 或 `app.css` 後重新整理頁面即可，服務每次請求都從磁碟讀。

### 分支模型

四條分支單向流動，規則三條：

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──拉出──▶  release/*
```

- `feature/*` 只能合併到 `develop`
- `main` 只能從 `develop` 合併
- `release/*` 只能從 `main` 拉出

完整規則、校驗矩陣、發版步驟，以及如何把分支方向檢查升級成伺服器端強制攔截，
見 [`docs/branching.md`](../docs/branching.md)。提交前建議啟用本機守衛：

```bash
git config core.hooksPath .githooks
```

### 打包發佈

```bash
python packaging/build.py          # 一次出全部：exe、wheel、sdist、兩個 zip、SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

`dist/` 裡的東西就是 Releases 頁面上傳的內容。兩件事值得知道：

- **exe 是 PyInstaller onefile**，spec 在 `packaging/cflowchart.spec`。建置腳本會解開產物，
  確認 `web_assets`（含 3.3 MB 的 Mermaid）和兩個 tree-sitter 擴充真的在裡面 ——
  少一個照樣能建置成功，只在使用者點下去時才炸。
- **建置機不一定能執行自己產出的 exe**。啟用了應用程式控制原則的機器會攔掉任何未簽章 exe，
  這時腳本自動改用模組方式產生隨包的離線 demo，並印出一行說明，不中斷建置。
- `doctor` 子命令就是為「裝完之後到底行不行」準備的，它真的去解析一段 C、真的去讀一遍介面資源，
  而不是檢查檔案在不在。

---

## 🗺 路線圖

- [ ] 多函式聯合檢視（呼叫鏈 + 內部控制流）
- [x] 互動式介面：左右聯動編輯、點節點跳原始碼（`cflowchart serve`）
- [ ] 按路徑高亮（從入口到選取節點的路徑著色）
- [ ] VS Code 擴充：右鍵函式直接出圖
- [x] `--diff` 模式：對比兩個版本函式的控制流差異（code review 場景）
- [x] 把 diff 接進 Web 介面（`-F html` 左右並排；`serve` 手動重新整理後在圖上疊加差異）
- [x] 打包分發：Windows 單檔 exe、wheel、Docker 部署包、GitHub Release
- [ ] 圈複雜度 / 巢狀深度報告

---

<p align="center">
  <strong>別盯著程式碼猜控制流。丟進去，讓它畫出來。</strong>
</p>

<p align="center">
  <sub><a href="../LICENSE">MIT License</a> · © Hanson</sub>
</p>
