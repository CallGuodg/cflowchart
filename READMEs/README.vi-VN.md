<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>Biến mã nguồn hàm C trực tiếp thành lưu đồ chuẩn ISO 5807.</strong>
  <br />
  <em>Không cần biên dịch được, không cần tệp tiêu đề, không cần định nghĩa macro — thả một tệp <code>.c</code> vào là có sơ đồ.</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-phát-triển-và-phát-hành"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja-JP.md">日本語</a> | <a href="README.ko-KR.md">한국어</a> | <a href="README.es-ES.md">Español</a> | <a href="README.tr-TR.md">Türkçe</a> | <a href="README.ru-RU.md">Русский</a> | <a href="README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="../docs/images/web_ui.png" alt="Trình soạn thảo trực tiếp cflowchart: bên trái mã C, bên phải lưu đồ, bên dưới bảng biến giao diện" width="880" />
</p>

---

**Bạn tiếp nhận một dự án phần mềm sạc 20.000 dòng, logic bảo vệ chôn sâu dưới nhiều lớp `if` và một mớ `goto cleanup` — bắt đầu đọc từ đâu?**

cflowchart được tạo cho phần mềm nhúng như nguồn điện ô tô, bộ sạc, điều khiển động cơ: chủ yếu là C, luồng điều khiển phức tạp, dùng nhiều `goto cleanup` và máy trạng thái `switch`. Công cụ dùng tree-sitter để **phân tích cú pháp chịu lỗi**: chỉ đọc cấu trúc câu lệnh, không phân tích ngữ nghĩa — mã có phần mở rộng trình biên dịch vẫn phân tích được, macro chưa định nghĩa không ảnh hưởng, lỗi cú pháp bị bỏ qua cục bộ còn phần còn lại vẫn vẽ bình thường.

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **Mục tiêu không phải một sơ đồ chỉ trông phức tạp — mà là một sơ đồ thấy ngay nhánh đi thế nào, biến đến từ đâu và chỉnh sửa có làm thay đổi luồng điều khiển hay không.**

<p align="center"><sub>
<a href="#-tính-năng">Tính năng</a> · <a href="#-ví-dụ">Ví dụ</a> · <a href="#-bắt-đầu-nhanh">Bắt đầu nhanh</a> · <a href="#-trình-soạn-thảo-trực-tiếp-mã-và-sơ-đồ-đồng-bộ">Trình soạn thảo trực tiếp</a> · <a href="#-so-sánh-hai-phiên-bản-diff">Diff luồng điều khiển</a> · <a href="#-dòng-lệnh-và-python-api">Dòng lệnh &amp; API Python</a> · <a href="#-kiến-trúc">Kiến trúc</a> · <a href="#-giới-hạn-đã-biết">Giới hạn</a> · <a href="#-lộ-trình">Lộ trình</a>
</sub></p>

---

## ✨ Tính năng

