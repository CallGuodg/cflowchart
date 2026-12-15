<h1 align="center">cflowchart</h1>

<p align="center">
  <strong>C fonksiyon kaynak kodunu doğrudan standart ISO 5807 akış diyagramına dönüştürür.</strong>
  <br />
  <em>Derlemenin geçmesi gerekmez, başlık dosyası gerekmez, makro tanımı gerekmez — bir <code>.c</code> dosyası bırakın, diyagram hazır olsun.</em>
</p>

<p align="center">
  <a href="https://github.com/CallGuodg/cflowchart/releases"><img src="https://img.shields.io/badge/release-v0.7.1-2ea44f" alt="release v0.7.1" /></a>
  <a href="#-geliştirme-ve-sürümler"><img src="https://img.shields.io/badge/tests-162%20passing-brightgreen" alt="162 tests passing" /></a>
  <img src="https://img.shields.io/badge/python-3.9+-3776ab" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/C-tree--sitter-orange" alt="C / tree-sitter" />
</p>

<p align="center">
  <a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-TW.md">繁體中文</a> | <a href="README.ja-JP.md">日本語</a> | <a href="README.ko-KR.md">한국어</a> | <a href="README.es-ES.md">Español</a> | <a href="README.tr-TR.md">Türkçe</a> | <a href="README.ru-RU.md">Русский</a> | <a href="README.vi-VN.md">Tiếng Việt</a>
</p>

<p align="center">
  <img src="../docs/images/web_ui.png" alt="cflowchart canlı düzenleyici: solda C kodu, sağda akış diyagramı, altta arayüz değişkenleri tablosu" width="880" />
</p>

---

**20.000 satırlık bir şarj cihazı yazılımını devraldınız; koruma mantığı katman katman `if` ve bir sürü `goto cleanup` içinde gömülü — okumaya nereden başlarsınız?**

cflowchart; otomotiv güç kaynakları, şarj cihazları ve motor kontrolü gibi C ağırlıklı, kontrol akışı karmaşık, yoğun `goto cleanup` ve durum makinesi `switch` kullanan gömülü yazılımlar için yapıldı. tree-sitter ile **hataya dayanıklı sözdizimi ayrıştırması** yapar; yalnızca ifade yapısını okur, anlamsal analiz yapmaz. Derleyici eklentileri içeren kod yine ayrıştırılır, tanımsız makrolar etkilemez, sözdizimi hataları yerel olarak atlanır ve geri kalanı normal şekilde çizilir.

```bash
cflowchart obc_control.c -f run_protection_check -F svg -o out/protection.svg
```

> **Amaç, sadece karmaşık görünen bir diyagram değil — dalların nasıl aktığını, değişkenlerin nereden geldiğini ve bir düzenlemenin kontrol akışını değiştirip değiştirmediğini bir bakışta gösteren bir diyagramdır.**

<p align="center"><sub>
<a href="#-özellikler">Özellikler</a> · <a href="#-örnek-çıktı">Örnek çıktı</a> · <a href="#-hızlı-başlangıç">Hızlı başlangıç</a> · <a href="#-canlı-düzenleyici-kod-ve-akış-diyagramı-senkron">Canlı düzenleyici</a> · <a href="#-karşılaştırma-iki-sürüm-diff">Kontrol akışı diff</a> · <a href="#-komut-satırı-ve-python-api">Komut satırı ve API</a> · <a href="#-mimari">Mimari</a> · <a href="#-bilinen-sınırlamalar">Sınırlamalar</a> · <a href="#-yol-haritası">Yol haritası</a>
</sub></p>

---

## ✨ Özellikler

