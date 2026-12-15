<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>C 関数のソースコードを、そのまま標準 ISO 5807 フローチャートに変換。</strong>
  <br />
  <em>コンパイルが通る必要も、ヘッダーファイルも、マクロ定義も不要 —— <code>.c</code> ファイルを放り込むだけで図になります。</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-開発とリリース"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja-JP.md">日本語</a> | <a href="README.ko-KR.md">한국어</a> | <a href="README.es-ES.md">Español</a> | <a href="README.tr-TR.md">Türkçe</a> | <a href="README.ru-RU.md">Русский</a> | <a href="README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="../docs/images/web_ui.png" alt="cflowchart ライブエディター：左に C コード、右にフローチャート、下にインターフェース変数表" width="880" />
</p>

---

**2 万行の充電器ファームウェアを引き継いだ。保護ロジックは何層もの `if` と無数の `goto cleanup` に埋もれている —— どこから読めばいい？**

cflowchart は、車載電源・充電器・モーター制御など、C が主体で制御フローが複雑、`goto cleanup` と状態マシンの `switch` を多用する組込みファームウェアのために作られました。tree-sitter による**耐障害性のある構文解析**を行い、文の構造だけを取り出して意味解析は行いません。コンパイラ拡張を含むコードも解析でき、未定義マクロの影響も受けず、構文エラーは局所的に読み飛ばして残りをそのまま図にします。

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **目的は「複雑に見える図」を描くことではありません —— 分岐がどう流れ、変数がどこから来て、変更が制御フローを動かしたかどうかを一目で見える図です。**

<p align="center"><sub>
<a href="#-機能">機能</a> · <a href="#-出力例">出力例</a> · <a href="#-クイックスタート">クイックスタート</a> · <a href="#-ライブエディターコードとフローチャートの連動">ライブエディター</a> · <a href="#-2-つのバージョンを比較diff">制御フロー diff</a> · <a href="#-コマンドラインと-python-api">使い方</a> · <a href="#-アーキテクチャ">アーキテクチャ</a> · <a href="#-既知の制限">制限</a> · <a href="#-ロードマップ">ロードマップ</a>
</sub></p>

---

## ✨ 機能

