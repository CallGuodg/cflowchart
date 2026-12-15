<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>Turn C function source directly into a standard ISO 5807 flowchart.</strong>
  <br />
  <em>No compilation required, no headers, no macro definitions — drop in a <code>.c</code> file and get a diagram.</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-development-and-releases"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="READMEs/README.zh-CN.md">简体中文</a> | <a href="READMEs/README.zh-TW.md">繁體中文</a> | <a href="READMEs/README.ja-JP.md">日本語</a> | <a href="READMEs/README.ko-KR.md">한국어</a> | <a href="READMEs/README.es-ES.md">Español</a> | <a href="READMEs/README.tr-TR.md">Türkçe</a> | <a href="READMEs/README.ru-RU.md">Русский</a> | <a href="READMEs/README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="docs/images/web_ui.png" alt="cflowchart live editor: C code on the left, flowchart on the right, interface variable table below" width="880" />
</p>

---

**You inherit a 20,000-line charger firmware, protection logic buried under layers of `if` and a sea of `goto cleanup` — where do you even start reading?**

cflowchart is built for embedded firmware such as automotive power supplies, chargers, and motor control: mostly C, complex control flow, heavy use of `goto cleanup` and state-machine `switch` statements. It uses tree-sitter for **fault-tolerant parsing**: it only reads statement structure and performs no semantic analysis, so compiler extensions still parse, undefined macros do not matter, and syntax errors are skipped locally while the rest still renders.

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **The goal is not a diagram that merely looks complex — it is one that shows at a glance how branches flow, where variables come from, and whether an edit changed control flow.**

<p align="center"><sub>
<a href="#-features">Features</a> · <a href="#-in-action">In Action</a> · <a href="#-quick-start">Quick Start</a> · <a href="#-live-editor-code-and-flowchart-in-sync">Live Editor</a> · <a href="#-compare-two-versions-diff">Diff</a> · <a href="#-cli-and-python-api">CLI &amp; Python API</a> · <a href="#-architecture">Architecture</a> · <a href="#-known-limitations">Limitations</a> · <a href="#-roadmap">Roadmap</a>
</sub></p>

---

## ✨ Features