> [!TIP]
> Chỉ muốn xem trông thế nào? Chuyển tới [Ví dụ](#-ví-dụ); muốn dùng ngay? Vào thẳng [Bắt đầu nhanh](#-bắt-đầu-nhanh).

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 Phân tích chịu lỗi, không cần biên dịch</h3>
      <p>tree-sitter chỉ đọc cấu trúc câu lệnh: <code>__interrupt</code>, <code>#pragma CODE_SECTION</code>, <code>__attribute__</code>, macro chưa định nghĩa hay cú pháp viết dở đều vẫn ra sơ đồ, không làm hỏng cả hàm.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 Soạn thảo trực tiếp, mã và sơ đồ đồng bộ</h3>
      <p>Viết mã bên trái, sơ đồ hiện bên phải, tính lại 260 ms sau khi ngừng gõ. Nhấp bất kỳ nút nào để nhảy tới dòng mã. Khi cú pháp chưa hoàn chỉnh vẫn giữ sơ đồ tốt trước đó.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 Bảng biến giao diện</h3>
      <p>Liệt kê tham số, biến mức tệp và giá trị trả về, đánh dấu từng biến là vào / ra / vào-ra; mã và sơ đồ tô màu cùng nhau. Cách phân loại do ba bảng quy tắc điều khiển, kiểu và hướng vẫn sửa tay được.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8: theo dõi một biến</h3>
      <p>Đặt con trỏ lên một biến và nhấn: mọi chỗ xuất hiện cùng tên trong mã có vòng hổ phách, các nút sơ đồ nhắc tới biến giữ màu gốc kèm viền hổ phách, các nút còn lại mờ đi. Esc để thoát.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 Diff luồng điều khiển, không chỉ dòng nào đổi</h3>
      <p>Sau khi căn hàng câu lệnh sẽ so sánh cạnh đi ra ở từng điểm rẽ nhánh, cho biết thay đổi chỉ chỉnh ngưỡng hay đã đổi cấu trúc bảo vệ; <code>--fail-on flow</code> dùng làm cổng PR.</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 Ba hình thức phát hành</h3>
      <p>exe di động kèm trình khởi chạy cho Windows, triển khai Docker / wheel, và HTML một tệp (nhúng Mermaid để xem ngoại tuyến). Hoàn toàn cục bộ — mã không rời khỏi máy.</p>
    </td>
  </tr>
</table>

---

## 🧭 Ví dụ

**Xử lý lỗi thống nhất bằng goto** — mẫu logic bảo vệ phổ biến nhất trong mã nhúng: ba `goto` hội tụ về nhãn `shutdown`:

<details>
<summary>Mở rộng lưu đồ (ảnh dài)</summary>

![goto cleanup](../docs/images/example_goto.png)

</details>

**Máy trạng thái switch** — kể cả fallthrough từ case rỗng:

![switch state machine](../docs/images/example_switch.png)

**Vòng lặp thử lại do-while** — có thoát sớm bằng `break`:

<details>
<summary>Mở rộng lưu đồ (ảnh dài)</summary>

![do-while retry](../docs/images/example_do_while.png)

</details>

**Bộ điều chỉnh PI với if/else-if lồng nhau**:

<details>
<summary>Mở rộng lưu đồ (ảnh dài)</summary>

![PI regulator](../docs/images/example_pi_loop.png)

</details>

---

## 🚀 Bắt đầu nhanh

### 1. Nhận công cụ: ba hình thức

| Bạn muốn làm gì | Dùng cái này | Yêu cầu |
|---|---|---|
| Dùng trên máy mình, nhấp đúp là chạy | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64; exe không cần phụ thuộc, `start-web.bat` cần Python 3.10+ |
| Triển khai máy chủ, chia sẻ qua LAN | `cflowchart-0.7.1-web.zip` | Docker hoặc Python 3.9+ |
| Chỉ gửi một sơ đồ cho người khác xem | HTML một tệp từ `-F html --inline-mermaid` | Chỉ cần trình duyệt |

Tất cả ở trang [Releases](https://github.com/CallGuodg/cflowchart/releases), kèm `SHA256SUMS.txt`:

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Gói Windows (exe + trình khởi chạy)

Giải nén ra một thư mục có hai điểm vào, chọn một:

| Điểm vào | Khởi chạy | Phụ thuộc | Có bị chính sách bảo mật chặn không |
|---|---|---|---|
| `cflowchart.exe` | Máy chủ cục bộ + trình duyệt | Không (đã nhúng Python) | **Có**, xem bên dưới |
| `start-web.bat` | Như trên, cùng tham số và giao diện | Python 3.10+ | Không |

Không biết chọn cái nào thì nhấp đúp `start-web.bat`. Nó lần lượt tìm gói cùng phiên bản đã cài trong Python hiện tại, wheel cùng thư mục, cây mã nguồn bên cạnh, rồi chạy `python -m cflowchart.cli serve`.

exe đi kèm trình thông dịch riêng, tiện cho máy chưa cài Python. Cách dùng dòng lệnh nằm trong cùng thư mục:

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

Lần đầu dùng hãy chạy tự kiểm tra; nó cho biết ba thứ có thể gặp sự cố — tài nguyên giao diện nhúng, bộ phân tích C và Graphviz — có hoạt động không:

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

exe là một tệp đơn, không cài đặt, không ghi registry: xóa tệp là gỡ xong.

> [!WARNING]
> **Nhấp đúp exe báo «Kiểm soát ứng dụng thông minh đã chặn một ứng dụng có thể không an toàn»**
>
> Máy đó đã bật Windows 11 Smart App Control ở chế độ cưỡng chế. Ở tầng nhân nó chỉ cho
> phép tệp thực thi *đã ký* và *có uy tín với Microsoft*; **mọi thứ chưa ký đều bị chặn, kể cả
> thứ vừa biên dịch trên chính máy**. Không có danh sách cho phép hay ngoại lệ. Đổi tên tệp,
> chuyển thư mục, thêm ngoại lệ diệt virus, «Bỏ chặn» trong Thuộc tính hay Chạy với quyền
> quản trị đều vô ích.
>
> Cách xử lý: dùng `start-web.bat`, hoặc `pip install` wheel. Cùng mã, cùng giao diện web, cùng
> tham số — chỉ là nạp qua `python.exe` (đã ký) nên không bị chính sách đó ràng buộc. Tắt
> Smart App Control cũng giải quyết được, nhưng **một khi đã tắt thì chỉ cài lại Windows mới
> bật lại được**, máy công ty thường không cho phép; không đáng động vào vì một công cụ nội bộ.

### 3. Triển khai giao diện web

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

Mở `http://<địa-chỉ-máy-chủ>:8765/`. Gói có kèm một wheel độc lập nền tảng; máy không có Docker thì dùng trực tiếp:

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

Chia sẻ trong LAN, dịch vụ systemd, proxy ngược Nginx và ranh giới bảo mật xem `DEPLOY.md` trong gói.

### 4. Cài bằng pip (mọi nền tảng)

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. Từ mã nguồn

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

Cài xong mà báo không tìm thấy lệnh `cflowchart` là do thư mục `Scripts` của Python không nằm trong PATH:

```bash
# Cách 1: gọi dưới dạng module — luôn dùng được
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# Cách 2: thêm thư mục Scripts vào PATH (trên Windows dạng như)
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. Xuất SVG cần Graphviz

`-F dot`, `-F mermaid`, `-F html` và `serve` không cần nó; chỉ `-F svg` mới dùng để raster hóa DOT:

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

Cài ở vị trí mặc định nhưng quên tích «Thêm vào PATH» vẫn tìm được: chương trình tự kiểm tra `%ProgramFiles%\Graphviz\bin`, `%LOCALAPPDATA%\Programs\Graphviz\bin`, `/opt/homebrew/bin` và `/usr/local/bin`.

> [!NOTE]
> **Phiên bản phụ thuộc đã khóa**: `tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`.
> Wheel từ 0.25 trở lên kèm phần mở rộng gốc chưa ký, trên máy Windows có chính sách toàn vẹn mã
> (WDAC) sẽ báo `DLL load failed ... 应用程序控制策略已阻止该文件` («bị chính sách kiểm soát ứng dụng chặn»).
> Nguyên nhân và các bước kiểm tra xem [docs/limitations.md](../docs/limitations.md).

---

## 🖥 Trình soạn thảo trực tiếp: mã và sơ đồ đồng bộ

```bash
python -m cflowchart.cli serve      # tự mở http://127.0.0.1:8765/
cflowchart serve -p 8800 --no-browser
```

Viết mã bên trái, sơ đồ hiện bên phải, **đổi một ký tự sơ đồ cũng theo** (tính lại 260 ms sau khi ngừng gõ).

- **Dán là dùng**: cả hàm hoặc chỉ thân hàm đều được (tự động bọc một hàm tổng hợp)
- **Chuyển hàm**: hộp thả xuống góc trên phải liệt kê mọi hàm trong tệp
- **Nhấp nút để nhảy tới mã**: nhấp bất kỳ nút nào, trình soạn thảo nhảy tới và chọn các dòng tương ứng (lợi ích trực tiếp của việc lưu số dòng trong IR)
- **Cú pháp viết dở không làm sập**: khi phân tích thất bại vẫn giữ sơ đồ tốt trước đó, thanh trạng thái báo lỗi, tiếp tục gõ sẽ tự phục hồi
- **Dùng ngoại tuyến**: Mermaid do máy chủ cục bộ cung cấp, không kết nối mạng ngoài
- **Hoàn toàn cục bộ**: chỉ nghe `127.0.0.1`; mã không tải lên, không ghi đĩa, sau khi làm mới khôi phục từ localStorage
- **Hai chế độ làm mới**: `Tự động` theo dõi khi gõ; `Thủ công` đợi bạn nhấn làm mới rồi vẽ khác biệt lên sơ đồ (mục sau)
- **Bảng biến giao diện**: dưới hàm liệt kê mọi biến vượt ranh giới hàm — tham số, biến mức tệp / bên ngoài và giá trị trả về — kèm hướng và kiểu, tô màu đồng bộ với mã và sơ đồ (xem dưới)
- **Bảng và sơ đồ đều sửa được**: kiểu và hướng là hộp thả xuống; thay đổi phản ánh ngay vào tô sáng mã và sơ đồ (lưu cục bộ, lần sau vẫn còn)
- **`Shift+F8` theo dõi một biến**: đặt con trỏ lên biến rồi nhấn, mã và sơ đồ đánh dấu nó cùng lúc

### Biến giao diện: cái gì vào, cái gì ra

Bảng dưới hàm trả lời một câu hỏi cụ thể: **hàm này thực sự đã thay đổi những gì phía gọi nhìn thấy**.

Chỉ nhìn tham số là chưa đủ. Trong mã điều khiển, phần lớn giao diện là trạng thái mức tệp (`g_duty`, `g_fault`, bộ đệm CAN); một tác vụ hai mươi dòng không tham số vẫn đọc ba biến toàn cục và ghi hai biến. Vì vậy có hai tiêu chí:

1. **Tên này có được định nghĩa trong hàm không?** Nếu không (tham số cũng tính là «không» nhưng phân loại riêng), nó có thể là giao diện;
2. **Thân hàm đọc hay ghi nó?** Điều này quyết định hướng, không phải nó có phải con trỏ hay không.

| Cách viết trong mã | Phân loại | Lý do |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | ra | Chỉ gán được như vậy qua con trỏ; ghi vào bộ nhớ của phía gọi |
| `*acc += 1` / `(*p)++` | vào-ra | Đọc trước rồi ghi, nên vừa là đầu vào vừa là đầu ra |
| `p = q` / `c.f = x` (tham số) | không chạm phía gọi | Chỉ sửa bản sao cục bộ, ghi rõ ở cột ghi chú |
| `g.f = x` (biến mức tệp) | ra | Trạng thái dùng chung mà hàm khác cũng đọc được |
| Chỉ xuất hiện bên phải hoặc trong điều kiện | vào | |
| Không xuất hiện lần nào | không dùng | Thường là tham số còn sót sau tái cấu trúc |

Cột «Nguồn» phân biệt ba trường hợp: `tham số`, `tệp` (tìm thấy khai báo trong đoạn mã này nên điền luôn kiểu) và `ngoài` (khai báo ở nơi khác, kiểu hiển thị `—`). Giá trị trả về có dòng riêng, cột ghi chú nói rõ nó đến từ dòng nào, biểu thức nào.

Không tính là biến giao diện: tên hàm được gọi, biến cục bộ (kể cả `for (int i = ...)`), tên thành viên cấu trúc, nhãn, hằng số viết hoa toàn bộ và tên `#define` (`OCP_LIMIT` là giới hạn, không phải tín hiệu). Khi địa chỉ con trỏ được truyền cho hàm khác, hướng không đoán mà chỉ ghi chú «địa chỉ truyền cho `Adc_Read()`, có thể bị ghi».

Màu nhất quán ở ba nơi: trong mã nền xanh nhạt = vào, nền xanh lá nhạt = ra, nền xanh kèm gạch chân xanh lá = vào-ra; trong sơ đồ các nút nhắc tới những biến này dùng cùng màu tô và viền; nhãn trong bảng cùng tông màu. Nhấp bất kỳ dòng nào trong bảng, trình soạn thảo nhảy tới dòng xuất hiện biến đó. Nút «Sao chép bảng» bên phải cho văn bản phân tách bằng tab, dán thẳng vào Excel; «MD» cho bảng Markdown để đưa vào tài liệu hoặc PR.

> [!NOTE]
> Đây là phán đoán ở tầng cú pháp, không phải trình kiểm tra kiểu hay đồ thị gọi: khi con trỏ
> được truyền cho **hàm khác** rồi bị ghi ở đó, chỗ này không thấy, nên chỉ chú thích việc truyền
> địa chỉ. Gán vào thành viên của tham số `struct` truyền theo giá trị được tính là sửa cục bộ, vì
> phía gọi không thấy.

#### Phán đoán sai? Sửa một bảng quy tắc

Các quy tắc phân loại không rải rác trong `if` mà là ba bảng ở đầu `src/cflowchart/interface.py`:

| Bảng | Điều khiển |
| --- | --- |
| `CANDIDATE_RULES` | Tên nào không vào bảng: tham số, định nghĩa trong hàm, macro, hằng số viết hoa, hàm được gọi |
| `WRITE_FORMS` / `LOCAL_FORMS` | Đích gán nào ghi vào bộ nhớ phía gọi, cái nào chỉ sửa bản sao cục bộ |
| `DIRECTION_RULES` | Bằng chứng → hướng, xét từ trên xuống lấy dòng khớp đầu tiên; dòng cuối là mặc định «không dùng» |

Thêm quy tắc = thêm một dòng vào bảng. Bộ quét, bảng trên web và bảng «Quy tắc» trong giao diện đọc cùng một tập đối tượng, nên tài liệu và hành vi không thể lệch nhau. Nhấn «Quy tắc» trên giao diện sẽ thấy đúng ba bảng này (kèm thứ tự ưu tiên).

#### Có thể sửa kiểu và hướng

Bảng quy tắc là kinh nghiệm; người đọc mã thường biết rõ hơn. Hai cột `Kiểu` và `Hướng` đều là hộp thả xuống:

- Hướng: vào / ra / vào-ra / không dùng, thêm «↺ Khôi phục suy luận (vào-ra)» để quay về phán đoán của công cụ;
- Kiểu: ba nhóm cách viết thường gặp — kiểu cơ bản, số nguyên cố định độ rộng, con trỏ — thêm «Tùy chỉnh…»;
- Thay đổi lưu theo từng hàm trong localStorage: gõ tiếp hay mở lại trang vẫn còn; ô đã sửa có `●`, cột ghi chú ghi «hướng chỉ định thủ công (suy luận vào-ra)», phán đoán gốc không mất;
- Đổi hướng sẽ gửi lại yêu cầu kèm `overrides` và vẽ lại — tô sáng mã và màu tô sơ đồ đổi cùng nhau, không thể có chuyện bảng ghi «vào» mà sơ đồ vẫn xanh;
- Kiểu chỉ là nhãn để người xem và xuất ra, không tham gia phân tích;
- Dòng `return` không sửa được: hướng do chữ ký hàm quy định là ra.

#### Shift+F8: theo dõi một biến

Đặt con trỏ lên một biến rồi nhấn `Shift+F8` (hoặc nhấn «⌖ Tô sáng» ở góc trên phải vùng mã): mọi chỗ xuất hiện cùng tên trong mã có vòng hổ phách; các nút sơ đồ nhắc tới biến giữ màu gốc kèm viền hổ phách, các nút khác mờ đi; thanh tiêu đề hiện `g_duty · mã 4 · sơ đồ 4 · Esc`. Nhấn lại hoặc `Esc` để tắt. Khớp theo cả từ (`out` không làm sáng `outer`) và chỉ trong hàm hiện tại; nếu vị trí tô sáng ngoài màn hình sẽ tự cuộn tới.

### Sửa xong nhấn Làm mới để xem khác biệt

Cách dùng thực tế hiếm khi là «vừa gõ vừa nhìn sơ đồ», mà là: sửa xong một bản rồi kiểm tra **lần này nhánh có dịch chuyển không**. Vì vậy giao diện có hai chế độ:

| Chế độ | Hành vi |
|---|---|
| Tự động (mặc định) | Tính lại 260 ms sau khi ngừng gõ; sơ đồ luôn là mã hiện tại |
| Thủ công | Không tự tính lại; sau khi sửa nhấn `⟳ Làm mới` (hoặc `Ctrl+Enter`) để vẽ lại và **vẽ khác biệt so với đường cơ sở ngay trên sơ đồ này** |

![web diff](../docs/images/web_diff.png)

- Xanh lá = câu lệnh thêm, hổ phách = văn bản câu lệnh đổi, khung đứt nét đỏ = câu lệnh có trong đường cơ sở nhưng nay đã xóa
  (câu lệnh đã xóa không có chỗ trên sơ đồ mới nên được đặt trong một vùng đứt nét có tiêu đề thay vì biến mất im lặng)
- Thanh dưới cùng cho số đếm và kết luận: «luồng điều khiển đã đổi» / «chỉ văn bản câu lệnh đổi» / «trùng với đường cơ sở»
- Nhấp nhãn số đếm để nhảy tới nút tương ứng (cùng loại từ nhiều chỗ thì nhấp liên tiếp sẽ luân chuyển); nhấp «Chi tiết» để liệt kê từng mục, nhấp dòng để định vị nút và chọn mã nguồn
- «⚑ Đường cơ sở» đặt lại mã hiện tại làm điểm bắt đầu; nếu không, đường cơ sở vẫn là bản lúc vào chế độ thủ công, càng sửa khác biệt càng tích lũy
- Chưa làm mới thì thanh tiêu đề hiện «Chưa làm mới» và cả sơ đồ nhạt đi — thà hiển thị sơ đồ cũ một cách trung thực còn hơn giả vờ nó là mới nhất

Vì sao không đặt hai sơ đồ cạnh nhau cho mắt so: đặt cạnh nhau thấy «chỗ nào khác», nhưng không thấy «nhánh còn ở đó không». Vẽ khác biệt lên cùng một sơ đồ tiết kiệm một lần đối chiếu và có thêm một kết luận phải nói rõ (luồng điều khiển có đổi hay không).

### HTML một tệp cũng chạy ngoại tuyến

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB, Mermaid từ CDN
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB, xem không cần mạng
```

Mặc định dùng CDN để tệp nhỏ; trong mạng nội bộ và máy dây chuyền sản xuất, `--inline-mermaid` nhúng Mermaid vào để nhấp đúp là xem được.

---

## 🔀 So sánh hai phiên bản: diff

Câu hỏi thực sự cần trả lời khi review mã không phải «đổi mấy dòng» mà là **cấu trúc nhánh có đổi không**. Đổi ngưỡng từ 48,0 V thành 46,0 V hay lặng lẽ bỏ một phép kiểm tra bảo vệ trông rất nhỏ trong diff văn bản nhưng hoàn toàn không phải chuyện nhỏ.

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

| Đầu ra | Công dụng |
|---|---|
| `-F text` (mặc định) | Thiết bị cuối và log CI, mỗi thay đổi một dòng kèm số dòng cũ/mới |
| `-F html` | Sơ đồ trước/sau đặt cạnh nhau, nút tô màu added / removed / changed |
| `-F mermaid` `-F dot` `-F svg` `-F json` | Dán vào bình luận PR, đưa cho công cụ khác |

```bash
# Chỉ trả mã 1 khi cấu trúc nhánh đổi; chỉnh ngưỡng thì không chặn
cflowchart diff old.c new.c --fail-on flow

# Trả mã 1 với mọi khác biệt
cflowchart diff old.c new.c --fail-on change

# Phối hợp với git (lấy bản cũ từ lịch sử)
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### Phân biệt "thay đổi văn bản" và "thay đổi cấu trúc"

Hai bước, đều trên CFG:

1. **Trước hết căn hàng theo văn bản câu lệnh** (LCS). Nhờ vậy số dòng dịch chuyển, thêm bớt chú thích hay chèn vài dòng ở nơi khác không làm hỏng tương ứng.
2. **Sau đó so sánh cạnh đi ra ở từng điểm rẽ nhánh** (hướng T / F / case). Với câu lệnh chỉ có một đích tiếp theo thì không so «câu sau là câu nào», vì điều đó chỉ cho biết bên cạnh có chèn dòng, không phải luồng điều khiển đổi — đây là nguồn báo nhầm chính và cũng là chỗ khó nhất.

Chỉ có bốn loại: `+` thêm, `-` xóa, `~` văn bản đổi, `~` đích nhánh đổi. Dòng cuối cho kết luận: `control flow: CHANGED` hay `unchanged`.

Một chỗ dễ nhầm: **thay điều kiện này bằng điều kiện khác** và **đổi ngưỡng trong cùng điều kiện** cho hình dạng đồ thị hoàn toàn giống nhau, chỉ khác văn bản điều kiện, nên được phân tách bằng độ tương đồng:

| Thay đổi | Tương đồng | Phân loại |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | Cùng câu đổi ngưỡng: đổi văn bản, không phải cấu trúc (`--fail-on flow` vẫn qua) |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | Bỏ một nhánh + thêm một nhánh: đổi cấu trúc |

Ngưỡng đặt ở 0.7: điều kiện ngắn chia sẻ quá nhiều cú pháp (`> `, `.0f`); dùng 0.5 sẽ báo nhầm «thay điều kiện bảo vệ» thành «đổi con số» — đúng loại thay đổi mà công cụ này tuyệt đối không được bỏ sót.

---

## 🚫 Vì sao không dùng công cụ có sẵn

| Công cụ | Vấn đề |
|---|---|
| Doxygen + graphviz | Xuất đồ thị gọi, không phải lưu đồ bên trong hàm |
| cflow | Cây gọi dạng văn bản, không có sơ đồ |
| Các công cụ AI trực tuyến | Sơ đồ không tái lập được, cấu trúc hay sai, mã bị gửi ra ngoài |
| Các giải pháp dựa trên libclang | Đòi mã biên dịch hoàn chỉnh; gặp `__interrupt` của TI C2000, `#pragma CODE_SECTION` hay `__attribute__` của Infineon là hỏng cả đoạn |

Công cụ này dùng tree-sitter để **phân tích cú pháp chịu lỗi**, chỉ lấy cấu trúc câu lệnh, không phân tích ngữ nghĩa:

- Mã có phần mở rộng trình biên dịch → vẫn phân tích được
- Có macro chưa định nghĩa → không ảnh hưởng
- Có lỗi cú pháp → bỏ qua cục bộ, phần còn lại vẫn vẽ bình thường

---

## 🌐 Luồng điều khiển được hỗ trợ

| Cấu trúc | Trạng thái | Ghi chú |
|---|---|---|
| `if` / `else if` / `else` | ✅ | Có nhãn nhánh T/F |
| `for` | ✅ | Tách khởi tạo, điều kiện, bước |
| `while` | ✅ | Cạnh quay lại đúng |
| `do-while` | ✅ | Điều kiện sau thân vòng lặp |
| `switch` / `case` / `default` | ✅ | **Kể cả fallthrough từ case rỗng** |
| `break` / `continue` | ✅ | Gắn đúng vòng lặp hoặc switch gần nhất |
| `goto` / nhãn | ✅ | Hỗ trợ nhảy tới và nhảy lui, nhiều goto hội tụ |
| `return` | ✅ | Nhiều return dùng chung một lối ra |
| Kết hợp lồng nhau | ✅ | `break` trong `switch` không gắn nhầm vào vòng lặp ngoài |
| Chú thích | ✅ | Tự động bỏ qua, không tạo nút |
| Khối câu lệnh trần | ✅ | Chỉ dán thân hàm vẫn ra sơ đồ |
| Từ khóa mở rộng trình biên dịch | ✅ | Bỏ qua chịu lỗi |

---

## 🎛 Dòng lệnh và Python API

### Dòng lệnh

```bash
# Liệt kê mọi hàm trong tệp
cflowchart motor.c -l

# Mặc định: xuất DOT ra stdout
cflowchart motor.c

# Chọn hàm, xuất SVG
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# Trang web một tệp tương tác (Mermaid từ CDN, 3 KB)
cflowchart motor.c -f isr_adc -F html -o isr.html

# Mạng nội bộ / máy sản xuất: nhúng Mermaid vào HTML để xem ngoại tuyến
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# Mở trình soạn thảo trực tiếp
cflowchart serve

# Xuất hàng loạt mọi hàm trong tệp
cflowchart motor.c -a -F svg -o out/

# Phân tích trực tiếp đoạn mã dán vào
cflowchart - -F mermaid < snippet.c

# Tự kiểm tra cấu trúc: nút mồ côi, thiếu lối ra, v.v.
cflowchart motor.c -f ctrl_loop --check --stats

# Tự kiểm tra sau khi cài: tài nguyên, bộ phân tích, Graphviz
python -m cflowchart.cli doctor

# So sánh hai phiên bản: cấu trúc nhánh có đổi không
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| Tùy chọn | Ý nghĩa |
|---|---|
| `-f, --function` | Tên hàm đích |
| `-i, --index` | Chọn hàm theo chỉ số, mặc định 0 |
| `-l, --list` | Liệt kê mọi định nghĩa hàm |
| `-a, --all` | Xuất hàng loạt mọi hàm (cần `-o`) |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | Tệp hoặc thư mục đầu ra |
| `--check` | Báo cáo vấn đề cấu trúc sơ đồ |
| `--stats` | In thống kê nút và nhánh |
| `--wrap` | Độ rộng xuống dòng của nhãn |
| `--splines` | Kiểu đi cạnh, mặc định `polyline` |
| `--inline-mermaid` | Với `-F html`, nhúng Mermaid vào trang (ngoại tuyến, khoảng 3.3 MB) |
| `serve` | Lệnh con: khởi động trình soạn thảo trực tiếp (`-p` cổng / `--host` / `--no-browser`) |
| `diff` | Lệnh con: so sánh luồng điều khiển hai phiên bản hàm (xem mục trước) |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# Mỗi nút mang số dòng mã nguồn, có thể nhảy về
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 Đánh đổi thiết kế

Đây là những quyết định có chủ đích, không phải làm dở:

**1. Không mở rộng macro.**
`duty = MAX(a, b);` trên sơ đồ là một khối xử lý «gọi MAX», không mở thành biểu thức ba ngôi.
Lý do: khi kỹ sư review vòng điều khiển, mức chi tiết cần là «đã gọi MAX», mở ra lại khó đọc hơn.

**2. Không tách đánh giá ngắn mạch.**
`if (a && b && c)` vẽ thành một hình thoi hiển thị đầy đủ điều kiện, không phải ba hình thoi lồng nhau.
CFG nghiêm ngặt sẽ tách thành ba nút quyết định, nhưng sơ đồ đó không đọc nổi.

**3. `break` / `continue` không có nút riêng.**
Chúng nối thẳng từ cạnh nhánh tới điểm hội tụ (nét đứt), tránh hàng loạt khung chỉ ghi `break`.

**4. `if` không có `else` có một nút hội tụ nhỏ.**
Đây là điều kiện cần để cấu trúc đúng — nhánh sai cần chỗ rơi xuống. Nó nhỏ và không gây chú ý.

**5. Định tuyến mặc định là `polyline`, không phải `ortho`.**
Định tuyến vuông góc trông «kỹ thuật» hơn nhưng thực tế nhãn bị đẩy ra chỗ trống và đoạn thẳng xuyên qua khung. Có thể chuyển lại bằng `--splines ortho`.

---

## 🔧 Kiến trúc

Tài sản cốt lõi là lớp CFG ở giữa, không phải phần vẽ. Thêm định dạng đầu ra mới (PlantUML, draw.io, Visio XML) chỉ cần viết một renderer, không động vào mã phân tích; giao diện web cũng vậy — chỉ là một bên tiêu thụ CFG khác. Trình duyệt không phân tích C nào cả, nên giao diện không bao giờ có thể ra sơ đồ khác dòng lệnh.

```
Mã C
  │
  ├─ parser.py      phân tích tree-sitter, định vị định nghĩa hàm
  │                   ↓
  ├─ ir.py          mô hình dữ liệu CFG (Node / Edge, mỗi nút mang số dòng mã nguồn)
  │                   ↓
  ├─ cfg.py         dựng AST → CFG bằng đệ quy xuống
  │                   · hoãn phân giải break/continue (nút đích chưa tạo)
  │                   · quét trước đích goto (hỗ trợ nhảy tới)
  │                   ↓
  ├─ interface.py   Ranh giới hàm: biến nào vào, biến nào ra (ba bảng quy tắc + quét cú pháp)
  │                   · CANDIDATE_RULES  ai không tính là giao diện
  │                   · WRITE_FORMS      phép gán nào ghi cho phía gọi
  │                   · DIRECTION_RULES  bằng chứng → hướng, điều khiển bằng bảng
  │                   ↓
  ├─ diff.py        So sánh cấu trúc hai CFG (căn hàng câu lệnh + so sánh cạnh ra)
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         Máy chủ HTTP cục bộ: POST /api/render → Mermaid + số dòng nút
                    (có baseline thì diff.py so sánh trước rồi vẽ khác biệt vào sơ đồ;
                     có overrides thì đổi hướng trước khi tô màu; GET /api/rules trả về bảng quy tắc)
                    web_assets/ giao diện (không framework, không bước build) + gói Mermaid cục bộ

packaging/          Lớp phân phối, không tham gia lúc chạy
  ├─ cflowchart.spec  cấu hình PyInstaller onefile (biểu tượng, thông tin phiên bản, thu thập tài nguyên)
  ├─ build.py         build toàn bộ sản phẩm một lần + kiểm tra nội dung lưu trữ
  ├─ Dockerfile       image giao diện web (python:3.12-slim, không root, kiểm tra sức khỏe)
  └─ DEPLOY.md        sổ tay triển khai: Docker / systemd / LAN / ranh giới bảo mật
```

**Phân tích tĩnh và hiển thị được tách lớp nghiêm ngặt**: parser / ir / cfg / interface / diff là phân tích tĩnh tất định, cùng một đoạn mã luôn cho cùng một sơ đồ; renderer và giao diện web chỉ là bên tiêu thụ. Trình duyệt không phân tích C nào cả, nên giao diện không bao giờ có thể ra sơ đồ khác dòng lệnh.

---

## ⚠ Giới hạn đã biết

- **Không mở rộng macro**, nên luồng điều khiển trong `#define` không thấy được.
- **Nhãn `goto` chỉ phân giải trong cùng hàm**; khác hàm tự nhiên không hỗ trợ (C cũng không cho phép).
- **`case` lồng trong `if` bên trong `switch`** (Duff's device và tương tự) bị xử lý đơn giản hóa.
- **Gọi qua con trỏ hàm, hợp ngữ nội tuyến** được coi là câu lệnh thường.
- **Hàm rất dài** (hàng trăm nút) cho sơ đồ rất rộng; dùng `--stats` xem quy mô trước.
- Với sơ đồ phức tạp nên xuất SVG rồi phóng to trong trình xem, không nên dùng PNG.
- **Độ rộng bảng điều khiển của giao diện web không lưu phía máy chủ**, chỉ trong localStorage của trình duyệt; đổi trình duyệt phải kéo lại.
- **Giao diện web mỗi lần chỉ vẽ một hàm**, nhiều hàm thì dùng hộp thả xuống hoặc `-a` để xuất hàng loạt.
- **Đường cơ sở diff của web chỉ sống trong tab hiện tại**: mã lưu localStorage nhưng đường cơ sở không lưu (có thể lớn) và mất khi làm mới trang; đường cơ sở cũng đi theo hàm, đổi hàm là xóa trắng.
- **diff căn hàng theo văn bản câu lệnh**: viết lại toàn bộ (ví dụ đổi cách triển khai) sẽ hiện thành «một khối xóa + một khối thêm» thay vì thay đổi từng dòng — trường hợp đó diff văn bản phù hợp hơn.
- **«Đích nhánh đổi» trong diff chỉ xét các điểm rẽ nhánh thực**: thêm một câu vào nhánh được tính là «thêm một câu», không phải «nhánh đổi». Đây là chủ ý kìm báo nhầm, dựa trên việc `--fail-on flow` có nên chặn lần gộp đó hay không.

---

## 🤝 Phát triển và phát hành

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162 ca kiểm thử bao phủ mọi hình dạng dễ sai và các lỗi thật đã sửa trong quá trình phát triển (mất mã sau `goto`, chú thích bị coi là câu lệnh, nhãn ngắn Mermaid không thoát, nút tròn rỗng, nhãn cạnh case trùng lặp, chữ khó đọc trong chủ đề tối, điều kiện bảo vệ thay mới bị coi là đổi ngưỡng, `p = q` bị phán đoán nhầm là tham số ra), để chống hồi quy.

Giao diện không có bước build: sửa `web_assets/app.js` hoặc `app.css` rồi làm mới trang; máy chủ đọc từ đĩa ở mỗi yêu cầu.

### Mô hình nhánh

Bốn tầng nhánh chảy một chiều, ba quy tắc:

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──nhánh──▶  release/*
```

- `feature/*` chỉ được gộp vào `develop`
- `main` chỉ được gộp từ `develop`
- `release/*` chỉ được tách từ `main`

Quy tắc đầy đủ, ma trận kiểm tra, các bước phát hành và cách biến kiểm tra chính sách nhánh thành cổng bắt buộc phía máy chủ xem [`docs/branching.md`](../docs/branching.md). Trước khi commit nên bật vệ binh cục bộ:

```bash
git config core.hooksPath .githooks
```

### Đóng gói và phát hành

```bash
python packaging/build.py          # tất cả một lần: exe, wheel, sdist, hai zip, SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

Những gì trong `dist/` chính là nội dung tải lên trang Releases. Hai điều nên biết:

- **exe là PyInstaller onefile**, spec ở `packaging/cflowchart.spec`. Script build giải nén sản phẩm để xác nhận
  `web_assets` (gồm Mermaid 3.3 MB) và hai phần mở rộng tree-sitter thực sự nằm bên trong —
  thiếu một thứ vẫn build thành công, chỉ nổ khi người dùng nhấp.
- **Máy build không nhất thiết chạy được exe mình vừa tạo.** Máy bật chính sách kiểm soát ứng dụng chặn mọi
  exe chưa ký; khi đó script tự động tạo bản demo ngoại tuyến bằng cách gọi module, in một dòng giải thích và không dừng build.
- Lệnh con `doctor` dành cho câu hỏi «cài xong thực sự chạy được không»: nó thực sự phân tích một đoạn C và
  thực sự đọc tài nguyên giao diện, không chỉ kiểm tra tệp có tồn tại hay không.

---

## 🗺 Lộ trình

- [ ] Góc nhìn kết hợp nhiều hàm (chuỗi gọi + luồng điều khiển bên trong)
- [x] Giao diện tương tác: sửa liên kết, nhấp nút nhảy tới mã (`cflowchart serve`)
- [ ] Tô sáng theo đường đi (tô màu đường từ lối vào tới nút được chọn)
- [ ] Tiện ích VS Code: chuột phải vào hàm để xuất sơ đồ trực tiếp
- [x] Chế độ `--diff`: so sánh luồng điều khiển hai phiên bản hàm (tình huống review mã)
- [x] Đưa diff vào giao diện web (`-F html` đặt cạnh nhau; `serve` chồng khác biệt lên sơ đồ sau khi làm mới thủ công)
- [x] Đóng gói và phân phối: exe một tệp Windows, wheel, gói Docker, GitHub Release
- [ ] Báo cáo độ phức tạp vòng / độ sâu lồng

---

<p align="center">
  <strong>Đừng nhìn mã mà đoán luồng điều khiển. Thả vào, để nó vẽ ra.</strong>
</p>

<p align="center">
  <sub><a href="../LICENSE">MIT License</a> · © Hanson</sub>
</p>