> [!TIP]
> まず見た目だけ知りたい方は[出力例](#-出力例)へ。すぐ使ってみたい方は[クイックスタート](#-クイックスタート)へ。

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 コンパイル不要の耐障害性パース</h3>
      <p>tree-sitter は文の構造だけを読みます：<code>__interrupt</code>、<code>#pragma CODE_SECTION</code>、<code>__attribute__</code>、未定義マクロ、書きかけの構文でも図を出し、関数全体が失敗することはありません。</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 ライブ編集、コードと図が連動</h3>
      <p>左にコードを書くと右に即座に図が出て、入力が止まって 260 ms 後に再計算。ノードをクリックするとソース行へジャンプ。構文が未完成でも直前の正常な図を保持します。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 インターフェース変数表</h3>
      <p>引数・関数外変数・戻り値を一覧にし、それぞれを「入力 / 出力 / 入出力」と表示。コードとフローチャートが同色で連動します。判定は 3 つのルール表で駆動し、型と方向は手動編集も可能。</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8：1 つの変数を追う</h3>
      <p>変数にカーソルを置いて押すと、コード内の同名識別子にアンバーの輪が付き、フローチャートではその変数に触れるノードが元の色＋アンバー枠のまま残り、他は薄くなります。Esc で解除。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 制御フロー diff、テキストの行差分だけではない</h3>
      <p>文を対応付けたうえで各分岐点の出エッジを比較し、「しきい値だけ変えた」のか「保護構造を変えた」のかを判定。<code>--fail-on flow</code> は PR のゲートに使えます。</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 3 つの配布形態</h3>
      <p>Windows 用ポータブル exe＋ランチャー、Docker / wheel デプロイ、単一 HTML ファイル（Mermaid を埋め込んでオフライン閲覧可）。完全ローカルで、コードはマシン外に出ません。</p>
    </td>
  </tr>
</table>

---

## 🧭 出力例

**goto による統合エラー処理** —— 組込みコードで最も一般的な保護ロジックの書き方。3 つの `goto` が `shutdown` ラベルに集約されます：

<details>
<summary>フローチャートを展開（縦長画像）</summary>

![goto cleanup](../docs/images/example_goto.png)

</details>

**switch ステートマシン** —— 空の case からの fallthrough を含む：

![switch state machine](../docs/images/example_switch.png)

**do-while リトライループ** —— `break` による早期終了を含む：

<details>
<summary>フローチャートを展開（縦長画像）</summary>

![do-while retry](../docs/images/example_do_while.png)

</details>

**ネストした if/else-if の PI レギュレーター**：

<details>
<summary>フローチャートを展開（縦長画像）</summary>

![PI regulator](../docs/images/example_pi_loop.png)

</details>

---

## 🚀 クイックスタート

### 1. 入手方法：3 つの形態

| やりたいこと | 使うもの | 必要なもの |
|---|---|---|
| 自分の PC でダブルクリックして使う | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64；exe は依存なし、`start-web.bat` は Python 3.10+ |
| サーバーにデプロイ、LAN で共有 | `cflowchart-0.7.1-web.zip` | Docker、または Python 3.9+ |
| 図を 1 枚だけ人に送る | `-F html --inline-mermaid` で出力した単一 HTML | ブラウザのみ |

すべて [Releases](https://github.com/CallGuodg/cflowchart/releases) ページにあり、`SHA256SUMS.txt` も付属：

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Windows パッケージ（exe＋ランチャー）

解凍するとフォルダーが 1 つでき、入口が 2 つあります。どちらかを選んでください：

| 入口 | 起動するもの | 依存 | セキュリティポリシーでブロックされるか |
|---|---|---|---|
| `cflowchart.exe` | ローカルサーバー＋ブラウザー | なし（Python 同梱） | **される**、下記参照 |
| `start-web.bat` | 同上、引数も UI も同一 | Python 3.10+ | されない |

どちらを選ぶか分からなければ `start-web.bat` をダブルクリック。現在の Python にインストール済みの同バージョンパッケージ、同じフォルダーの wheel、隣のソースツリーを順に探し、`python -m cflowchart.cli serve` でサーバーを起動します。

exe はインタープリターを同梱しているので、Python が入っていないマシンで便利です。コマンドラインの使い方は同じフォルダーにあります：

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

初めて使うときはまず自己診断を。問題になりうる 3 点（同梱 UI リソース、C パーサー、Graphviz）が通っているか教えてくれます：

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

exe は単一ファイルでインストール不要、レジストリにも書き込みません。ファイルを削除すればアンインストール完了です。

> [!WARNING]
> **exe をダブルクリックすると「スマート アプリ コントロールにより、安全でない可能性があるアプリがブロックされました」と出る場合**
>
> そのマシンでは Windows 11 の Smart App Control が強制モードで有効です。カーネル層で
> 「署名済みかつ Microsoft の信頼がある」実行ファイルだけを通し、**未署名のものは本機で
> ビルドした直後でもすべてブロック**します。許可リストも除外設定もありません。ファイル名
> 変更、別フォルダーへの移動、ウイルス対策の除外、「ブロックの解除」、管理者として実行、
> いずれも効きません。
>
> 回避策：`start-web.bat` を使う、または wheel を `pip install` する。同じコード、同じ
> Web UI、同じ引数で、読み込みが `python.exe`（署名済み）経由になるためこのポリシーの
> 対象外になります。Smart App Control をオフにしても解決しますが、**一度オフにすると
> Windows を再インストールしない限り再び有効にできない**ため、社用 PC では通常許されず、
> 社内ツールのために触るのはおすすめしません。

### 3. Web UI のデプロイ

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

`http://<サーバーアドレス>:8765/` を開きます。パッケージにはプラットフォーム非依存の wheel も入っているので、Docker がないマシンでは直接：

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

LAN 共有、systemd サービス、Nginx リバースプロキシ、セキュリティ境界はパッケージ内の `DEPLOY.md` を参照。

### 4. pip インストール（全プラットフォーム）

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. ソースから

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

インストール後に `cflowchart` が見つからない場合、Python の `Scripts` ディレクトリが PATH にありません：

```bash
# 方法 1：モジュールとして呼び出す（常に使える）
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# 方法 2：Scripts ディレクトリを PATH に追加（Windows の例）
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. SVG 出力には Graphviz が必要

`-F dot` / `-F mermaid` / `-F html` / `serve` には不要です。`-F svg` だけが DOT のラスタライズに使います：

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

既定の場所にインストールしたが「PATH に追加」を忘れた場合でも、次の場所を自分で探します：
`%ProgramFiles%\Graphviz\bin`、`%LOCALAPPDATA%\Programs\Graphviz\bin`、`/opt/homebrew/bin`、`/usr/local/bin`。

> [!NOTE]
> **依存バージョンは固定済み**：`tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`。
> 0.25 以降の wheel には未署名のネイティブ拡張が含まれ、コード整合性ポリシー（WDAC）を有効にした
> Windows マシンでは `DLL load failed ... アプリケーション制御ポリシーによりこのファイルがブロックされました`
> と失敗します。原因と調査手順は [docs/limitations.md](../docs/limitations.md) を参照。

---

## 🖥 ライブエディター：コードとフローチャートの連動

```bash
python -m cflowchart.cli serve      # http://127.0.0.1:8765/ を自動で開く
cflowchart serve -p 8800 --no-browser
```

左にコードを書くと右に即座に図が出て、**1 文字変えると図も追従**します（入力停止 260 ms 後に再計算）。

- **貼り付けるだけ**：関数全体でも、関数本体だけでも可（自動で合成関数を包みます）
- **関数の切り替え**：右上のドロップダウンにファイル内の全関数が並びます
- **図からソースへジャンプ**：ノードをクリックすると、エディターが該当行へ移動して選択（IR にソース行番号を持たせた直接の効果）
- **構文が未完成でも落ちない**：解析失敗時は直前の正常な図を残し、ステータスバーにエラー表示。入力を続ければ自動回復
- **オフライン対応**：Mermaid はローカルサーバーから配信され、外部ネットワークに接続しません
- **完全ローカル**：`127.0.0.1` のみを待ち受け、コードはアップロードもディスク書き込みもされず、リロード後は localStorage から復元
- **2 つの更新モード**：`自動`は入力に追従、`手動`は編集後に更新して差分を図の上に描画（次節）
- **インターフェース変数表**：関数の下に、関数境界をまたぐすべての変数——引数、ファイルスコープ / 外部変数、戻り値——を方向と型付きで一覧表示し、コードとフローチャートを同期して着色（下記）
- **表も図も編集可能**：型と方向はドロップダウンで、変更するとコードハイライトとフローチャートに即座に反映（ローカルに保存され、次回も残る）
- **`Shift+F8` で変数を追跡**：変数にカーソルを置いて押すと、コードとフローチャートで同時にマーク

### インターフェース変数：何が入り、何が出るか

関数の下の表が答えるのは具体的な問いです：**この関数は呼び出し元から見えるものを何変更したのか**。

引数だけでは足りません。制御コードではファイルスコープ状態（`g_duty`、`g_fault`、CAN バッファー）がインターフェースであることが多く、引数なしの 20 行のタスクもグローバルを 3 つ読み 2 つ書きます。したがって判定基準は 2 つ：

1. **この関数内で定義された名前か** —— そうでなければ（引数も「そうでない」が別扱い）インターフェース候補；
2. **本体がそれを読むか書くか** —— ポインターかどうかではなく、これで方向を決める。

| 書き方 | 判定 | 理由 |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | 出力 | ポインターでしか書けない形。呼び出し元のメモリーを書き換える |
| `*acc += 1` / `(*p)++` | 入出力 | 先に読んでから書くので、入力でも出力でもある |
| `p = q` / `c.f = x`（引数） | 呼び出し元は不変 | ローカルコピーを変更。説明列に明記 |
| `g.f = x`（ファイルスコープ変数） | 出力 | 他の関数からも読める共有状態 |
| 右辺や条件にのみ出現 | 入力 | |
| 一度も出現しない | 未使用 | リファクタリングの残骸であることが多い |

「由来」列は 3 種類：`引数`、`ファイルスコープ`（このコード内に宣言が見つかり、型も記入）、`外部`（宣言がここになく、型は `—`）。戻り値は独立した行で、どの行・どの式から来たかを説明列に明記します。

以下はインターフェース変数に含めません：関数呼び出し名、ローカル変数（`for (int i = ...)` を含む）、構造体メンバー名、ラベル、全大文字の定数と `#define`（`OCP_LIMIT` は限界値であり信号ではない）。ポインターのアドレスを他の関数に渡す場合、方向は推測せず「アドレスを `Adc_Read()` に渡した、書き込まれる可能性あり」と注記します。

色は 3 か所で一貫します：コードでは薄青背景 = 入力、薄緑背景 = 出力、青背景＋緑下線 = 入出力；フローチャートではこれらの変数を参照するノードが同じ塗りと枠を使用；表のタグも同系色。表の任意の行をクリックすると、エディターがその変数が現れる行へ移動します。右側の「表をコピー」はタブ区切りで Excel にそのまま貼り付け可能、「MD」は Markdown 表を出しドキュメントや PR に貼れます。

> [!NOTE]
> これは構文レベルの判定であり、型チェックでもコールグラフでもありません：ポインターを
> **別の関数**に渡してそこで書き戻される場合、ここからは見えないためアドレスの受け渡しだけを
> 注記します。`struct` の値渡し引数のメンバーへの代入は、呼び出し元に届かないためローカル変更扱いです。

#### 判定が間違っていたら：ルール表を変える

判定ルールは `if` に散らばっておらず、`src/cflowchart/interface.py` 冒頭の 3 つの表にあります：

| 表 | 担当範囲 |
| --- | --- |
| `CANDIDATE_RULES` | 表に入れない名前：引数、関数内定義、マクロ、全大文字定数、呼び出し先関数 |
| `WRITE_FORMS` / `LOCAL_FORMS` | 代入先の形ごとに「呼び出し元のメモリーを書く」か「ローカルコピーだけ」か |
| `DIRECTION_RULES` | 根拠 → 方向。上から最初に一致した行を採用し、最後の行が「未使用」のフォールバック |

ルールを追加する = 表に 1 行追加する。スキャナー、Web の表、UI の「ルール」パネルは同じオブジェクトを読むため、ドキュメントと実装が食い違うことはありません。UI で「ルール」をクリックすると、この 3 つの表（優先順位含む）がそのまま表示されます。

#### 型と方向は編集可能

ルール表はヒューリスティックであり、コードを読む人の方が正確なことがよくあります。表の `型` と `方向` 列はドロップダウンです：

- 方向：入力 / 出力 / 入出力 / 未使用、さらに「↺ 推定に戻す（入出力）」でツールの判定へ復帰；
- 型：基本型、固定幅整数、ポインターの 3 グループのよくある表記、さらに「カスタム…」；
- 変更は関数ごとに localStorage へ保存：次の入力時も次回のページ表示時も残る。編集済みセルには `●` が付き、
  説明列に「方向を手動指定（推定は入出力）」と出るので元の判定も失われない；
- 方向を変えるとリクエストに `overrides` が付いて再描画 —— コードハイライトとフローチャート塗りが一緒に変わり、
  表は「入力」なのに図が緑のまま、ということは起きない；
- 型は人に見せる・エクスポートするためのラベルで、分析には関与しない；
- `return` の行は編集不可：方向は関数シグネチャで決まる出力です。

#### Shift+F8：ひとつの変数を追う

変数にカーソルを置いて `Shift+F8`（またはコード領域右上の「⌖ ハイライト」）：コード内の同名識別子すべてに
アンバーの輪が付き、フローチャートでその変数に言及するノードは元の色にアンバー枠が付き、他のノードは薄くなります。
ヘッダーに `g_duty · コード 4 · 図 4 · Esc` が表示されます。もう一度押すか `Esc` で解除。照合は単語単位
（`out` は `outer` を光らせない）、現在の関数内のみ。ハイライト位置が画面外なら自動でスクロールします。

### 編集後は更新ボタンで差分を見る

実際の使い方は「入力しながら図を見続ける」より、「一版修正した後に**今回分岐を動かしたか**確認する」ことが多いです。
そのため UI には 2 つのモードがあります：

| モード | 動作 |
|---|---|
| 自動（既定） | 入力停止 260 ms 後に再計算。図は常に現在のコード |
| 手動 | 自動再計算しない。編集後 `⟳ 更新`（または `Ctrl+Enter`）で再描画し、ベースラインとの差分を**この図の上に直接描く** |

![web diff](../docs/images/web_diff.png)

- 緑 = 追加された文、アンバー = 文のテキストが変化、赤い破線枠 = ベースラインにあり現在は削除された文
  （削除された文は新しい図に位置がないため、見出し付きの破線領域にまとめて表示。黙って消えない）
- 下部バーに件数と結論を表示：「制御フローが変化」/「文テキストのみ変化」/「ベースラインと一致」
- 件数ラベルをクリックで該当ノードへジャンプ（同種が複数ある場合は連続クリックで巡回）。「明細」をクリックで項目一覧、行をクリックでノードを特定しソースを選択
- 「⚑ ベースライン」で現在のコードを起点に再設定。設定しないとベースラインは手動モードに入った時点のままで、編集するほど差分が積み上がる
- 更新前はヘッダーに「未更新」と表示され、図全体が薄くなる —— 古い図を最新のふりをして見せるより正直

2 つの図を並べて目で比べない理由：並べれば「どこが違うか」は分かるが、「分岐が残っているか」は分からない。
差分を 1 つの図に描けば、比較の手間が減るうえ、「制御フローが変わったか」という説明すべき結論も得られます。

### 単一 HTML ファイルもオフラインで閲覧可能

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB、Mermaid は CDN
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB、ネットなしで閲覧可
```

既定で CDN を使うのはファイルを小さく保つためです。社内ネットワークや製造ラインのマシンでは `--inline-mermaid` で Mermaid を同梱し、ダブルクリックで閲覧できます。

---

## 🔀 2 つのバージョンを比較：diff

コードレビューで本当に答えるべき問いは「何行変わったか」ではなく、**分岐構造が変わったか**です。
しきい値を 48.0 V から 46.0 V に変えたり、保護判断を 1 つこっそり削ったりするのは、テキスト diff では小さく見えてもまるで別です。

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

| 出力 | 用途 |
|---|---|
| `-F text`（既定） | ターミナルと CI ログ。1 変更 1 行、旧/新行番号付き |
| `-F html` | 左右並列の前後比較図。ノードを added / removed / changed で着色 |
| `-F mermaid` `-F dot` `-F svg` `-F json` | PR コメントに貼る、他のツールに渡す |

```bash
# 分岐構造が変わったときだけ終了コード 1。しきい値だけの変更では止めない
cflowchart diff old.c new.c --fail-on flow

# どんな差異でも終了コード 1
cflowchart diff old.c new.c --fail-on change

# git と組み合わせる（旧版を履歴から取得）
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### 「テキスト変更」と「構造変更」の見分け方

2 段階で、どちらも CFG 上で行います：

1. **まず文のテキストで対応付ける**（LCS）。行番号のずれ、コメントの追加・削除、別の場所への数行挿入は対応関係を壊しません。
2. **次に各分岐点の出エッジを比較**（T / F / case の行き先）。後継が 1 つしかない文については「次の文がどれか」を比較しません。
   それは隣に行が挿入されただけで制御フローが変わったわけではないからです —— これが誤報の主因で、最も難しい部分です。

分類は 4 種類のみ：`+` 追加、`-` 削除、`~` テキスト変化、`~` 分岐先変化。最終行に結論：`control flow: CHANGED` か `unchanged`。

間違えやすい点：**条件を別の条件に置き換える**のと、**同じ条件のしきい値を変える**のは、図の形が完全に同じで、
違いは条件のテキストだけです。そこで類似度で分けます：

| 変更 | 類似度 | 判定 |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | 同じ文のしきい値変更：テキスト変化であり構造変化ではない（`--fail-on flow` は通す） |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | 分岐 1 つ削除＋1 つ追加：構造変化 |

しきい値は 0.7。短い条件は共有する構文（`> `、`.0f`）が多く、0.5 だと「保護条件を入れ替えた」変更を
「数値を変えただけ」と誤報します。これはこのツールが絶対に見逃してはならない変更種別です。

---

## 🚫 既存ツールを使わない理由

| ツール | 問題 |
|---|---|
| Doxygen + graphviz | 出力はコールグラフで、関数内フローチャートではない |
| cflow | テキスト形式のコールツリーで、図を出さない |
| 各種オンライン AI ツール | 図が再現できない、構造がしばしば誤る、コードが外部に出る |
| libclang 系 | コードが完全にコンパイルできることを要求。TI C2000 の `__interrupt`、`#pragma CODE_SECTION`、Infineon の `__attribute__` で一発で全滅する |

本ツールは tree-sitter で**耐障害性のある構文解析**を行い、文の構造だけを取り出して意味解析はしません：

- コンパイラ拡張を含むコード → そのまま解析
- 未定義マクロあり → 影響なし
- 構文エラーあり → 局所的に読み飛ばし、残りは通常どおり出力

---

## 🌐 対応する制御構文

| 構文 | 状態 | 備考 |
|---|---|---|
| `if` / `else if` / `else` | ✅ | T/F 分岐ラベル付き |
| `for` | ✅ | 初期化・条件・更新を分離 |
| `while` | ✅ | 戻りエッジが正しい |
| `do-while` | ✅ | 条件がループ本体の後 |
| `switch` / `case` / `default` | ✅ | **空の case からの fallthrough を含む** |
| `break` / `continue` | ✅ | 最も近いループまたは switch に正しく束縛 |
| `goto` / ラベル | ✅ | 前方・後方ジャンプ、複数 goto の収束に対応 |
| `return` | ✅ | 複数の return が 1 つの出口を共有 |
| ネストした組み合わせ | ✅ | switch 内の break が外側のループに誤接続しない |
| コメント | ✅ | 自動で無視、ノードを生成しない |
| 裸の文ブロック | ✅ | 関数本体だけ貼っても図が出る |
| コンパイラ拡張キーワード | ✅ | 耐障害的に読み飛ばし |

---

## 🎛 コマンドラインと Python API

### コマンドライン

```bash
# ファイル内の全関数を一覧表示
cflowchart motor.c -l

# 既定は DOT を stdout に出力
cflowchart motor.c

# 関数を指定して SVG を出力
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# インタラクティブな単一ファイル Web ページ（Mermaid は CDN、3 KB）
cflowchart motor.c -f isr_adc -F html -o isr.html

# 社内ネットワーク / 製造ライン：Mermaid を HTML に埋め込んでオフライン閲覧
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# ライブエディターを開く
cflowchart serve

# ファイル内の全関数を一括出力
cflowchart motor.c -a -F svg -o out/

# 貼り付けたコード断片を直接解析
cflowchart - -F mermaid < snippet.c

# 構造自己点検：孤立ノードや出口なしなどを検査
cflowchart motor.c -f ctrl_loop --check --stats

# インストール後の自己診断：リソース、パーサー、Graphviz
python -m cflowchart.cli doctor

# 2 バージョンを比較：分岐構造が変わったか
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| オプション | 説明 |
|---|---|
| `-f, --function` | 対象関数名 |
| `-i, --index` | インデックスで関数を選択、既定 0 |
| `-l, --list` | すべての関数定義を一覧表示 |
| `-a, --all` | 全関数を一括出力（`-o` が必要） |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | 出力ファイルまたはディレクトリ |
| `--check` | 図構造の問題を報告 |
| `--stats` | ノードと分岐の統計を表示 |
| `--wrap` | ラベルの折り返し幅 |
| `--splines` | エッジの経路方式、既定 `polyline` |
| `--inline-mermaid` | `-F html` 時に Mermaid をページへ埋め込む（オフライン可、約 3.3 MB） |
| `serve` | サブコマンド：ライブエディターを起動（`-p` ポート / `--host` / `--no-browser`） |
| `diff` | サブコマンド：2 バージョンの関数の制御フローを比較（前節参照） |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# 各ノードはソース行番号を持ち、ジャンプバックできる
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 設計上のトレードオフ

以下は意図的な決定であり、未完成ではありません：

**1. マクロは展開しない。**
`duty = MAX(a, b);` は図上で 1 つの「MAX を呼ぶ」処理ボックスになり、三項演算子には展開されません。
理由：制御ループをレビューするエンジニアが必要とする粒度は「MAX を呼んだ」であり、展開すると逆に読みにくくなるからです。

**2. 短絡評価は分割しない。**
`if (a && b && c)` は条件全体を 1 つの菱形で描き、3 つのネストした菱形にはしません。
厳密な CFG は 3 つの判断ノードに分けますが、その図は読めません。

**3. `break` / `continue` に専用ノードは作らない。**
分岐エッジから合流点へ直接（破線で）つなぎ、`break` とだけ書いた箱が並ぶのを避けます。

**4. `else` のない `if` には小さな合流ドットを置く。**
構造的に正しいための必要条件 —— 偽分岐に落ちる場所が必要だからです。小さく描き、視覚的に邪魔をしません。

**5. 既定の経路は `ortho` ではなく `polyline`。**
直交経路はより「エンジニアリング風」に見えますが、実測ではラベルが空白地帯へ押し出され、線分がボックスを突き抜けます。`--splines ortho` で切り替え可能。

---

## 🔧 アーキテクチャ

中核の資産は描画ではなく、中間層の CFG です。新しい出力形式（PlantUML、draw.io、Visio XML）を追加するには renderer を 1 つ書くだけで分析コードには触れません。
Web UI も同様で、CFG のもう 1 つの消費者にすぎません —— ブラウザー内で C の解析は一切行わないため、UI が CLI と異なる図を出すことは原理的にありません。

```
C ソース
  │
  ├─ parser.py      tree-sitter で解析し、関数定義を特定
  │                   ↓
  ├─ ir.py          CFG データモデル（Node / Edge、各ノードにソース行番号）
  │                   ↓
  ├─ cfg.py         AST → CFG を再帰下降で構築
  │                   · break/continue は遅延解決（対象ノードが未生成）
  │                   · goto 目標を事前スキャン（前方ジャンプ対応）
  │                   ↓
  ├─ interface.py   関数境界：どの変数が入り、どれが出るか（3 つのルール表＋構文スキャン）
  │                   · CANDIDATE_RULES  インターフェースにしないもの
  │                   · WRITE_FORMS      呼び出し元へ書く代入
  │                   · DIRECTION_RULES  根拠 → 方向、表駆動
  │                   ↓
  ├─ diff.py        2 つの CFG の構造比較（文の対応付け＋出エッジ比較）
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         ローカル HTTP サーバー：POST /api/render → Mermaid＋ノード行番号
                    （baseline 付きなら diff.py で比較し差異を図に描画；
                      overrides 付きなら方向を先に適用してから着色；GET /api/rules でルール表を返す）
                    web_assets/ フロントエンド（フレームワーク・ビルド工程なし）＋ローカル Mermaid

packaging/          配布層、実行時には関与しない
  ├─ cflowchart.spec  PyInstaller onefile 設定（アイコン、バージョン情報、リソース収集）
  ├─ build.py         全成果物を一括ビルド＋アーカイブ内容を検証
  ├─ Dockerfile       Web UI イメージ（python:3.12-slim、非 root、ヘルスチェック）
  └─ DEPLOY.md        デプロイ手順：Docker / systemd / LAN / セキュリティ境界
```

**静的解析と表示は厳密に分層**：parser / ir / cfg / interface / diff は決定論的な静的解析で、同じコードから毎回同じ図が得られます。
renderer と Web UI は単なる消費者です。ブラウザー内で C の解析を行わないため、UI が CLI と異なる図を出すことは原理的にありません。

---

## ⚠ 既知の制限

- **マクロは展開しない**ため、`#define` 内の制御フローは見えません。
- **`goto` ラベルは同一関数内でのみ解決**（関数をまたぐのは C でも禁止）。
- **`switch` 内の `if` にネストした `case`**（Duff's device など）は通常処理に退化します。
- **関数ポインター呼び出し、インラインアセンブリー**は通常の文として扱います。
- **非常に長い関数**（数百ノード）は図が横幅いっぱいになります。先に `--stats` で規模を確認してください。
- 複雑な図は PNG より SVG で出力し、ビューアーで拡大してください。
- **Web UI のパネル幅はサーバー側に保存されず**、ブラウザーの localStorage のみ。ブラウザーを変えると再度ドラッグが必要。
- **Web UI は一度に 1 関数のみ描画**。複数関数はドロップダウンで切り替えるか `-a` で一括出力。
- **Web の比較ベースラインは現在のタブ内のみ**：コードは localStorage に保存されますがベースラインは保存されず（大きくなりうる）、リロードで失われます；
  ベースラインは関数ごとで、関数を切り替えるとクリアされます。
- **diff は文のテキストで対応付け**：全体を書き直す（別の実装方針にするなど）と「まとめて削除＋まとめて追加」と表示され、行単位の変更にはなりません —— その場合はテキスト diff が適切です。
- **diff の「分岐先が変化」は実際の分岐点のみに適用**：ある分岐に文を 1 つ追加しても「文が 1 つ追加」で「分岐が変化」ではありません。誤報を抑制する意図的な結果で、`--fail-on flow` がそのマージを止めるべきかの基準です。

---

## 🤝 開発とリリース

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162 のテストケースが、間違えやすい形状すべてと開発中に修正した実バグ（`goto` 後のコード消失、コメントが文として扱われる、
Mermaid 短ラベルのエスケープ漏れ、空円ノード、case エッジラベルの重複、ダークテーマで文字が読めない、保護条件の入れ替えが
しきい値変更と誤判定、`p = q` が出力引数と誤判定）をカバーし、回帰を防ぎます。

フロントエンドにビルド工程はありません：`web_assets/app.js` や `app.css` を変更してページを再読み込みするだけ。サーバーは毎リクエストでディスクから読みます。

### ブランチモデル

4 つのブランチ層が一方向に流れ、ルールは 3 つ：

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──分岐──▶  release/*
```

- `feature/*` は `develop` にのみマージ可能
- `main` は `develop` からのみマージ可能
- `release/*` は `main` からのみ分岐可能

完全なルール、検証マトリックス、リリース手順、ブランチポリシー検査をサーバー側の強制ゲートに変える方法は
[`docs/branching.md`](../docs/branching.md) を参照。コミット前にローカルガードの有効化を推奨：

```bash
git config core.hooksPath .githooks
```

### パッケージングとリリース

```bash
python packaging/build.py          # 一括で全部：exe、wheel、sdist、2 つの zip、SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

`dist/` にあるものがそのまま Releases にアップロードされます。知っておくべきことが 2 つ：

- **exe は PyInstaller onefile**、spec は `packaging/cflowchart.spec`。ビルドスクリプトは成果物を展開し、
  `web_assets`（3.3 MB の Mermaid 含む）と 2 つの tree-sitter 拡張が本当に入っているかを確認します ——
  1 つ欠けてもビルドは成功し、ユーザーがクリックした瞬間に壊れます。
- **ビルドマシン自身が生成した exe を実行できるとは限らない。** アプリケーション制御ポリシーが有効なマシンは
  未署名 exe をすべてブロックします。その場合スクリプトは自動でモジュール方式のオフラインデモを生成し、
  一行の説明を出力してビルドを中断しません。
- `doctor` サブコマンドは「インストール後に本当に動くか」のためにあり、実際に C を解析し UI リソースを
  読み込みます。ファイルの有無を確認するだけではありません。

---

## 🗺 ロードマップ

- [ ] 複数関数の統合ビュー（コールチェーン＋内部制御フロー）
- [x] インタラクティブ UI：左右リンク編集、ノードクリックでソースジャンプ（`cflowchart serve`）
- [ ] パスハイライト（入口から選択ノードまでの経路を着色）
- [ ] VS Code 拡張：関数を右クリックして図を出力
- [x] `--diff` モード：2 バージョンの関数の制御フロー差分（コードレビュー用途）
- [x] diff を Web UI へ統合（`-F html` は左右並列；`serve` は手動更新後に図へ差分を重ねる）
- [x] パッケージ配布：Windows 単一 exe、wheel、Docker デプロイパッケージ、GitHub Release
- [ ] サイクロマティック複雑度 / ネスト深度レポート

---

<p align="center">
  <strong>コードを眺めて制御フローを推測するのはやめよう。放り込んで、描かせよう。</strong>
</p>

<p align="center">
  <sub><a href="../LICENSE">MIT License</a> · © Hanson</sub>
</p>