> [!TIP]
> Just want to see what it looks like? Jump to [In Action](#-in-action); ready to try it? Go straight to [Quick Start](#-quick-start).

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 Fault-tolerant parsing, no compilation required</h3>
      <p>tree-sitter only reads statement structure: <code>__interrupt</code>, <code>#pragma CODE_SECTION</code>, <code>__attribute__</code>, undefined macros, and half-written syntax all still produce a diagram instead of failing the whole function.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 Live editing, code and diagram in sync</h3>
      <p>Write code on the left, get the diagram on the right; it recomputes 260 ms after you stop typing. Click any node to jump to its source line. While syntax is incomplete, the last good diagram stays on screen.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 Interface variable table</h3>
      <p>Lists parameters, file-scope variables, and the return value, labeling each as in / out / in-out; code and diagram are coloured together. Classification is driven by three rule tables, and type and direction can be edited by hand.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8: follow one variable</h3>
      <p>Put the caret on a variable and press it: every occurrence in the code gets an amber ring, flowchart nodes mentioning it keep their colour plus an amber border, and the rest fade out. Esc exits.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 Control-flow diff, not just which line changed</h3>
      <p>After aligning statements it compares outgoing edges at every branch point, telling whether an edit only changed a threshold or actually changed the protection structure; <code>--fail-on flow</code> works as a PR gate.</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 Three delivery forms</h3>
      <p>A portable Windows exe plus launcher, Docker / wheel deployment, and single-file HTML (with Mermaid embedded for offline viewing). Fully local — your code never leaves the machine.</p>
    </td>
  </tr>
</table>

---

## 🧭 In Action

**goto-based unified error handling** — the most common protection idiom in embedded code: three `goto`s converge on a `shutdown` label:

<details>
<summary>Expand flowchart (tall image)</summary>

![goto cleanup](docs/images/example_goto.png)

</details>

**switch state machine** — including fallthrough from an empty case:

![switch state machine](docs/images/example_switch.png)

**do-while retry loop** — with an early `break` exit:

<details>
<summary>Expand flowchart (tall image)</summary>

![do-while retry](docs/images/example_do_while.png)

</details>

**Nested if/else-if PI regulator**:

<details>
<summary>Expand flowchart (tall image)</summary>

![PI regulator](docs/images/example_pi_loop.png)

</details>

---

## 🚀 Quick Start

### 1. Get it: three forms

| What you want | Take this | Requirements |
|---|---|---|
| Run on your own PC, double-click to start | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64; the exe needs no dependencies, `start-web.bat` needs Python 3.10+ |
| Deploy to a server or share on a LAN | `cflowchart-0.7.1-web.zip` | Docker, or Python 3.9+ |
| Just send one diagram to someone | Single-file HTML from `-F html --inline-mermaid` | Just a browser |

All on the [Releases](https://github.com/CallGuodg/cflowchart/releases) page, together with `SHA256SUMS.txt`:

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Windows bundle (exe + launcher)

Unzip to get a folder with two entry points; pick either:

| Entry point | Starts | Dependencies | Blocked by security policy? |
|---|---|---|---|
| `cflowchart.exe` | Local server + browser | None (bundles Python) | **Yes**, see below |
| `start-web.bat` | Same server, same arguments and UI | Python 3.10+ | No |

If unsure, double-click `start-web.bat`. It looks in order for the same-version package already installed in the current Python, a wheel in the same folder, and a source tree next to it, then runs `python -m cflowchart.cli serve`.

The exe bundles its own interpreter, which helps on machines without Python. Command-line usage lives in the same folder:

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

First time? Run the self-check. It verifies the three things that can go wrong — bundled UI assets, C parser, and Graphviz:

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

The exe is a single file, installs nothing, writes no registry keys — deleting the file uninstalls it.

> [!WARNING]
> **Double-clicking the exe pops up "Smart App Control blocked an app that may be unsafe"**
>
> That machine has Windows 11 Smart App Control enabled in enforcement mode. At the kernel
> level it only allows executables that are signed *and* have Microsoft reputation;
> **anything unsigned is blocked, including something just compiled locally**. There is no
> allowlist and no exclusion list. Renaming the file, moving it, adding an antivirus
> exclusion, "Unblock" in Properties, and Run as Administrator all fail to help.
>
> Workaround: use `start-web.bat`, or `pip install` the wheel. Same code, same Web UI,
> same flags — it just loads through `python.exe` (which is signed) and is not subject
> to that policy. Turning Smart App Control off also works, but **once turned off it can
> only be turned back on by reinstalling Windows**, and company machines usually forbid
> that — not worth touching for an internal tool.

### 3. Deploy the Web UI

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

Open `http://<server-address>:8765/`. The bundle ships a platform-independent wheel; on machines without Docker:

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

LAN sharing, systemd service, Nginx reverse proxy, and security boundaries are covered in `DEPLOY.md` inside the bundle.

### 4. pip install (any platform)

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. From source

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

If `cflowchart` is "command not found" after installing, the Python `Scripts` directory is not on PATH:

```bash
# Option 1: invoke as a module — always works
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# Option 2: add the Scripts directory to PATH (on Windows, something like)
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. SVG output needs Graphviz

`-F dot`, `-F mermaid`, `-F html` and `serve` do not need it; only `-F svg` rasterizes DOT through it:

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

If it is installed in the default location but "Add to PATH" was not checked, cflowchart still finds it by looking in `%ProgramFiles%\Graphviz\bin`, `%LOCALAPPDATA%\Programs\Graphviz\bin`, `/opt/homebrew/bin`, and `/usr/local/bin`.

> [!NOTE]
> **Dependency versions are pinned**: `tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`.
> Wheels above 0.25 ship an unsigned native extension, which on Windows machines with code
> integrity policies (WDAC) fails with
> `DLL load failed ... 应用程序控制策略已阻止该文件` ("blocked by application control policy").
> The cause and troubleshooting notes are in [docs/limitations.md](docs/limitations.md).

---

## 🖥 Live Editor: Code and Flowchart in Sync

```bash
python -m cflowchart.cli serve      # opens http://127.0.0.1:8765/ automatically
cflowchart serve -p 8800 --no-browser
```

Write code on the left, get the diagram on the right — **change one character and the diagram follows** (recomputed 260 ms after typing stops).

- **Paste and go**: paste a whole function, or just its body (a synthetic function is wrapped around it automatically)
- **Function switcher**: the dropdown at the top right lists every function in the file
- **Click a node to jump to source**: clicking any node moves the editor to and selects the corresponding lines (a direct payoff of storing source line numbers in the IR)
- **Incomplete syntax does not crash**: a parse failure keeps the last good diagram and shows an error in the status bar; typing on recovers automatically
- **Works offline**: Mermaid is served by the local server, no external network needed
- **Fully local**: listens on `127.0.0.1` only; code is never uploaded or written to disk, and survives refresh via localStorage
- **Two refresh modes**: `Auto` follows typing; `Manual` waits for you to press refresh and draws the diff onto the diagram (next section)
- **Interface variable table**: below the function, every variable that crosses the function boundary — parameters, file-scope / external variables, return value — is listed with its direction and type, and coloured in sync with the code and diagram (see below)
- **Table and diagram are both editable**: type and direction are dropdowns; a change immediately propagates to code highlighting and the diagram (stored locally, still there next time)
- **`Shift+F8` follows a variable**: put the caret on a variable and press it; the code and the diagram mark it together

### Interface variables: what comes in, what goes out

The table below the function answers a concrete question: **what does this function actually change that the caller can see?**

Looking only at parameters is not enough. In control code many interfaces are file-scope state (`g_duty`, `g_fault`, CAN buffers); a 20-line task with no parameters still reads three globals and writes two. So there are two criteria:

1. **Is the name defined inside this function?** If not (parameters also count as "not", but are classified separately), it may be an interface;
2. **Does the body read it or write it?** That decides direction — not whether it happens to be a pointer.

| How it is written | Classification | Why |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | out | Only a pointer can be assigned through like this; it writes the caller's memory |
| `*acc += 1` / `(*p)++` | in-out | Reads before writing, so it is both input and output |
| `p = q` / `c.f = x` (parameter) | does not touch caller | Modifies a local copy, noted in the Notes column |
| `g.f = x` (file-scope variable) | out | Shared state that other functions can read |
| Appears only on the right-hand side or in conditions | in | |
| Never appears at all | unused | Usually a leftover parameter from refactoring |

The "Origin" column distinguishes three cases: `param`, `file` (its declaration is found in this snippet, so the type is filled in too), and `extern` (the declaration is elsewhere; type shows `—`). The return value gets its own row, with the lines and expression it comes from spelled out in the Notes column.

The following are not interface variables: function call names, local variables (including `for (int i = ...)`), struct member names, labels, all-caps constants and `#define` names (`OCP_LIMIT` is a limit, not a signal). When a pointer's address is passed to another function, the direction is not guessed — it is annotated as "address passed to `Adc_Read()`, may be written".

Colours are consistent in all three places: in code, light blue background = in, light green = out, blue background plus green underline = in-out; in the flowchart, nodes referencing these variables use the same fill and border; table tags use the same colours. Click any row in the table and the editor jumps to the line where it appears. The "Copy table" button on the right gives tab-separated text that pastes straight into Excel; "MD" gives a Markdown table for docs or PRs.

> [!NOTE]
> This is a syntactic judgement, not a type checker and not a call graph: when a pointer is passed
> to **another function** that writes through it, that write is invisible here, so only the
> address escape is annotated. Assigning to a member of a `struct` parameter passed by value
> counts as a local modification, because the caller never sees it.

#### Wrong verdict? Change a rule table

The classification rules are not scattered across `if` statements — they are three tables at the top of `src/cflowchart/interface.py`:

| Table | Governs |
| --- | --- |
| `CANDIDATE_RULES` | Which names never enter the table: parameters, function-local definitions, macros, all-caps constants, callees |
| `WRITE_FORMS` / `LOCAL_FORMS` | Which assignment targets write the caller's memory and which only modify a local copy |
| `DIRECTION_RULES` | Evidence → direction, evaluated top to bottom with first match winning; the last row is the "unused" fallback |

Adding a rule = adding one row to a table. The scanner, the web table, and the "Rules" panel in the UI read the same objects, so documentation and behaviour cannot drift apart. Clicking "Rules" in the UI shows exactly these three tables, including priority order.

#### Edit the type and direction

The rule tables are heuristics; whoever reads the code often knows better. The `Type` and `Direction` columns are both dropdowns:

- Direction: in / out / in-out / unused, plus "↺ Restore inferred (in-out)" to return to the tool's verdict;
- Type: three groups of common spellings — basic types, fixed-width integers, pointers — plus "Custom…";
- Changes are stored per function in localStorage: still there after more typing or a page reload; edited cells carry `●`, and the Notes column says "direction set manually (inferred in-out)", so the original verdict is not lost;
- Changing direction re-renders with `overrides` in the request — code highlighting and flowchart fills change together, so you never see the table say "in" while the diagram stays green;
- Type is just a label for people and exports; it takes no part in analysis;
- The `return` row is not editable: its direction is fixed by the function signature.

#### Shift+F8: follow one variable

Put the caret on a variable and press `Shift+F8` (or click "⌖ Highlight" at the top right of the code pane): every occurrence of that name in the code gets an amber ring; flowchart nodes mentioning it keep their colour and get an amber border, while other nodes fade out; the header shows `g_duty · code 4 · diagram 4 · Esc`. Press again or press `Esc` to clear. Matching is by whole word (`out` does not light up `outer`) and applies only within the current function; if the highlighted occurrence is off screen, it scrolls to it automatically.

### After editing, press ⟳ Refresh to see the diff

Real usage rarely means "stare at the diagram while typing"; more often you edit a version, then check **whether the branches moved this time**. So the UI has two modes:

| Mode | Behaviour |
|---|---|
| Auto (default) | Recomputes 260 ms after typing stops; the diagram is always the current code |
| Manual | Does not recompute automatically; press `⟳ Refresh` (or `Ctrl+Enter`) after editing to redraw and **draw the diff against the baseline onto this diagram** |

![web diff](docs/images/web_diff.png)

- Green = added statement, amber = statement text changed, red dashed box = statement present in the baseline but deleted now
  (deleted statements have no position in the new diagram, so they sit in a labelled dashed area instead of vanishing silently)
- The bottom bar gives counts and a verdict: "control flow changed" / "only statement text changed" / "matches baseline"
- Click a count badge to jump to the matching node (repeated clicks cycle through matches); click "Details" for an itemised list, then click a row to highlight the node and select its source
- "⚑ Baseline" re-pins the current code as the starting point; otherwise the baseline stays whatever was shown when you entered manual mode, so the diff keeps accumulating
- Before refreshing, the header shows "Not refreshed" and the diagram dims as a whole — better to show an old diagram honestly than pretend it is current

Why not show two diagrams side by side: side-by-side tells you "what differs", but not "is the branch still there". Drawing the diff on one diagram saves a comparison and yields a verdict that must be spelled out (did control flow change or not).

### Single-file HTML works offline too

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB, Mermaid from CDN
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB, viewable with no network
```

The default CDN keeps files small; on intranets and production machines, `--inline-mermaid` bundles Mermaid inside so it opens with a double-click.

---

## 🔀 Compare Two Versions: diff

The real question in code review is not "how many lines changed" but **did the branch structure change**. Moving a threshold from 48.0 V to 46.0 V, or quietly dropping a protection check, looks tiny in a text diff but is not the same change at all.

![control-flow diff](docs/images/diff.png)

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

| Output | Use |
|---|---|
| `-F text` (default) | Terminal and CI logs, one change per line with old/new line numbers |
| `-F html` | Side-by-side before/after diagrams, nodes coloured added / removed / changed |
| `-F mermaid` `-F dot` `-F svg` `-F json` | Paste into PR comments, feed other tools |

```bash
# Exit 1 only when branch structure changed; threshold-only edits pass
cflowchart diff old.c new.c --fail-on flow

# Exit 1 on any difference
cflowchart diff old.c new.c --fail-on change

# Combine with git (pull the old version out of history)
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### How "text change" differs from "structure change"

Two steps, both on the CFG:

1. **Align by statement text first** (LCS). So lines shifting, comments added or removed, and rows inserted elsewhere do not break the correspondence.
2. **Then compare outgoing edges at each branch point** (T / F / case targets). For statements with a single successor, "which statement comes next" is not compared, because that only says a line was inserted nearby, not that control flow changed — this is the main source of false positives and the hardest part to get right.

There are only four kinds: `+` added, `-` removed, `~` text changed, `~` branch target changed. The last line gives the verdict: `control flow: CHANGED` or `unchanged`.

One easy thing to get wrong: **replacing a condition with another** and **changing a threshold in the same condition** produce the exact same graph shape; they differ only in condition text, so similarity separates them:

| Change | Similarity | Classified as |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | Same statement with a new threshold: text change, not structural (`--fail-on flow` passes) |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | One branch removed + one added: structural change |

The threshold is 0.7: short conditions share too much syntax (`> `, `.0f`), so 0.5 would report a replaced protection condition as "changed a number" — exactly the class of change this tool must never miss.

---

## 🚫 Why Not an Off-the-Shelf Tool

| Tool | Problem |
|---|---|
| Doxygen + graphviz | Produces call graphs, not intra-function flowcharts |
| cflow | Text call tree, no diagram |
| Online AI tools | Diagrams are not reproducible, structure is often wrong, and code leaves your machine |
| libclang-based approaches | Require code to compile cleanly; TI C2000 `__interrupt`, `#pragma CODE_SECTION`, and Infineon `__attribute__` make them fail wholesale |

cflowchart uses tree-sitter for **fault-tolerant parsing**, taking statement structure only and doing no semantic analysis:

- Compiler extensions → still parses
- Undefined macros → no effect
- Syntax errors → skipped locally, the rest still renders

---

## 🌐 Supported Control Flow

| Construct | Status | Notes |
|---|---|---|
| `if` / `else if` / `else` | ✅ | With T/F branch labels |
| `for` | ✅ | Init, condition, and step separated |
| `while` | ✅ | Back edge drawn correctly |
| `do-while` | ✅ | Condition after the loop body |
| `switch` / `case` / `default` | ✅ | **Including fallthrough from an empty case** |
| `break` / `continue` | ✅ | Bound correctly to the nearest loop or switch |
| `goto` / labels | ✅ | Forward and backward jumps, multiple gotos converging |
| `return` | ✅ | Multiple returns share one exit |
| Nested combinations | ✅ | A `break` inside a `switch` does not attach to an outer loop |
| Comments | ✅ | Ignored automatically, no nodes produced |
| Bare statement blocks | ✅ | Pasting just a function body works |
| Compiler extension keywords | ✅ | Skipped fault-tolerantly |

---

## 🎛 CLI and Python API

### Command line

```bash
# List all functions in the file
cflowchart motor.c -l

# Default: DOT to stdout
cflowchart motor.c

# Pick a function, output SVG
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# Interactive single-file web page (Mermaid from CDN, 3 KB)
cflowchart motor.c -f isr_adc -F html -o isr.html

# Intranet / production machine: embed Mermaid into the HTML for offline viewing
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# Open the live editor
cflowchart serve

# Batch render every function in a file
cflowchart motor.c -a -F svg -o out/

# Analyze a pasted code snippet directly
cflowchart - -F mermaid < snippet.c

# Structural self-check: orphan nodes, missing exits, etc.
cflowchart motor.c -f ctrl_loop --check --stats

# Post-install self-check: assets, parser, Graphviz
python -m cflowchart.cli doctor

# Compare two versions: did the branch structure change?
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| Option | Meaning |
|---|---|
| `-f, --function` | Target function name |
| `-i, --index` | Select function by index, default 0 |
| `-l, --list` | List all function definitions |
| `-a, --all` | Render all functions in batch (requires `-o`) |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | Output file or directory |
| `--check` | Report diagram structure problems |
| `--stats` | Print node and branch statistics |
| `--wrap` | Label wrap width |
| `--splines` | Edge routing style, default `polyline` |
| `--inline-mermaid` | With `-F html`, embed Mermaid into the page (offline, about 3.3 MB) |
| `serve` | Subcommand: start the live editor (`-p` port / `--host` / `--no-browser`) |
| `diff` | Subcommand: compare control flow of two versions (see previous section) |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# Every node carries a source line number, so you can jump back
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 Design Trade-offs

These are deliberate decisions, not unfinished work:

**1. Macros are not expanded.**
`duty = MAX(a, b);` becomes a single process box "call MAX" in the diagram, not an expanded ternary.
Reason: when engineers review a control loop, the useful granularity is "called MAX"; expanding it makes the diagram less readable.

**2. Short-circuit evaluation is not split.**
`if (a && b && c)` is drawn as one diamond showing the full condition, not three nested diamonds.
A strict CFG would split it into three decision nodes, but that diagram would be unreadable.

**3. `break` / `continue` get no node of their own.**
They connect directly from the branch edge to the merge point (dashed), avoiding a pile of boxes that only say `break`.

**4. An `if` without `else` gets a small dot merge node.**
That is necessary for structural correctness — the false branch needs somewhere to land. It is small and stays out of the way visually.

**5. Default routing is `polyline`, not `ortho`.**
Orthogonal routing looks more "engineered", but in practice labels get pushed into empty space and edges cut through boxes. Switch back with `--splines ortho`.

---

## 🔧 Architecture

The core asset is the intermediate CFG layer, not the drawing. Adding a new output format (PlantUML, draw.io, Visio XML) only requires writing a renderer without touching analysis code; the Web UI is the same — just another consumer of the CFG. The browser performs no C parsing, so the UI can never produce a different diagram from the CLI.

```
C source
  │
  ├─ parser.py      tree-sitter parsing, locates function definitions
  │                   ↓
  ├─ ir.py          CFG data model (Node / Edge, every node carries source line numbers)
  │                   ↓
  ├─ cfg.py         AST → CFG recursive-descent construction
  │                   · break/continue deferred resolution (target node not yet created)
  │                   · goto target pre-scan (supports forward jumps)
  │                   ↓
  ├─ interface.py   Function boundary: which variables come in and go out (three rule tables + syntax scan)
  │                   · CANDIDATE_RULES  what does not count as an interface
  │                   · WRITE_FORMS      which assignments write to the caller
  │                   · DIRECTION_RULES  evidence → direction, table-driven
  │                   ↓
  ├─ diff.py        Structural comparison of two CFGs (statement alignment + edge comparison)
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         Local HTTP server: POST /api/render → Mermaid + node line numbers
                    (with baseline: diff.py compares first and draws the diff into the diagram;
                     with overrides: apply direction changes before colouring; GET /api/rules returns the rule tables)
                    web_assets/ frontend (no framework, no build step) + bundled local Mermaid
packaging/          Distribution layer, not involved at runtime
  ├─ cflowchart.spec  PyInstaller onefile config (icon, version info, asset collection)
  ├─ build.py         Builds all artifacts in one go + verifies archive contents
  ├─ Dockerfile       Web UI image (python:3.12-slim, non-root, health check)
  └─ DEPLOY.md        Deployment guide: Docker / systemd / LAN / security boundaries
```

**Static analysis and presentation are strictly layered**: parser / ir / cfg / interface / diff are deterministic static analysis — the same code yields the same diagram every time; renderers and the Web UI are only consumers. The browser does no C parsing, so the UI can never produce a different diagram from the CLI.

---

## ⚠ Known Limitations

- **Macros are not expanded**, so control flow inside `#define` is invisible.
- **`goto` labels are resolved within the same function only** — cross-function is naturally unsupported (C forbids it too).
- **`case` nested inside an `if` within a `switch`** (Duff's device and similar) degrades to ordinary handling.
- **Function pointer calls and inline assembly** are treated as ordinary statements.
- **Very large functions** (hundreds of nodes) produce very wide diagrams; use `--stats` to check size first.
- For complex diagrams, prefer SVG and zoom in a viewer rather than PNG.
- **Web UI panel widths are not persisted server-side**, only in browser localStorage; switching browsers means dragging them again.
- **The Web UI draws one function at a time**; use the dropdown to switch functions or `-a` for batch rendering.
- **The Web diff baseline lives only in the current tab**: the code itself is stored in localStorage, but the baseline is not (it can be large) and is lost on reload; the baseline is per function and clears when you switch functions.
- **diff aligns by statement text**: a full rewrite (e.g. a different implementation approach) shows as "a block deleted + a block added" rather than line-by-line changes — a text diff is better for that case.
- **"Branch target changed" in diff only applies to real branch points**: adding a statement to a branch counts as "one statement added", not "branch changed". This is deliberate false-positive suppression, judged by whether `--fail-on flow` should block that merge.

---

## 🤝 Development and Releases

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162 test cases covering every easy-to-get-wrong shape and real bugs fixed during development (`goto` losing code after the jump, comments treated as statements, unescaped Mermaid short labels, empty-circle nodes, duplicate case edge labels, unreadable text in dark theme, a replaced protection condition treated as a threshold edit, `p = q` misjudged as an out parameter), to prevent regressions.

The frontend has no build step: edit `web_assets/app.js` or `app.css` and refresh the page; the server reads from disk on every request.

### Branch model

Four branch tiers flow in one direction, with three rules:

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──branch──▶  release/*
```

- `feature/*` may merge only into `develop`
- `main` may merge only from `develop`
- `release/*` may branch only from `main`

Full rules, the verification matrix, release steps, and how to turn the branch-policy check into a server-side gate are in [`docs/branching.md`](docs/branching.md). Before committing, consider enabling the local guard:

```bash
git config core.hooksPath .githooks
```

### Packaging and releasing

```bash
python packaging/build.py          # everything at once: exe, wheel, sdist, two zips, SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

What is in `dist/` is exactly what gets uploaded to Releases. Two things worth knowing:

- **The exe is a PyInstaller onefile**, spec at `packaging/cflowchart.spec`. The build script unpacks the artifact to confirm that `web_assets` (including the 3.3 MB Mermaid) and both tree-sitter extensions are really inside — a missing piece still builds fine and only blows up when a user clicks.
- **The build machine cannot necessarily run the exe it produced.** Machines with application control policies block any unsigned exe; in that case the script automatically generates the offline demo in module mode, prints a note, and does not fail the build.
- The `doctor` subcommand exists for "does it actually work after installing": it really parses a snippet of C and really reads the UI assets, rather than checking whether files exist.

---

## 🗺 Roadmap

- [ ] Multi-function combined view (call chain + internal control flow)
- [x] Interactive UI: linked editing, click a node to jump to source (`cflowchart serve`)
- [ ] Path highlighting (colour the path from entry to the selected node)
- [ ] VS Code extension: right-click a function to render it
- [x] `--diff` mode: compare control flow between two versions of a function (code review use case)
- [x] Bring diff into the Web UI (`-F html` side by side; `serve` overlays the diff after a manual refresh)
- [x] Packaging and distribution: Windows single-file exe, wheel, Docker bundle, GitHub Releases
- [ ] Cyclomatic complexity / nesting depth report

---

<p align="center">
  <strong>Stop guessing control flow from code. Drop it in and let it draw.</strong>
</p>

<p align="center">
  <sub><a href="LICENSE">MIT License</a> · © Hanson</sub>
</p>
