<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>C 함수 소스 코드를 그대로 표준 ISO 5807 순서도로 변환합니다.</strong>
  <br />
  <em>컴파일이 통과할 필요도, 헤더 파일도, 매크로 정의도 없습니다 — <code>.c</code> 파일을 넣으면 바로 그림이 나옵니다.</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-개발과-릴리스"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja-JP.md">日本語</a> | <a href="README.ko-KR.md">한국어</a> | <a href="README.es-ES.md">Español</a> | <a href="README.tr-TR.md">Türkçe</a> | <a href="README.ru-RU.md">Русский</a> | <a href="README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="../docs/images/web_ui.png" alt="cflowchart 라이브 에디터: 왼쪽 C 코드, 오른쪽 순서도, 아래 인터페이스 변수 표" width="880" />
</p>

---

**2만 줄짜리 충전기 펌웨어를 인수했습니다. 보호 로직은 여러 겹의 `if`와 수많은 `goto cleanup` 속에 묻혀 있습니다 — 어디서부터 봐야 할까요?**

cflowchart는 차량용 전원, 충전기, 모터 제어처럼 C가 중심이고 제어 흐름이 복잡하며 `goto cleanup`과 상태 머신 `switch`를 많이 쓰는 임베디드 펌웨어를 위해 만들어졌습니다. tree-sitter로 **관용적 구문 분석**을 하며 문장 구조만 읽고 의미 분석은 하지 않습니다. 컴파일러 확장이 있는 코드도 그대로 파싱되고, 정의되지 않은 매크로는 영향이 없으며, 구문 오류는 국부적으로 건너뛰고 나머지는 그대로 그림으로 만듭니다.

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **목표는 복잡해 보이는 그림이 아니라, 분기가 어떻게 흐르고 변수가 어디서 오며 수정이 제어 흐름을 바꿨는지 한눈에 보이는 그림입니다.**

<p align="center"><sub>
<a href="#-기능">기능</a> · <a href="#-실행-예시">실행 예시</a> · <a href="#-빠른-시작">빠른 시작</a> · <a href="#-라이브-에디터-코드와-순서도-연동">라이브 에디터</a> · <a href="#-두-버전-비교-diff">제어 흐름 diff</a> · <a href="#-cli와-python-api">사용법</a> · <a href="#-아키텍처">아키텍처</a> · <a href="#-알려진-제한">제한</a> · <a href="#-로드맵">로드맵</a>
</sub></p>

---

## ✨ 기능