> [!TIP]
> Sadece nasıl göründüğüne bakmak istiyorsanız [Örnek çıktı](#-örnek-çıktı) bölümüne, hemen denemek istiyorsanız [Hızlı başlangıç](#-hızlı-başlangıç) bölümüne gidin.

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🧭 Derleme gerektirmeyen, hataya dayanıklı ayrıştırma</h3>
      <p>tree-sitter yalnızca ifade yapısını okur: <code>__interrupt</code>, <code>#pragma CODE_SECTION</code>, <code>__attribute__</code>, tanımsız makrolar ve yarım yazılmış sözdizimi bile diyagram üretir, fonksiyonun tamamı başarısız olmaz.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🖥 Canlı düzenleme, kod ve diyagram birlikte</h3>
      <p>Sola kod yazın, sağda anında diyagram çıksın; yazmayı bıraktıktan 260 ms sonra yeniden hesaplanır. Herhangi bir düğüme tıklayınca kaynak satırına gider. Sözdizimi tamamlanmamışken son geçerli diyagram korunur.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🧮 Arayüz değişkenleri tablosu</h3>
      <p>Parametreleri, dosya kapsamındaki değişkenleri ve dönüş değerini listeler; her birini giriş / çıkış / giriş-çıkış olarak işaretler; kod ve diyagram birlikte renklenir. Sınıflandırma üç kural tablosuyla yürür, tür ve yön elle düzenlenebilir.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🎯 Shift+F8: bir değişkeni takip et</h3>
      <p>İmleci bir değişkenin üzerine koyup basın: koddaki tüm aynı adlı tanımlayıcılara kehribar halka eklenir, diyagramda bu değişkenden söz eden düğümler özgün rengini ve kehribar kenarlığı korur, diğerleri soluklaşır. Esc çıkar.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔀 Kontrol akışı diff, sadece hangi satırın değiştiği değil</h3>
      <p>İfadeleri hizaladıktan sonra her karar noktasındaki çıkan kenarları karşılaştırır; düzenlemenin yalnızca bir eşiği mi değiştirdiğini yoksa koruma yapısını mı değiştirdiğini söyler; <code>--fail-on flow</code> PR kapısı olarak kullanılabilir.</p>
    </td>
    <td width="50%" valign="top">
      <h3>📦 Üç teslim biçimi</h3>
      <p>Windows için taşınabilir exe + başlatıcı, Docker / wheel dağıtımı ve tek dosyalık HTML (Mermaid gömülü, çevrimdışı görüntüleme). Tamamen yerel — kod makineden çıkmaz.</p>
    </td>
  </tr>
</table>

---

## 🧭 Örnek çıktı

**goto tabanlı birleşik hata işleme** — gömülü kodda en yaygın koruma mantığı kalıbı; üç `goto` `shutdown` etiketinde birleşir:

<details>
<summary>Akış diyagramını genişlet (uzun görsel)</summary>

![goto cleanup](../docs/images/example_goto.png)

</details>

**switch durum makinesi** — boş case'ten fallthrough dahil:

![switch state machine](../docs/images/example_switch.png)

**do-while yeniden deneme döngüsü** — erken `break` çıkışıyla:

<details>
<summary>Akış diyagramını genişlet (uzun görsel)</summary>

![do-while retry](../docs/images/example_do_while.png)

</details>

**İç içe if/else-if PI regülatörü**:

<details>
<summary>Akış diyagramını genişlet (uzun görsel)</summary>

![PI regulator](../docs/images/example_pi_loop.png)

</details>

---

## 🚀 Hızlı başlangıç

### 1. Edinme: üç biçim

| Ne yapmak istiyorsunuz | Bunu alın | Gerekenler |
|---|---|---|
| Kendi bilgisayarınızda çift tıklayarak açmak | `cflowchart-0.7.1-win64.zip` | Windows 10/11 x64; exe bağımlılık gerektirmez, `start-web.bat` için Python 3.10+ |
| Sunucuya dağıtmak, LAN'da paylaşmak | `cflowchart-0.7.1-web.zip` | Docker veya Python 3.9+ |
| Sadece bir diyagramı birine göndermek | `-F html --inline-mermaid` ile üretilen tek dosyalık HTML | Yalnızca tarayıcı |

Hepsi [Releases](https://github.com/CallGuodg/cflowchart/releases) sayfasında, `SHA256SUMS.txt` ile birlikte:

```bash
sha256sum -c SHA256SUMS.txt
```

### 2. Windows paketi (exe + başlatıcı)

Arşivi açınca iki giriş noktası olan bir klasör çıkar; birini seçin:

| Giriş noktası | Ne başlatır | Bağımlılık | Güvenlik ilkesi engeller mi |
|---|---|---|---|
| `cflowchart.exe` | Yerel sunucu + tarayıcı | Yok (Python gömülü) | **Evet**, aşağıya bakın |
| `start-web.bat` | Aynısı, aynı argümanlar ve arayüz | Python 3.10+ | Hayır |

Hangisini seçeceğinizi bilmiyorsanız `start-web.bat` dosyasına çift tıklayın. Sırayla mevcut Python'da kurulu aynı sürüm paketi, aynı klasördeki wheel'i ve yandaki kaynak ağacını arar, ardından `python -m cflowchart.cli serve` ile sunucuyu başlatır.

exe kendi yorumlayıcısını içerir; Python kurulu olmayan makinelerde işe yarar. Komut satırı kullanımı aynı klasördedir:

```bat
cflowchart.exe motor.c -f ctrl_loop -F mermaid
cflowchart.exe motor.c -f isr -F html --inline-mermaid -o isr.html
cflowchart.exe diff old.c new.c
```

İlk kullanımda öz denetimi çalıştırın; sorun çıkarabilecek üç şeyin (gömülü arayüz kaynakları, C ayrıştırıcı, Graphviz) çalışıp çalışmadığını söyler:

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

exe tek dosyadır, kurulum yapmaz, kayıt defterine yazmaz — dosyayı silmek kaldırma işlemidir.

> [!WARNING]
> **exe'ye çift tıklayınca "Akıllı uygulama denetimi güvenli olmayan bir uygulamayı engelledi" gelirse**
>
> O makinede Windows 11 Smart App Control zorunlu modda açıktır. Çekirdek düzeyinde
> yalnızca "imzalı + Microsoft itibarı olan" çalıştırılabilirlere izin verir; **imzasız olan
> her şey, az önce yerelde derlenmiş olsa bile engellenir**. İzin listesi veya istisna yoktur.
> Dosya adını değiştirmek, klasör taşımak, antivirüs istisnası eklemek, Özellikler'de
> "Engellemeyi kaldır" ve Yönetici olarak çalıştırmak hiçbiri işe yaramaz.
>
> Çözüm: `start-web.bat` kullanın veya wheel'i `pip install` ile kurun. Aynı kod, aynı Web
> arayüzü, aynı argümanlar; yalnızca `python.exe` (imzalı) üzerinden yüklenir ve bu ilkeye tabi
> değildir. Smart App Control'ü kapatmak da çözer ama **bir kez kapatıldığında ancak Windows
> yeniden kurularak tekrar açılabilir**, şirket bilgisayarlarında buna genelde izin verilmez;
> şirket içi bir araç için buna dokunmaya değmez.

### 3. Web arayüzünü dağıtma

```bash
unzip cflowchart-0.7.1-web.zip && cd cflowchart-0.7.1-web
docker compose up -d --build
```

`http://<sunucu-adresi>:8765/` adresini açın. Pakette platformdan bağımsız bir wheel de vardır; Docker olmayan makinelerde doğrudan:

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

LAN paylaşımı, systemd servisi, Nginx ters vekil ve güvenlik sınırları için paketteki `DEPLOY.md` dosyasına bakın.

### 4. pip ile kurulum (her platform)

```bash
pip install cflowchart-0.7.1-py3-none-any.whl
python -m cflowchart.cli doctor
```

### 5. Kaynak kodundan

```bash
git clone https://github.com/CallGuodg/cflowchart
cd cflowchart
pip install -e .
```

Kurulumdan sonra `cflowchart` komutu bulunamıyorsa Python'un `Scripts` dizini PATH'te değildir:

```bash
# Yol 1: modül olarak çağırın — her zaman çalışır
python -m cflowchart.cli motor.c -f ctrl_loop -F svg

# Yol 2: Scripts dizinini PATH'e ekleyin (Windows'ta şöyle bir şey)
# %LOCALAPPDATA%\Programs\Python\Python313\Scripts
```

### 6. SVG çıktısı için Graphviz gerekir

`-F dot`, `-F mermaid`, `-F html` ve `serve` bunu gerektirmez; yalnızca `-F svg` DOT'u rasterleştirmek için kullanır:

```bash
winget install --id Graphviz.Graphviz -e     # Windows
brew install graphviz                        # macOS
sudo apt install graphviz                    # Debian/Ubuntu
```

Varsayılan konuma kurulu olup "PATH'e ekle" işaretlenmemiş olsa bile bulunur: `%ProgramFiles%\Graphviz\bin`, `%LOCALAPPDATA%\Programs\Graphviz\bin`, `/opt/homebrew/bin` ve `/usr/local/bin` konumlarına kendisi bakar.

> [!NOTE]
> **Bağımlılık sürümleri sabitlendi**: `tree-sitter==0.23.2` + `tree-sitter-c==0.23.4`.
> 0.25 üzeri wheel'ler imzasız bir yerel uzantı taşır; kod bütünlüğü ilkesi (WDAC) etkin Windows
> makinelerinde `DLL load failed ... 应用程序控制策略已阻止该文件` ("uygulama denetim ilkesi bu dosyayı engelledi")
> hatası verir. Nedeni ve inceleme adımları [docs/limitations.md](../docs/limitations.md) dosyasında.

---

## 🖥 Canlı düzenleyici: kod ve akış diyagramı senkron

```bash
python -m cflowchart.cli serve      # http://127.0.0.1:8765/ otomatik açılır
cflowchart serve -p 8800 --no-browser
```

Sola kod yazın, sağda anında diyagram çıksın — **bir karakteri değiştirin, diyagram da peşinden gelsin** (yazma durduktan 260 ms sonra yeniden hesaplanır).

- **Yapıştır ve kullan**: fonksiyonun tamamı olabilir, yalnızca gövdesi de olur (otomatik olarak sentetik bir fonksiyona sarılır)
- **Fonksiyon değiştirme**: sağ üstteki açılır liste dosyadaki tüm fonksiyonları gösterir
- **Düğüme tıklayıp kaynağa git**: herhangi bir düğüme tıklayınca düzenleyici ilgili satırlara gider ve seçer (IR'de kaynak satır numarası tutmanın doğrudan kazancı)
- **Sözdizimi yarım kalsa da çökmez**: ayrıştırma başarısız olursa son geçerli diyagram korunur, durum çubuğu hatayı gösterir, yazmaya devam edince otomatik toparlanır
- **Çevrimdışı çalışır**: Mermaid yerel sunucudan gelir, dış ağa bağlanmaz
- **Tamamen yerel**: yalnızca `127.0.0.1` dinler; kod yüklenmez, diske yazılmaz, yenilemeden sonra localStorage'dan geri gelir
- **İki yenileme modu**: `Otomatik` yazmayı izler; `Manuel` düzenledikten sonra yenilemenizi bekler ve farkı diyagramın üzerine çizer (sonraki bölüm)
- **Arayüz değişkenleri tablosu**: fonksiyonun altında fonksiyon sınırını aşan tüm değişkenler — parametreler, dosya kapsamı / dış değişkenler, dönüş değeri — yön ve türle birlikte listelenir, kod ve diyagramla birlikte renklenir (aşağıya bakın)
- **Tablo ve diyagram düzenlenebilir**: tür ve yön açılır listelerdir; değişiklik anında kod vurgusuna ve diyagrama yansır (yerelde saklanır, bir sonraki açılışta da kalır)
- **`Shift+F8` bir değişkeni takip eder**: imleci bir değişkenin üzerine koyup basın; kod ve diyagram onu birlikte işaretler

### Arayüz değişkenleri: ne girer, ne çıkar

Fonksiyonun altındaki tablo somut bir soruyu yanıtlar: **bu fonksiyon çağıranın görebileceği neyi değiştirdi**.

Yalnızca parametrelere bakmak yetmez. Kontrol kodunda arayüzlerin çoğu dosya kapsamındaki durumdur (`g_duty`, `g_fault`, CAN tamponları); parametresiz yirmi satırlık bir görev bile üç global okur, iki tane yazar. Bu yüzden iki ölçüt vardır:

1. **Bu ad bu fonksiyonun içinde mi tanımlı?** Değilse (parametreler de "değil" sayılır ama ayrı sınıflandırılır), arayüz olabilir;
2. **Gövde onu okuyor mu, yazıyor mu?** Yönü bu belirler, gösterici olup olmaması değil.

| Kodda yazılışı | Sınıflandırma | Gerekçe |
| --- | --- | --- |
| `*out = x` / `p->f = x` / `buf[i] = x` | çıkış | Bu şekilde yalnızca göstericiyle atanabilir; çağıranın belleğini yazar |
| `*acc += 1` / `(*p)++` | giriş-çıkış | Önce okur sonra yazar; hem giriş hem çıkıştır |
| `p = q` / `c.f = x` (parametre) | çağıranı etkilemez | Yerel kopyayı değiştirir, not sütununda belirtilir |
| `g.f = x` (dosya kapsamı değişkeni) | çıkış | Başka fonksiyonların da okuyabildiği paylaşılan durum |
| Yalnızca sağ tarafta veya koşullarda görünür | giriş | |
| Hiç görünmez | kullanılmıyor | Genellikle yeniden düzenlemeden kalan parametre |

"Kaynak" sütunu üç durumu ayırır: `parametre`, `dosya` (tanımı bu kodda bulunur, türü de doldurulur) ve `harici` (tanım başka yerde, tür `—` görünür). Dönüş değeri kendi satırındadır; hangi satırlardan ve hangi ifadeden geldiği not sütununda yazılır.

Şunlar arayüz değişkeni sayılmaz: fonksiyon çağrı adları, yerel değişkenler (`for (int i = ...)` dahil), yapı üye adları, etiketler, tamamı büyük harf sabitler ve `#define` adları (`OCP_LIMIT` bir sınırdır, sinyal değildir). Bir göstericinin adresi başka bir fonksiyona verildiğinde yön tahmin edilmez; yalnızca "adres `Adc_Read()` fonksiyonuna verildi, yazılabilir" diye not düşülür.

Renkler üç yerde tutarlıdır: kodda açık mavi zemin = giriş, açık yeşil zemin = çıkış, mavi zemin + yeşil alt çizgi = giriş-çıkış; diyagramda bu değişkenlere atıf yapan düğümler aynı dolgu ve kenarlığı kullanır; tablodaki etiketler aynı renk ailesindendir. Tabloda herhangi bir satıra tıklayın, düzenleyici değişkenin göründüğü satıra gider. Sağdaki "Tabloyu kopyala" sekme ayraçlı metin verir, doğrudan Excel'e yapıştırılır; "MD" belge veya PR için Markdown tablosu verir.

> [!NOTE]
> Bu sözdizimi düzeyinde bir yargıdır; tür denetleyicisi veya çağrı grafiği değildir: bir gösterici
> **başka bir fonksiyona** verilip orada yazılırsa burada görünmez, yalnızca adresin dışa çıktığı
> not edilir. `struct` parametresinin değerle geçirilip üyesine atama yapılması yerel değişiklik
> sayılır, çünkü çağıran bunu görmez.

#### Yanlış karar mı? Bir kural tablosunu değiştir

Sınıflandırma kuralları `if` bloklarına dağılmamıştır — `src/cflowchart/interface.py` dosyasının başındaki üç tablodur:

| Tablo | Yönettiği |
| --- | --- |
| `CANDIDATE_RULES` | Tabloya hiç girmeyen adlar: parametreler, fonksiyon içi tanımlar, makrolar, tamamı büyük harf sabitler, çağrılan fonksiyonlar |
| `WRITE_FORMS` / `LOCAL_FORMS` | Hangi atama hedefinin çağıranın belleğine yazdığı, hangisinin yalnızca yerel kopyayı değiştirdiği |
| `DIRECTION_RULES` | Kanıt → yön; yukarıdan aşağı ilk eşleşen satır geçerli, son satır "kullanılmıyor" varsayılanıdır |

Kural eklemek = tabloya bir satır eklemek. Tarayıcı, web tablosu ve arayüzdeki "Kurallar" paneli aynı nesneleri okur; bu yüzden belge ile davranış çelişemez. Arayüzde "Kurallar"a tıklayınca tam olarak bu üç tabloyu (öncelik sırasıyla) görürsünüz.

#### Türü ve yönü düzenle

Kural tabloları sezgisel yöntemlerdir; kodu okuyan kişi çoğu zaman daha iyi bilir. Tablodaki `Tür` ve `Yön` sütunları açılır listelerdir:

- Yön: giriş / çıkış / giriş-çıkış / kullanılmıyor, ayrıca aracın kararına dönmek için "↺ Çıkarımı geri yükle (giriş-çıkış)";
- Tür: temel türler, sabit genişlikli tamsayılar, göstericiler olmak üzere üç yaygın yazım grubu, ayrıca "Özel…";
- Değişiklikler fonksiyon başına localStorage'da saklanır: daha fazla yazınca veya sayfayı yenileyince kalır; düzenlenmiş hücrelerde `●` olur ve not sütununda "yön elle ayarlandı (çıkarım giriş-çıkış)" yazar, özgün karar kaybolmaz;
- Yön değişince istek `overrides` ile yeniden çizilir — kod vurgusu ve diyagram dolgusu birlikte değişir, tablo "giriş" derken diyagramın yeşil kalması mümkün değildir;
- Tür yalnızca insanlar ve dışa aktarımlar için bir etikettir, analize katılmaz;
- `return` satırı düzenlenemez: yönü fonksiyon imzasının belirlediği çıkıştır.

#### Shift+F8: bir değişkeni takip et

İmleci bir değişkenin üzerine koyup `Shift+F8` tuşuna basın (veya kod alanının sağ üstündeki "⌖ Vurgula"ya tıklayın): koddaki tüm aynı adlı tanımlayıcılara kehribar halka eklenir; diyagramda bu değişkenden söz eden düğümler özgün rengini korur ve kehribar kenarlık alır, diğer düğümler soluklaşır; başlıkta `g_duty · kod 4 · diyagram 4 · Esc` görünür. Tekrar basın veya `Esc` ile kaldırın. Eşleşme tam kelime iledir (`out`, `outer`ı yakmaz) ve yalnızca geçerli fonksiyon içinde geçerlidir; vurgulanan konum ekran dışındaysa otomatik kaydırılır.

### Düzenledikten sonra Yenile ile farkı gör

Gerçek kullanım nadiren "yazarken diyagrama bakmak"tır; daha çok bir sürümü düzenler, sonra **bu sefer dalların kıpırdadı mı** diye bakarsınız. Bu yüzden arayüzde iki mod vardır:

| Mod | Davranış |
|---|---|
| Otomatik (varsayılan) | Yazma durduktan 260 ms sonra yeniden hesaplar; diyagram her zaman güncel koddur |
| Manuel | Otomatik hesaplamaz; düzenledikten sonra `⟳ Yenile` (veya `Ctrl+Enter`) ile yeniden çizer ve referans çizgiye göre farkı **bu diyagramın üzerine çizer** |

![web diff](../docs/images/web_diff.png)

- Yeşil = eklenen ifade, kehribar = ifade metni değişti, kırmızı kesik çerçeve = referans çizgide olup şimdi silinen ifade
  (silinen ifadelerin yeni diyagramda yeri yoktur, bu yüzden başlıklı kesik bir bölgede dururlar; sessizce kaybolmazlar)
- Alt çubuk sayıları ve kararı verir: "kontrol akışı değişti" / "yalnızca ifade metni değişti" / "referans çizgiyle aynı"
- Sayı etiketine tıklayınca ilgili düğüme gider (aynı türden birden fazla varsa ardışık tıklamalar sırayla gezer); "Ayrıntılar"a tıklayınca madde madde liste çıkar, satıra tıklayınca düğümü bulur ve kaynağını seçer
- "⚑ Referans" mevcut kodu yeni başlangıç noktası yapar; yapılmazsa referans çizgi manuel moda girildiği andaki sürüm olarak kalır, düzenledikçe fark birikir
- Yenilemeden önce başlıkta "Yenilenmedi" çıkar ve diyagramın tamamı soluklaşır — eski bir diyagramı güncelmiş gibi göstermektense dürüstçe göstermek iyidir

Neden iki diyagramı yan yana koyup gözle karşılaştırmıyoruz: yan yana bakmak "neresi farklı"yı söyler ama "dal hâlâ orada mı"yı söylemez. Farkı tek diyagrama çizmek bir karşılaştırmayı ortadan kaldırır ve açıkça söylenmesi gereken bir karar da kazandırır (kontrol akışı değişti mi, değişmedi mi).

### Tek dosya HTML çevrimdışı da çalışır

```bash
cflowchart motor.c -f isr -F html -o isr.html                    # 3 KB, Mermaid CDN üzerinden
cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html   # 3.3 MB, ağ olmadan görüntülenir
```

Varsayılan olarak CDN kullanmak dosyayı küçük tutar; kurumsal ağlarda ve üretim hattı makinelerinde `--inline-mermaid` Mermaid'i içeri gömer, çift tıklayınca açılır.

---

## 🔀 Karşılaştırma: iki sürüm (diff)

Kod incelemesinde gerçekten yanıtlanması gereken soru "kaç satır değişti" değil, **dal yapısı değişti mi**dir. Eşiği 48,0 V'den 46,0 V'ye çekmek veya bir koruma kontrolünü sessizce kaldırmak metin diff'inde küçücük görünür ama hiç de aynı şey değildir.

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

| Çıktı | Kullanım |
|---|---|
| `-F text` (varsayılan) | Uç birim ve CI günlükleri, her değişiklik bir satırda eski/yeni satır numarasıyla |
| `-F html` | Yan yana önce/sonra diyagramları, düğümler added / removed / changed olarak renklendirilir |
| `-F mermaid` `-F dot` `-F svg` `-F json` | PR yorumuna yapıştırma, başka araçlara verme |

```bash
# Yalnızca dal yapısı değiştiyse çıkış kodu 1; sadece eşik değişimi geçer
cflowchart diff old.c new.c --fail-on flow

# Herhangi bir farkta çıkış kodu 1
cflowchart diff old.c new.c --fail-on change

# git ile birlikte (eski sürümü geçmişten al)
git show HEAD~1:motor.c > /tmp/old.c && cflowchart diff /tmp/old.c motor.c --fail-on flow
```

### "Metin değişikliği" ile "yapı değişikliği" farkı

İki adım, ikisi de CFG üzerinde:

1. **Önce ifade metnine göre hizala** (LCS). Böylece satır numaralarının kayması, yorum eklenmesi veya başka yerde birkaç satır eklenmesi eşleşmeyi bozmaz.
2. **Sonra her karar noktasındaki çıkan kenarları karşılaştır** (T / F / case hedefleri). Tek ardılı olan ifadelerde "sıradaki ifade hangisi" karşılaştırılmaz; çünkü bu yalnızca yanına satır eklendiğini söyler, kontrol akışının değiştiğini değil — yanlış pozitiflerin ana kaynağı ve en zor kısım budur.

Yalnızca dört tür vardır: `+` eklendi, `-` silindi, `~` metin değişti, `~` dal hedefi değişti. Son satır kararı verir: `control flow: CHANGED` veya `unchanged`.

Sık karıştırılan bir nokta: **bir koşulu başka koşulla değiştirmek** ile **aynı koşulun eşiğini değiştirmek** birebir aynı grafik şeklini üretir; fark yalnızca koşul metnindedir, bu yüzden benzerlikle ayrılır:

| Değişiklik | Benzerlik | Sınıflandırma |
|---|---|---|
| `vout > 48.0f` → `vout > 46.0f` | 0.92 | Aynı ifadenin eşiği değişti: metin değişikliği, yapısal değil (`--fail-on flow` geçer) |
| `ilimit > 30.0f` → `vout > 52.0f` | 0.54 | Bir dal silindi + bir dal eklendi: yapısal değişiklik |

Eşik 0.7: kısa koşullar çok fazla ortak sözdizimi paylaşır (`> `, `.0f`); 0.5 kullanılsa "koruma koşulu değiştirildi" durumunu "sayı değiştirildi" diye yanlış bildirirdi — bu aracın asla kaçırmaması gereken tam da bu tür değişikliktir.

---

## 🚫 Hazır bir araç neden kullanmıyoruz

| Araç | Sorun |
|---|---|
| Doxygen + graphviz | Çağrı grafiği üretir, fonksiyon içi akış diyagramı değil |
| cflow | Metin biçiminde çağrı ağacı, diyagram yok |
| Çeşitli çevrimiçi yapay zekâ araçları | Diyagram tekrarlanabilir değil, yapı sık sık yanlış, kod makinenden çıkıyor |
| libclang tabanlı yaklaşımlar | Kodun tamamen derlenmesini ister; TI C2000 `__interrupt`, `#pragma CODE_SECTION` ve Infineon `__attribute__` görünce baştan başa başarısız olur |

Bu araç tree-sitter ile **hataya dayanıklı ayrıştırma** yapar, yalnızca ifade yapısını alır ve anlamsal analiz yapmaz:

- Derleyici eklentisi içeren kod → yine ayrıştırılır
- Tanımsız makro → etkisiz
- Sözdizimi hatası → yerel olarak atlanır, geri kalan normal çizilir

---

## 🌐 Desteklenen kontrol akışı

| Yapı | Durum | Not |
|---|---|---|
| `if` / `else if` / `else` | ✅ | T/F dal etiketleriyle |
| `for` | ✅ | Başlatma, koşul, artış ayrı |
| `while` | ✅ | Geri kenar doğru |
| `do-while` | ✅ | Koşul döngü gövdesinden sonra |
| `switch` / `case` / `default` | ✅ | **Boş case'ten fallthrough dahil** |
| `break` / `continue` | ✅ | En yakın döngü veya switch'e doğru bağlanır |
| `goto` / etiketler | ✅ | İleri ve geri atlama, birden çok goto birleşmesi |
| `return` | ✅ | Birden çok return tek çıkışı paylaşır |
| İç içe birleşimler | ✅ | switch içindeki break dış döngüye yanlış bağlanmaz |
| Yorumlar | ✅ | Otomatik yok sayılır, düğüm üretmez |
| Çıplak ifade blokları | ✅ | Yalnızca fonksiyon gövdesini yapıştırmak da çalışır |
| Derleyici eklentisi anahtar sözcükleri | ✅ | Hataya dayanıklı atlanır |

---

## 🎛 Komut satırı ve Python API

### Komut satırı

```bash
# Dosyadaki tüm fonksiyonları listele
cflowchart motor.c -l

# Varsayılan: DOT'u stdout'a yaz
cflowchart motor.c

# Fonksiyon seç, SVG üret
cflowchart motor.c -f ctrl_loop -F svg -o ctrl.svg

# Etkileşimli tek dosya web sayfası (Mermaid CDN'den, 3 KB)
cflowchart motor.c -f isr_adc -F html -o isr.html

# Kurumsal ağ / üretim makinesi: Mermaid'i HTML'e göm, çevrimdışı görüntüle
cflowchart motor.c -f isr_adc -F html --inline-mermaid -o isr.html

# Canlı düzenleyiciyi aç
cflowchart serve

# Dosyadaki tüm fonksiyonları toplu üret
cflowchart motor.c -a -F svg -o out/

# Yapıştırılan kod parçasını doğrudan analiz et
cflowchart - -F mermaid < snippet.c

# Yapısal öz denetim: yetim düğümler, eksik çıkışlar vb.
cflowchart motor.c -f ctrl_loop --check --stats

# Kurulum sonrası öz denetim: kaynaklar, ayrıştırıcı, Graphviz
python -m cflowchart.cli doctor

# İki sürümü karşılaştır: dal yapısı değişti mi
cflowchart diff v1/ctrl.c v2/ctrl.c
cflowchart diff v1/ctrl.c v2/ctrl.c -F html -o diff.html
```

| Seçenek | Anlamı |
|---|---|
| `-f, --function` | Hedef fonksiyon adı |
| `-i, --index` | Fonksiyonu sırayla seç, varsayılan 0 |
| `-l, --list` | Tüm fonksiyon tanımlarını listele |
| `-a, --all` | Tüm fonksiyonları toplu çiz (`-o` gerekir) |
| `-F, --format` | `dot` / `svg` / `mermaid` / `html` / `json` |
| `-o, --output` | Çıktı dosyası veya dizini |
| `--check` | Diyagram yapısı sorunlarını bildir |
| `--stats` | Düğüm ve dal istatistiklerini yazdır |
| `--wrap` | Etiket satır kırma genişliği |
| `--splines` | Kenar yönlendirme biçimi, varsayılan `polyline` |
| `--inline-mermaid` | `-F html` iken Mermaid'i sayfaya göm (çevrimdışı, yaklaşık 3.3 MB) |
| `serve` | Alt komut: canlı düzenleyiciyi başlat (`-p` port / `--host` / `--no-browser`) |
| `diff` | Alt komut: iki sürümün fonksiyon kontrol akışını karşılaştır (önceki bölüm) |

### Python API

```python
from cflowchart import flowchart, render_dot, render_svg

cfg = flowchart(open("motor.c").read(), function="ctrl_loop")

print(cfg.statistics())
# {'nodes': 28, 'edges': 32, 'decisions': 6, 'loop': 2, ...}

# Her düğüm kaynak satır numarası taşır, geri atlanabilir
for node in cfg.nodes:
    print(node.start_line, node.kind.value, node.label)

open("ctrl.dot", "w").write(render_dot(cfg))
```

---

## 🧠 Tasarım tercihleri

Bunlar bilinçli kararlardır, yarım kalmış işler değildir:

**1. Makrolar açılmaz.**
`duty = MAX(a, b);` diyagramda tek bir "MAX çağır" işlem kutusu olur, üçlü ifadeye açılmaz.
Neden: bir mühendis kontrol döngüsünü incelerken ihtiyaç duyduğu ayrıntı düzeyi "MAX çağrıldı"dır; açmak okunabilirliği azaltır.

**2. Kısa devre değerlendirmesi bölünmez.**
`if (a && b && c)` tek bir eşkenar dörtgen olarak tam koşulu gösterir, üç iç içe eşkenar dörtgen olmaz.
Katı bir CFG bunu üç karar düğümüne bölerdi ama o diyagram okunamazdı.

**3. `break` / `continue` için ayrı düğüm yoktur.**
Dal kenarından birleşme noktasına doğrudan (kesik çizgiyle) bağlanır; yalnızca `break` yazan kutucuk yığını oluşmaz.

**4. `else`'siz `if` küçük bir birleşme noktası alır.**
Yapısal doğruluk için gereklidir — yanlış dalın inecek bir yeri olmalı. Küçüktür, görsel olarak göze batmaz.

**5. Varsayılan yönlendirme `ortho` değil `polyline`'dır.**
Dik açılı yönlendirme daha "mühendis işi" görünür ama ölçümlerde etiketler boş alanlara itilir ve çizgi parçaları kutuların içinden geçer. `--splines ortho` ile geri dönülebilir.

---

## 🔧 Mimari

Temel varlık çizim değil, aradaki CFG katmanıdır. Yeni bir çıktı biçimi (PlantUML, draw.io, Visio XML) eklemek için yalnızca bir renderer yazmak yeterlidir; analiz koduna dokunulmaz. Web arayüzü de aynıdır — CFG'nin bir başka tüketicisi. Tarayıcıda hiçbir C ayrıştırması yapılmadığı için arayüzün komut satırından farklı bir diyagram üretmesi mümkün değildir.

```
C kaynak kodu
  │
  ├─ parser.py      tree-sitter ayrıştırma, fonksiyon tanımlarını bulur
  │                   ↓
  ├─ ir.py          CFG veri modeli (Node / Edge, her düğüm kaynak satır numarası taşır)
  │                   ↓
  ├─ cfg.py         AST → CFG özyinelemeli inişle kurulum
  │                   · break/continue ertelenmiş çözüm (hedef düğüm henüz yok)
  │                   · goto hedefi ön taraması (ileri atlamayı destekler)
  │                   ↓
  ├─ interface.py   Fonksiyon sınırı: hangi değişkenler girer, hangileri çıkar (üç kural tablosu + sözdizimi taraması)
  │                   · CANDIDATE_RULES  arayüz sayılmayanlar
  │                   · WRITE_FORMS      çağırana yazan atamalar
  │                   · DIRECTION_RULES  kanıt → yön, tablo güdümlü
  │                   ↓
  ├─ diff.py        İki CFG'nin yapısal karşılaştırması (ifade hizalama + çıkan kenar karşılaştırması)
  │                   ↓
  ├─ render/        dot.py / mermaid.py / diff.py
  │                   ↓
  └─ web.py         Yerel HTTP sunucusu: POST /api/render → Mermaid + düğüm satır numaraları
                    (baseline varsa önce diff.py karşılaştırır ve farkı diyagrama çizer;
                     overrides varsa yönü önce uygular sonra renklendirir; GET /api/rules kural tablolarını verir)
                    web_assets/ ön yüz (çerçeve ve derleme adımı yok) + yerel Mermaid

packaging/          Dağıtım katmanı, çalışma zamanına katılmaz
  ├─ cflowchart.spec  PyInstaller onefile yapılandırması (simge, sürüm bilgisi, kaynak toplama)
  ├─ build.py         Tüm çıktıları tek seferde üretir + arşiv içeriğini doğrular
  ├─ Dockerfile       Web arayüzü imajı (python:3.12-slim, root değil, sağlık kontrolü)
  └─ DEPLOY.md        Dağıtım kılavuzu: Docker / systemd / LAN / güvenlik sınırları
```

**Statik analiz ve sunum kesin biçimde ayrılmıştır**: parser / ir / cfg / interface / diff deterministik statik analizdir — aynı kod her seferinde aynı diyagramı verir; renderer'lar ve Web arayüzü yalnızca tüketicidir. Tarayıcıda C ayrıştırması yapılmadığı için arayüzün komut satırından farklı bir diyagram üretmesi mümkün değildir.

---

## ⚠ Bilinen sınırlamalar

- **Makrolar açılmaz**, bu yüzden `#define` içindeki kontrol akışı görünmez.
- **`goto` etiketleri yalnızca aynı fonksiyon içinde çözülür**; fonksiyonlar arası desteklenmez (C de izin vermez).
- **`switch` içinde `if` içine gömülü `case`** (Duff's device vb.) normal işleme indirgenir.
- **Fonksiyon göstericisi çağrıları ve satır içi birleştirici kod** sıradan ifade olarak işlenir.
- **Çok uzun fonksiyonlar** (yüzlerce düğüm) çok geniş diyagram üretir; önce `--stats` ile boyuta bakın.
- Karmaşık diyagramlar için PNG yerine SVG üretip görüntüleyicide yakınlaştırın.
- **Web arayüzü panel genişlikleri sunucuda saklanmaz**, yalnızca tarayıcı localStorage'ında; başka tarayıcıya geçince yeniden sürüklemek gerekir.
- **Web arayüzü tek seferde bir fonksiyon çizer**; birden çok fonksiyon için açılır listeyle değiştirin veya `-a` ile toplu üretin.
- **Web diff referans çizgisi yalnızca geçerli sekmede yaşar**: kodun kendisi localStorage'da saklanır ama referans çizgi saklanmaz (büyük olabilir) ve sayfa yenilenince kaybolur; ayrıca fonksiyonla birlikte gelir, fonksiyon değişince temizlenir.
- **diff ifade metnine göre hizalar**: tamamen yeniden yazma (örneğin farklı bir uygulama yaklaşımı) "bir blok silindi + bir blok eklendi" olarak görünür, satır satır değişiklik değil — o durumda metin diff'i daha uygundur.
- **diff'teki "dal hedefi değişti" yalnızca gerçek karar noktalarına uygulanır**: bir dala ifade eklemek "bir ifade eklendi" sayılır, "dal değişti" değil. Bu, yanlış pozitifleri bilinçli olarak bastırmanın sonucudur; ölçüt `--fail-on flow` bu birleştirmeyi engellemeli mi sorusudur.

---

## 🤝 Geliştirme ve sürümler

```bash
pip install -e .
python -m unittest discover -s tests -v
```

162 test durumu, yanlış yapılmaya yatkın her biçimi ve geliştirme sırasında düzeltilen gerçek hataları (`goto` sonrası kod kaybı, yorumların ifade sayılması, Mermaid kısa etiketlerinin kaçırılmaması, boş daire düğümleri, case kenar etiketlerinin yinelenmesi, koyu temada okunamayan yazı, değiştirilen koruma koşulunun eşik değişikliği sanılması, `p = q`'nun çıkış parametresi sanılması) kapsar ve gerilemeyi önler.

Ön yüzde derleme adımı yoktur: `web_assets/app.js` veya `app.css` dosyasını düzenleyip sayfayı yenileyin; sunucu her istekte diskten okur.

### Dal modeli

Dört dal katmanı tek yönde akar, üç kural vardır:

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──dal──▶  release/*
```

- `feature/*` yalnızca `develop` ile birleştirilebilir
- `main` yalnızca `develop` üzerinden birleştirilebilir
- `release/*` yalnızca `main`'den ayrılabilir

Tam kurallar, doğrulama matrisi, sürüm adımları ve dal politikası denetimini sunucu tarafında zorunlu bir kapıya dönüştürme yöntemi
[`docs/branching.md`](../docs/branching.md) dosyasında. Commit öncesi yerel koruyucuyu açmanız önerilir:

```bash
git config core.hooksPath .githooks
```

### Paketleme ve sürüm çıkarma

```bash
python packaging/build.py          # tek seferde hepsi: exe, wheel, sdist, iki zip, SHA256SUMS
python packaging/build.py --only-exe
python packaging/build.py --skip-exe
```

`dist/` içindekiler tam olarak Releases sayfasına yüklenenlerdir. Bilinmesi gereken iki şey:

- **exe bir PyInstaller onefile'dır**, spec `packaging/cflowchart.spec`. Derleme betiği çıktıyı açıp
  `web_assets` (3.3 MB Mermaid dahil) ve iki tree-sitter uzantısının gerçekten içinde olduğunu doğrular —
  biri eksik olsa bile derleme başarılı olur, yalnızca kullanıcı tıkladığında patlar.
- **Derleme makinesi kendi ürettiği exe'yi çalıştıramayabilir.** Uygulama denetim ilkesi etkin makineler
  imzasız her exe'yi engeller; bu durumda betik otomatik olarak modül yöntemiyle çevrimdışı demoyu üretir,
  bir satır açıklama yazdırır ve derlemeyi kesmez.
- `doctor` alt komutu "kurduktan sonra gerçekten çalışıyor mu" sorusu içindir; gerçekten bir C parçası
  ayrıştırır ve gerçekten arayüz kaynaklarını okur, yalnızca dosya var mı diye bakmaz.

---

## 🗺 Yol haritası

- [ ] Çok fonksiyonlu birleşik görünüm (çağrı zinciri + iç kontrol akışı)
- [x] Etkileşimli arayüz: bağlı düzenleme, düğüme tıklayıp kaynağa gitme (`cflowchart serve`)
- [ ] Yol vurgulama (girişten seçili düğüme kadar yolu renklendirme)
- [ ] VS Code eklentisi: fonksiyona sağ tıkla, doğrudan diyagram çıksın
- [x] `--diff` modu: iki sürüm fonksiyonun kontrol akışı farkı (kod inceleme senaryosu)
- [x] diff'i Web arayüzüne taşıma (`-F html` yan yana; `serve` manuel yenilemeden sonra farkı diyagrama bindirir)
- [x] Paketleme ve dağıtım: Windows tek dosya exe, wheel, Docker dağıtım paketi, GitHub Release
- [ ] Döngüsel karmaşıklık / iç içe geçme derinliği raporu

---

<p align="center">
  <strong>Koda bakıp kontrol akışını tahmin etmeyi bırakın. Bırakın, çizsin.</strong>
</p>

<p align="center">
  <sub><a href="../LICENSE">MIT License</a> · © Hanson</sub>
</p>