> [!TIP]
> 모양부터 보고 싶다면 [실행 예시](#-실행-예시)로, 바로 써보고 싶다면 [빠른 시작](#-빠른-시작)으로 가세요.

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 컴파일 없이 관용적으로 파싱</h3>
      <p>tree-sitter는 문장 구조만 읽습니다: <code>__interrupt</code>, <code>#pragma CODE_SECTION</code>, <code>__attribute__</code>, 정의되지 않은 매크로, 쓰다 만 문법도 그림이 나오며 함수 전체가 실패하지 않습니다.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 라이브 편집, 코드와 순서도 연동</h3>
      <p>왼쪽에 코드를 쓰면 오른쪽에 즉시 그림이 나오고 입력이 멈춘 뒤 260 ms 후 다시 계산합니다. 노드를 클릭하면 소스 줄로 이동합니다. 문법이 미완성이어도 마지막 정상 그림을 유지합니다.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 인터페이스 변수 표</h3>
      <p>매개변수, 파일 범위 변수, 반환값을 나열하고 각각을 입력 / 출력 / 입출력으로 표시합니다. 코드와 순서도가 함께 색칠됩니다. 판정은 세 개의 규칙 표로 구동되며 타입과 방향을 직접 편집할 수 있습니다.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8: 변수 하나 따라가기</h3>
      <p>변수 위에 커서를 두고 누르면 코드의 모든 동일 식별자에 호박색 고리가 생기고, 순서도에서 그 변수를 언급하는 노드는 원래 색에 호박색 테두리가 붙으며 나머지는 흐려집니다. Esc로 해제.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 제어 흐름 diff, 텍스트 줄 차이 그 이상</h3>
      <p>문장을 정렬한 뒤 각 분기점의 나가는 간선을 비교해 "임계값만 바꿨는지" "보호 구조를 바꿨는지" 판단합니다. <code>--fail-on flow</code>를 PR 게이트로 쓸 수 있습니다.</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 세 가지 배포 형태</h3>
      <p>Windows 무설치 exe + 런처, Docker / wheel 배포, 단일 HTML 파일(Mermaid 내장으로 오프라인 열람). 완전 로컬이며 코드는 기기를 떠나지 않습니다.</p>
    </td>
  </tr>
</table>

---

## 🧭 실행 예시

**goto 기반 통합 오류 처리** — 임베디드 코드에서 가장 흔한 보호 로직 패턴, 세 개의 `goto`가 `shutdown` 레이블로 모입니다:

<details>
<summary>순서도 펼치기 (긴 이미지)</summary>

![goto cleanup](../docs/images/example_goto.png)

</details>

**switch 상태 머신** — 빈 case에서의 fallthrough 포함:

![switch state machine](../docs/images/example_switch.png)

**do-while 재시도 루프** — 조기 종료 `break` 포함:

<details>
<summary>순서도 펼치기 (긴 이미지)</summary>

![do-while retry](../docs/images/example_do_while.png)

</details>

**중첩 if/else-if PI 레귤레이터**:

<details>
<summary>순서도 펼치기 (긴 이미지)</summary>

![PI regulator](../docs/images/example_pi_loop.png)

</details>

---

## 🚀 빠른 시작

### 1. 받기: 세 가지 형태

| 하려는 일 | 받을 것 | 필요한 것 |
|---|---|---|
| 내 PC에서 더블클릭으로 실행 | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64; exe는 의존성 없음, `start-web.bat`는 Python 3.10+ |
| 서버에 배포, LAN 공유 | `cflowchart-0.7.1-web.zip` | Docker 또는 Python 3.9+ |
| 그림 한 장만 남에게 보여주기 | `-F html --inline-mermaid`로 만든 단일 HTML | 브라우저만 |

모두 [Releases](https://github.com/CallGuodg/cflowchart/releases) 페이지에 있으며 `SHA256SUMS.txt`가 함께 있습니다:

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Windows 패키지 (exe + 런처)

압축을 풀면 폴더 하나가 나오고 진입점이 두 개 있습니다. 아무거나 고르세요:

| 진입점 | 실행 내용 | 의존성 | 보안 정책에 막히나 |
|---|---|---|---|
| `cflowchart.exe` | 로컬 서버 + 브라우저 | 없음 (Python 내장) | **막힘**, 아래 참고 |
| `start-web.bat` | 동일, 인자와 UI도 동일 | Python 3.10+ | 안 막힘 |

어느 쪽을 고를지 모르면 `start-web.bat`를 더블클릭하세요. 현재 Python에 설치된 동일 버전 패키지, 같은 폴더의 wheel, 옆의 소스 트리를 순서대로 찾아 `python -m cflowchart.cli serve`로 서버를 띄웁니다.

exe는 인터프리터를 내장하므로 Python이 없는 기기에서 편합니다. 명령줄 사용법은 같은 폴더에 있습니다:

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

처음에는 자가 진단부터 돌리세요. 문제 될 수 있는 세 가지(내장 UI 리소스, C 파서, Graphviz)가 실제로 되는지 알려줍니다:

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

exe는 단일 파일, 무설치, 레지스트리 쓰기 없음 — 파일을 지우면 제거 끝입니다.

> [!WARNING]
> **exe를 더블클릭하면 "스마트 앱 컨트롤이 안전하지 않을 수 있는 앱을 차단했습니다"가 뜨는 경우**
>
> 그 기기는 Windows 11 Smart App Control이 강제 모드로 켜져 있습니다. 커널 수준에서
> "서명되어 있고 Microsoft 신뢰도가 있는" 실행 파일만 허용하며, **서명되지 않은 것은
> 로컬에서 방금 빌드한 것까지 모두 차단**합니다. 허용 목록도 제외 항목도 없습니다.
> 파일 이름 변경, 폴더 이동, 백신 예외, 속성의 "차단 해제", 관리자 권한 실행 모두
> 소용없습니다.
>
> 해결책: `start-web.bat`를 쓰거나 wheel을 `pip install` 하세요. 같은 코드, 같은 Web UI,
> 같은 인자이며 단지 `python.exe`(서명됨)로 불러오기 때문에 이 정책의 대상이 아닙니다.
> Smart App Control을 끄는 것도 방법이지만 **한 번 끄면 Windows를 다시 설치해야만 다시
> 켤 수 있고**, 회사 기기에서는 보통 허용되지 않으므로 내부 도구를 위해 건드리지 않는
> 것이 좋습니다.

### 3. Web UI 배포

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

`http://<서버-주소>:8765/`를 엽니다. 번들에 플랫폼 독립 wheel도 들어 있으니 Docker가 없는 기기는 바로:

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

LAN 공유, systemd 서비스, Nginx 리버스 프록시, 보안 경계는 번들 안 `DEPLOY.md`를 보세요.

### 4. pip 설치 (모든 플랫폼)

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. 소스에서

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

설치 후 `cflowchart`를 찾을 수 없다면 Python의 `Scripts` 디렉터리가 PATH에 없는 것입니다:

```bash
# 방법 1: 모듈로 호출 — 항상 사용 가능
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# 방법 2: Scripts 디렉터리를 PATH에 추가 (Windows 예시)
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. SVG 출력에는 Graphviz가 필요

`-F dot` / `-F mermaid` / `-F html` / `serve`는 필요 없고 `-F svg`만 DOT를 래스터화합니다:

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

기본 위치에 설치했지만 "PATH에 추가"를 잊었어도 찾습니다: `%ProgramFiles%\Graphviz\bin`, `%LOCALAPPDATA%\Programs\Graphviz\bin`, `/opt/homebrew/bin`, `/usr/local/bin`을 직접 확인합니다.

> [!NOTE]
> **의존성 버전 고정**: `tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`.
> 0.25 이상 wheel은 서명되지 않은 네이티브 확장을 포함해 코드 무결성 정책(WDAC)이 켜진
> Windows 기기에서 `DLL load failed ... 응용 프로그램 제어 정책이 이 파일을 차단했습니다`로 실패합니다.
> 원인과 조사 과정은 [docs/limitations.md](../docs/limitations.md)를 보세요.

---

## 🖥 라이브 에디터: 코드와 순서도 연동

```bash
python -m cflowchart.cli serve      # http://127.0.0.1:8765/ 자동 열기
cflowchart serve -p 8800 --no-browser
```

왼쪽에 코드를 쓰면 오른쪽에 즉시 그림이 나오고, **한 글자만 바꿔도 그림이 따라옵니다**(입력 정지 260 ms 후 재계산).

- **붙여넣기만 하면 됨**: 함수 전체도, 함수 본문만도 가능(자동으로 합성 함수를 감쌉니다)
- **함수 전환**: 오른쪽 위 드롭다운에 파일의 모든 함수가 자동으로 나열됩니다
- **노드 클릭 시 소스로 이동**: 아무 노드나 클릭하면 에디터가 해당 줄로 이동해 선택합니다(IR에 소스 줄 번호를 넣은 직접적 효과)
- **문법이 미완성이어도 안 깨짐**: 파싱 실패 시 마지막 정상 그림을 유지하고 상태 표시줄에 오류를 보여주며, 계속 입력하면 자동 복구
- **오프라인 사용 가능**: Mermaid는 로컬 서버가 제공하며 외부 네트워크에 연결하지 않습니다
- **완전 로컬**: `127.0.0.1`만 수신, 코드는 업로드·디스크 기록 없음, 새로고침 후 localStorage로 복원
- **두 가지 새로고침 모드**: `자동`은 입력을 따라가고, `수동`은 편집 후 새로고침하면 차이를 그림 위에 그립니다(다음 절)
- **인터페이스 변수 표**: 함수 아래에 함수 경계를 넘는 모든 변수 — 매개변수, 파일 범위 / 외부 변수, 반환값 — 를 방향과 타입과 함께 나열하고 코드·순서도와 함께 색칠(아래 참고)
- **표와 그림 모두 편집 가능**: 타입과 방향은 드롭다운이며 변경 즉시 코드 하이라이트와 순서도에 반영(로컬에 저장되어 다음에도 유지)
- **`Shift+F8`로 변수 추적**: 변수 위에 커서를 두고 누르면 코드와 순서도에 동시에 표시

### 인터페이스 변수: 무엇이 들어오고 무엇이 나가는가

함수 아래 표가 답하는 구체적 질문은 이것입니다: **이 함수가 호출자가 볼 수 있는 것을 무엇을 바꿨는가**.

매개변수만으로는 부족합니다. 제어 코드에서는 파일 범위 상태(`g_duty`, `g_fault`, CAN 버퍼)가 인터페이스인 경우가 많고, 매개변수 없는 20줄 태스크도 전역 변수 세 개를 읽고 두 개를 씁니다. 따라서 판정 기준은 두 가지:

1. **이 함수 안에서 정의된 이름인가** — 아니면(매개변수도 "아님"이지만 별도 분류) 인터페이스 후보;
2. **본문이 그것을 읽는가 쓰는가** — 포인터인지 여부가 아니라 이것이 방향을 결정합니다.

| 쓰인 형태 | 판정 | 이유 |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | 출력 | 포인터로만 가능한 대입, 호출자의 메모리를 바꿈 |
| `*acc += 1` / `(*p)++` | 입출력 | 먼저 읽고 쓴다, 입력이자 출력 |
| `p = q` / `c.f = x` (매개변수) | 호출자 불변 | 로컬 복사본만 변경, 설명 열에 표시 |
| `g.f = x` (파일 범위 변수) | 출력 | 다른 함수도 읽을 수 있는 공유 상태 |
| 오른쪽이나 조건에만 등장 | 입력 | |
| 한 번도 등장 안 함 | 미사용 | 대개 리팩터링 후 남은 매개변수 |

"출처" 열은 세 가지를 구분합니다: `매개변수`, `파일 범위`(이 코드에서 선언을 찾았고 타입도 채움), `외부`(선언이 여기 없어 타입은 `—`). 반환값은 별도 행이며 설명 열에 어느 줄, 어느 식에서 왔는지 적습니다.

인터페이스 변수에 포함되지 않는 것: 함수 호출 이름, 지역 변수(`for (int i = ...)` 포함), 구조체 멤버 이름, 레이블, 전대문자 상수와 `#define`(`OCP_LIMIT`는 한계값이지 신호가 아님). 포인터 주소를 다른 함수에 넘길 때는 방향을 추측하지 않고 "주소를 `Adc_Read()`로 넘김, 쓰일 수 있음"이라고만 표시합니다.

색은 세 곳에서 일관됩니다: 코드에서 연한 파랑 배경 = 입력, 연한 초록 배경 = 출력, 파랑 배경 + 초록 밑줄 = 입출력; 순서도에서 이 변수를 참조하는 노드는 같은 채움과 테두리; 표의 태그는 같은 색 계열. 표의 아무 행이나 클릭하면 에디터가 그 변수가 나타나는 줄로 이동합니다. 오른쪽 "표 복사"는 탭 구분 텍스트라 Excel에 바로 붙일 수 있고, "MD"는 Markdown 표로 문서나 PR에 붙일 수 있습니다.

> [!NOTE]
> 이것은 구문 수준 판단이며 타입 검사도 콜 그래프도 아닙니다: 포인터를 **다른 함수**에 넘겨
> 거기서 쓰게 하는 경우 여기서는 보이지 않으므로 주소 전달만 표시합니다. `struct`를 값으로
> 넘긴 매개변수의 멤버 대입은 호출자가 볼 수 없으므로 로컬 수정으로 취급합니다.

#### 판정이 틀렸다면: 규칙 표를 바꾸기

판정 규칙은 `if` 여기저기에 흩어져 있지 않고 `src/cflowchart/interface.py` 맨 위의 세 표에 있습니다:

| 표 | 담당 |
| --- | --- |
| `CANDIDATE_RULES` | 표에 아예 넣지 않는 이름: 매개변수, 함수 내부 정의, 매크로, 전대문자 상수, 피호출 함수 |
| `WRITE_FORMS` / `LOCAL_FORMS` | 어떤 대입 대상이 호출자 메모리에 쓰는지, 무엇이 로컬 복사본만 바꾸는지 |
| `DIRECTION_RULES` | 근거 → 방향. 위에서 첫 일치 행을 채택, 마지막 행은 "미사용" 기본값 |

규칙 추가 = 표에 한 행 추가. 스캐너, 웹 표, UI의 "규칙" 패널이 같은 객체를 읽으므로 문서와 동작이 어긋날 수 없습니다. UI에서 "규칙"을 클릭하면 바로 이 세 표(우선순위 포함)가 보입니다.

#### 타입과 방향 편집 가능

규칙 표는 휴리스틱이고 코드를 읽는 사람이 더 잘 아는 경우가 많습니다. 표의 `타입`과 `방향` 열은 모두 드롭다운입니다:

- 방향: 입력 / 출력 / 입출력 / 미사용, 그리고 "↺ 추정값 복원(입출력)"으로 도구의 판단으로 복귀;
- 타입: 기본 타입, 고정폭 정수, 포인터 세 그룹의 흔한 표기, 그리고 "사용자 지정…";
- 변경은 함수별로 localStorage에 저장: 다음 입력이나 다음 페이지 열기 때도 유지; 편집한 셀에는 `●`가 붙고
  설명 열에 "방향 수동 지정(추정값은 입출력)"이 적혀 원래 판단이 사라지지 않음;
- 방향을 바꾸면 요청에 `overrides`가 붙어 다시 그려짐 — 코드 하이라이트와 순서도 채움이 함께 바뀌어
  표에는 "입력"인데 그림은 초록인 일이 생기지 않음;
- 타입은 사람이 보거나 내보내기 위한 레이블이며 분석에 참여하지 않음;
- `return` 행은 편집 불가: 방향은 함수 시그니처로 정해진 출력입니다.

#### Shift+F8: 변수 하나 따라가기

변수 위에 커서를 두고 `Shift+F8`(또는 코드 영역 오른쪽 위 "⌖ 하이라이트"): 코드의 모든 동일 이름 식별자에
호박색 고리가 생기고, 순서도에서 그 변수를 언급하는 노드는 원래 색에 호박색 테두리가 붙으며 다른 노드는 흐려집니다.
헤더에 `g_duty · 코드 4 · 그림 4 · Esc`가 표시됩니다. 다시 누르거나 `Esc`로 해제. 매칭은 단어 단위
(`out`은 `outer`를 켜지 않음)이며 현재 함수 안에서만 적용됩니다. 하이라이트 위치가 화면 밖이면 자동으로 스크롤합니다.

### 편집 후 새로고침으로 차이 보기

실제 사용은 "타이핑하며 계속 그림을 응시"하기보다 "한 판 수정한 뒤 **이번에 분기가 움직였는지** 확인"하는 경우가 많습니다.
그래서 UI에는 두 모드가 있습니다:

| 모드 | 동작 |
|---|---|
| 자동(기본) | 입력 정지 260 ms 후 재계산, 그림은 항상 현재 코드 |
| 수동 | 자동 재계산 안 함; 편집 후 `⟳ 새로고침`(또는 `Ctrl+Enter`)으로 다시 그리고 기준선과의 차이를 **이 그림 위에 직접** 표시 |

![web diff](../docs/images/web_diff.png)

- 초록 = 추가된 문장, 호박 = 문장 텍스트 변경, 빨간 점선 상자 = 기준선에 있었으나 지금 삭제된 문장
  (삭제된 문장은 새 그림에 위치가 없으므로 제목이 있는 점선 영역에 모아 표시, 조용히 사라지지 않음)
- 하단 바에 개수와 결론: "제어 흐름 변경됨" / "문장 텍스트만 변경됨" / "기준선과 일치"
- 개수 배지를 클릭하면 해당 노드로 이동(같은 종류가 여러 개면 연속 클릭으로 순환), "세부"를 클릭하면 항목별 목록, 행을 클릭하면 노드를 찾아 소스 선택
- "⚑ 기준선"은 현재 코드를 새 시작점으로 고정; 그러지 않으면 기준선은 수동 모드에 들어갔을 때의 버전으로 남아 편집할수록 차이가 누적됨
- 새로고침 전에는 헤더에 "새로고침 안 됨"이 표시되고 그림 전체가 흐려짐 — 오래된 그림을 최신인 척 보여주기보다 정직함

두 그림을 나란히 놓고 눈으로 비교하지 않는 이유: 나란히 보면 "어디가 다른지"는 보이지만 "분기가 아직 있는지"는 보이지 않습니다.
차이를 한 그림에 그리면 비교 한 번을 줄이고, 반드시 설명해야 할 결론(제어 흐름이 바뀌었는가)도 얻습니다.

### 단일 HTML 파일도 오프라인으로

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB, Mermaid는 CDN
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB, 네트워크 없이 열람
```

기본 CDN은 파일을 작게 유지하기 위해서입니다. 사내망과 생산 라인 기기에서는 `--inline-mermaid`로 Mermaid를 함께 넣어 더블클릭으로 열 수 있습니다.

---

## 🔀 두 버전 비교: diff

코드 리뷰에서 실제로 답해야 할 질문은 "몇 줄 바뀌었나"가 아니라 **분기 구조가 바뀌었나**입니다.
임계값을 48.0 V에서 46.0 V로 바꾸거나 보호 판단을 슬그머니 하나 없애는 것은 텍스트 diff에서는 작아 보여도 전혀 다릅니다.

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

| 출력 | 용도 |
|---|---|
| `-F text`(기본) | 터미널과 CI 로그, 변경 하나에 한 줄, 이전/새 줄 번호 포함 |
| `-F html` | 좌우 병렬 전후 비교 그림, 노드를 added / removed / changed로 색칠 |
| `-F mermaid` `-F dot` `-F svg` `-F json` | PR 댓글에 붙이기, 다른 도구로 전달 |

```bash
# 분기 구조가 바뀔 때만 종료 코드 1, 임계값만 바뀌면 통과
cflowchart diff old.c new.c --fail-on flow

# 어떤 차이든 종료 코드 1
cflowchart diff old.c new.c --fail-on change

# git과 함께 사용(이전 버전을 이력에서 가져오기)
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### "텍스트 변경"과 "구조 변경"의 구분

두 단계, 둘 다 CFG에서 수행합니다:

1. **먼저 문장 텍스트로 정렬**(LCS). 줄 번호가 통째로 밀리거나 주석이 붙거나 다른 곳에 몇 줄이 들어가도 대응이 깨지지 않습니다.
2. **다음으로 각 분기점의 나가는 간선 비교**(T / F / case의 향방). 후속이 하나뿐인 문장은 "다음 문장이 무엇인가"를 비교하지 않습니다.
   그건 옆에 줄이 삽입되었다는 뜻일 뿐 제어 흐름이 바뀐 게 아니기 때문입니다 — 이것이 오탐의 주원인이고 가장 어려운 부분입니다.

분류는 네 가지뿐: `+` 추가, `-` 삭제, `~` 텍스트 변경, `~` 분기 대상 변경. 마지막 줄에 결론: `control flow: CHANGED` 또는 `unchanged`.

헷갈리기 쉬운 점: **조건을 다른 조건으로 바꾸는 것**과 **같은 조건의 임계값을 바꾸는 것**은 그림 형태가 똑같고
차이는 조건 텍스트뿐이므로 유사도로 구분합니다:

| 변경 | 유사도 | 판정 |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | 같은 문장의 임계값 변경: 텍스트 변경이며 구조 변경 아님(`--fail-on flow` 통과) |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | 분기 하나 삭제 + 하나 추가: 구조 변경 |

임계값은 0.7. 짧은 조건은 공유 구문(`> `, `.0f`)이 너무 많아 0.5로 하면 "보호 조건을 바꾼 것"을 "숫자만 바꾼 것"으로
오탐합니다. 이 도구가 절대 놓치면 안 되는 변경 종류입니다.

---

## 🚫 기성 도구를 쓰지 않는 이유

| 도구 | 문제 |
|---|---|
| Doxygen + graphviz | 호출 그래프를 내고 함수 내부 순서도는 안 냄 |
| cflow | 텍스트 호출 트리, 그림 없음 |
| 각종 온라인 AI 도구 | 그림 재현 불가, 구조 자주 틀림, 코드 유출 |
| libclang 계열 | 코드가 완전히 컴파일되어야 함; TI C2000 `__interrupt`, `#pragma CODE_SECTION`, Infineon `__attribute__`를 만나면 통째로 실패 |

이 도구는 tree-sitter로 **관용적 구문 분석**을 하며 문장 구조만 취하고 의미 분석은 하지 않습니다:

- 컴파일러 확장이 있는 코드 → 그대로 파싱
- 정의되지 않은 매크로 → 영향 없음
- 구문 오류 → 국부적으로 건너뛰고 나머지 정상 출력

---

## 🌐 지원하는 제어 흐름

| 구조 | 상태 | 비고 |
|---|---|---|
| `if` / `else if` / `else` | ✅ | T/F 분기 레이블 포함 |
| `for` | ✅ | 초기화, 조건, 증감 분리 |
| `while` | ✅ | 되돌아가는 간선 정확 |
| `do-while` | ✅ | 조건이 루프 본문 뒤 |
| `switch` / `case` / `default` | ✅ | **빈 case의 fallthrough 포함** |
| `break` / `continue` | ✅ | 가장 가까운 루프 또는 switch에 정확히 연결 |
| `goto` / 레이블 | ✅ | 전방·후방 점프, 여러 goto 수렴 |
| `return` | ✅ | 여러 return이 하나의 출구 공유 |
| 중첩 조합 | ✅ | switch 안의 break가 바깥 루프에 잘못 연결되지 않음 |
| 주석 | ✅ | 자동 무시, 노드 생성 안 함 |
| 맨몸 문장 블록 | ✅ | 함수 본문만 붙여도 그림 생성 |
| 컴파일러 확장 키워드 | ✅ | 관용적으로 건너뜀 |

---

## 🎛 CLI와 Python API

### 명령줄

```bash
# 파일의 모든 함수 나열
cflowchart motor.c -l

# 기본: DOT를 stdout으로 출력
cflowchart motor.c

# 함수 지정, SVG 출력
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# 상호작용 단일 파일 웹 페이지 (Mermaid는 CDN, 3 KB)
cflowchart motor.c -f isr_adc -F html -o isr.html

# 사내망 / 생산 기기: Mermaid를 HTML에 넣어 오프라인 열람
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# 라이브 에디터 열기
cflowchart serve

# 파일의 모든 함수 일괄 출력
cflowchart motor.c -a -F svg -o out/

# 붙여넣은 코드 조각 직접 분석
cflowchart - -F mermaid < snippet.c

# 구조 자가 점검: 고립 노드, 출구 누락 등
cflowchart motor.c -f ctrl_loop --check --stats

# 설치 후 자가 진단: 리소스, 파서, Graphviz
python -m cflowchart.cli doctor

# 두 버전 비교: 분기 구조가 바뀌었나
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| 옵션 | 설명 |
|---|---|
| `-f, --function` | 대상 함수 이름 |
| `-i, --index` | 인덱스로 함수 선택, 기본 0 |
| `-l, --list` | 모든 함수 정의 나열 |
| `-a, --all` | 모든 함수 일괄 출력 (`-o` 필요) |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | 출력 파일 또는 디렉터리 |
| `--check` | 그림 구조 문제 보고 |
| `--stats` | 노드와 분기 통계 출력 |
| `--wrap` | 레이블 줄바꿈 폭 |
| `--splines` | 간선 경로 방식, 기본 `polyline` |
| `--inline-mermaid` | `-F html` 시 Mermaid를 페이지에 내장(오프라인, 약 3.3 MB) |
| `serve` | 하위 명령: 라이브 에디터 시작(`-p` 포트 / `--host` / `--no-browser`) |
| `diff` | 하위 명령: 두 버전 함수의 제어 흐름 비교(이전 절 참고) |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# 모든 노드가 소스 줄 번호를 가지므로 다시 점프 가능
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 설계 트레이드오프

다음은 의도적인 결정이며 미완성이 아닙니다:

**1. 매크로를 펼치지 않습니다.**
`duty = MAX(a, b);`는 그림에서 "MAX 호출" 처리 상자 하나가 되고 삼항 연산자로 펼쳐지지 않습니다.
이유: 엔지니어가 제어 루프를 리뷰할 때 필요한 입도는 "MAX를 호출했다"이며 펼치면 오히려 읽기 어렵습니다.

**2. 단축 평가를 나누지 않습니다.**
`if (a && b && c)`는 전체 조건을 한 마름모로 그리고 세 개의 중첩 마름모로 하지 않습니다.
엄밀한 CFG는 세 판단 노드로 나누지만 그 그림은 읽을 수 없습니다.

**3. `break` / `continue`에 전용 노드를 두지 않습니다.**
분기 간선에서 합류점으로 직접(점선) 연결해 `break`만 적힌 상자가 늘어나는 것을 피합니다.

**4. `else`가 없는 `if`에는 작은 합류 점이 생깁니다.**
구조적으로 올바르기 위한 필요 조건 — 거짓 분기가 떨어질 곳이 필요합니다. 작게 그려 시각적으로 방해하지 않습니다.

**5. 기본 경로는 `ortho`가 아닌 `polyline`.**
직교 경로가 더 "엔지니어링다워" 보이지만 실측상 레이블이 빈 곳으로 밀리고 선분이 상자를 뚫습니다. `--splines ortho`로 되돌릴 수 있습니다.

---

## 🔧 아키텍처

핵심 자산은 그림이 아니라 중간 계층인 CFG입니다. 새 출력 형식(PlantUML, draw.io, Visio XML)을 추가하려면 renderer 하나만 쓰면 되고 분석 코드는 건드리지 않습니다.
Web UI도 마찬가지로 CFG의 또 다른 소비자일 뿐입니다 — 브라우저에서 C 파싱을 전혀 하지 않으므로 UI가 CLI와 다른 그림을 낼 수 없습니다.

```
C 소스
  │
  ├─ parser.py      tree-sitter 파싱, 함수 정의 위치 찾기
  │                   ↓
  ├─ ir.py          CFG 데이터 모델 (Node / Edge, 모든 노드에 소스 줄 번호)
  │                   ↓
  ├─ cfg.py         AST → CFG 재귀 하강 구축
  │                   · break/continue 지연 해석 (대상 노드 아직 미생성)
  │                   · goto 대상 사전 스캔 (전방 점프 지원)
  │                   ↓
  ├─ interface.py   함수 경계: 어떤 변수가 들어오고 나가는가 (세 규칙 표 + 구문 스캔)
  │                   · CANDIDATE_RULES  인터페이스가 아닌 것
  │                   · WRITE_FORMS      호출자에게 쓰는 대입
  │                   · DIRECTION_RULES  근거 → 방향, 표 기반
  │                   ↓
  ├─ diff.py        두 CFG의 구조 비교 (문장 정렬 + 나가는 간선 비교)
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         로컬 HTTP 서버: POST /api/render → Mermaid + 노드 줄 번호
                    (baseline이 있으면 diff.py로 먼저 비교해 차이를 그림에 함께 그림;
                     overrides가 있으면 방향을 먼저 적용한 뒤 색칠; GET /api/rules가 규칙 표 제공)
                    web_assets/ 프런트엔드(프레임워크·빌드 단계 없음) + 로컬 Mermaid

packaging/          배포 계층, 런타임에 관여하지 않음
  ├─ cflowchart.spec  PyInstaller onefile 설정(아이콘, 버전 정보, 리소스 수집)
  ├─ build.py         한 번에 모든 산출물 빌드 + 아카이브 내용 검증
  ├─ Dockerfile       Web UI 이미지(python:3.12-slim, 비root, 헬스 체크)
  └─ DEPLOY.md        배포 매뉴얼: Docker / systemd / LAN / 보안 경계
```

**정적 분석과 표시를 엄격히 분리**: parser / ir / cfg / interface / diff는 결정론적 정적 분석으로 같은 코드에서 매번 같은 그림이 나옵니다.
renderer와 Web UI는 소비자일 뿐입니다. 브라우저에서 C 파싱을 하지 않으므로 UI가 CLI와 다른 그림을 낼 수 없습니다.

---

## ⚠ 알려진 제한

- **매크로를 펼치지 않으므로** `#define` 안의 제어 흐름은 보이지 않습니다.
- **`goto` 레이블은 같은 함수 안에서만 해석**, 함수를 넘는 것은 C도 허용하지 않습니다.
- **`switch` 안 `if`에 중첩된 `case`**(Duff's device 등)는 일반 처리로 퇴화합니다.
- **함수 포인터 호출, 인라인 어셈블리**는 일반 문장으로 취급합니다.
- **매우 긴 함수**(수백 노드)는 그림이 매우 넓어집니다. 먼저 `--stats`로 규모를 확인하세요.
- 복잡한 그림은 PNG보다 SVG로 내서 뷰어에서 확대하세요.
- **Web UI 패널 너비는 서버에 저장되지 않고** 브라우저 localStorage에만 있습니다; 브라우저를 바꾸면 다시 드래그해야 합니다.
- **Web UI는 한 번에 한 함수만 그림**, 여러 함수는 드롭다운으로 전환하거나 `-a`로 일괄 출력.
- **Web 비교 기준선은 현재 탭에만 존재**: 코드는 localStorage에 저장되지만 기준선은 저장하지 않으며(클 수 있음) 새로고침하면 사라집니다;
  기준선은 함수별로 따라가고 함수를 바꾸면 비워집니다.
- **diff는 문장 텍스트로 정렬**: 전체를 다시 쓰면(다른 구현 방식 등) "한꺼번에 삭제 + 한꺼번에 추가"로 표시되고 줄 단위 변경이 아닙니다 — 이런 경우 텍스트 diff가 적합합니다.
- **diff의 "분기 대상 변경"은 실제 분기점에만 적용**: 어떤 분기에 문장을 하나 추가해도 "문장 하나 추가"이며 "분기 변경"이 아닙니다. 오탐을 억제한 의도적 결과이며 `--fail-on flow`가 그 머지를 막아야 하는지의 기준입니다.

---

## 🤝 개발과 릴리스

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162개 테스트 케이스가 틀리기 쉬운 모든 형태와 개발 중 고친 실제 버그(`goto` 뒤 코드 유실, 주석이 문장으로 취급,
Mermaid 짧은 레이블 이스케이프 누락, 빈 원 노드, case 간선 레이블 중복, 다크 테마에서 글자가 안 읽힘,
보호 조건 교체가 임계값 변경으로 오판, `p = q`가 출력 매개변수로 오판)를 다루어 회귀를 막습니다.

프런트엔드에는 빌드 단계가 없습니다: `web_assets/app.js`나 `app.css`를 고치고 페이지를 새로고침하면 되며 서버는 요청마다 디스크에서 읽습니다.

### 브랜치 모델

네 개 브랜치 계층이 한 방향으로 흐르고 규칙은 세 개:

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──분기──▶  release/*
```

- `feature/*`는 `develop`으로만 병합 가능
- `main`은 `develop`에서만 병합 가능
- `release/*`는 `main`에서만 분기 가능

전체 규칙, 검증 매트릭스, 릴리스 절차, 브랜치 정책 검사를 서버 측 강제 게이트로 바꾸는 방법은
[`docs/branching.md`](../docs/branching.md)를 보세요. 커밋 전 로컬 가드를 켜는 것을 권장:

```bash
git config core.hooksPath .githooks
```

### 패키징과 릴리스

```bash
python packaging/build.py          # 한 번에 전부: exe, wheel, sdist, zip 두 개, SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

`dist/`에 있는 것이 그대로 Releases에 업로드됩니다. 알아둘 두 가지:

- **exe는 PyInstaller onefile**, spec은 `packaging/cflowchart.spec`. 빌드 스크립트가 산출물을 풀어
  `web_assets`(3.3 MB Mermaid 포함)와 두 tree-sitter 확장이 실제로 들어 있는지 확인합니다 —
  하나가 빠져도 빌드는 성공하고 사용자가 클릭하는 순간 터집니다.
- **빌드 기기가 자기가 만든 exe를 실행하지 못할 수 있습니다.** 응용 프로그램 제어 정책이 켜진 기기는
  서명되지 않은 exe를 막으며, 이때 스크립트는 자동으로 모듈 방식의 오프라인 데모를 생성하고 한 줄 설명을 출력하며 빌드를 중단하지 않습니다.
- `doctor` 하위 명령은 "설치 후 실제로 되는가"를 위한 것이며, 실제로 C를 파싱하고 UI 리소스를 읽습니다.
  파일이 있는지만 확인하지 않습니다.

---

## 🗺 로드맵

- [ ] 다중 함수 통합 보기(호출 체인 + 내부 제어 흐름)
- [x] 상호작용 UI: 좌우 연동 편집, 노드 클릭 시 소스 이동(`cflowchart serve`)
- [ ] 경로 강조(입구에서 선택 노드까지 경로 색칠)
- [ ] VS Code 확장: 함수 우클릭으로 바로 그림
- [x] `--diff` 모드: 두 버전 함수의 제어 흐름 차이 비교(코드 리뷰 용도)
- [x] diff를 Web UI에 통합(`-F html` 좌우 병렬; `serve`는 수동 새로고침 후 그림에 차이를 겹침)
- [x] 패키징 배포: Windows 단일 exe, wheel, Docker 배포 패키지, GitHub Release
- [ ] 순환 복잡도 / 중첩 깊이 리포트

---

<p align="center">
  <strong>코드를 보며 제어 흐름을 짐작하지 마세요. 넣으면 그려줍니다.</strong>
</p>

<p align="center">
  <sub><a href="../LICENSE">MIT License</a> · © Hanson</sub>
</p>
