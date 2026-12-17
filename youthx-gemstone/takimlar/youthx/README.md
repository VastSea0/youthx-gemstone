# YouthX · Adaptif kumaş kalite kontrolü

Gemstone O1, hareket eden kumaşın kamera görüntüsünden kusur adayı çıkarır. Denetleyici, başarıyla işlenen karelerin zamanını ve encoder konumunu kullanarak kumaş hızını sınırlar.

## Problem ve kullanım senaryosu

Amaç, 20–30 cm kumaş üzerinde kusur bulunduğunda kontrollü olarak durmak ve ardışık geçerli kareler arasında taranmamış şerit bırakmamaktır. Çıkarım ve hız kararı kartta çalışır. USB-C bağlantısı geliştiricinin masaüstüne ve SSH oturumuna erişmesini sağlar.

## Donanım düzeneği

Mevcut Gemstone O1 üzerinde Raspberry Pi HQ Sony IMX477 kamera CSI0'a bağlı. Kamera 1920×1080 RG12 aygıtını açılışta `/dev/video-imx477-cam0` olarak sunar. Lens, çekiş silindiri, makara gergisi, motor sürücüsü, encoder ve acil duruşun fiziksel deneyleri bekliyor. [Donanım ve kalibrasyon](docs/README.md).

## Kurulum ve çalıştırma

Bu geliştirme kopyası Gemstone Desktop Ubuntu 22.04, Python 3.10, NumPy ve C derleyicisiyle denendi. Yarışma referansı T3 Gemstone OS Minimal v2026.1 ve Edge AI 11.0'dır. Yarışma çıkarımını ayrı bir eşleşen ortamda doğrulayın.

```bash
cd takimlar/youthx
make test
PYTHONPATH=src python3 -m youthx.run --scenario defect --log runs/sim-defect.jsonl
PYTHONPATH=src python3 -m youthx.run --scenario stall --log runs/sim-stall.jsonl
./degerlendir.sh

# Yalnız Gemstone üzerinde, motor kumandası kullanılmadan
make camera
PYTHONPATH=src python3 -m youthx.run --source camera --frames 120 --log runs/camera-smoke.jsonl

# Repo kökünden, Gemstone üzerinde çevrimdışı jüri akışı
sudo python3 olcum/calistir.py --takim youthx
```

Mac'te Finder’dan [gemstone-ekran.command](scripts/gemstone-ekran.command) dosyasını açın. Başlatıcı mevcut `ssh gemstone` anahtarını kullanır ve noVNC’yi USB-C’ye bağlı, şifreli SSH tüneli üzerinden tarayıcıda açar. Tarayıcı Gemstone’un VNC parolasını ister. VNC, Gemstone’da ayrı bir XFCE oturumu açar. Terminal penceresini açık bırakın. Doğrudan tarayıcı seçeneği [noVNC](https://192.168.7.2:8443/vnc.html).

Gemstone XFCE oturumunda ana denetim programı için [denetim.sh](scripts/denetim.sh) komutunu çalıştırın:

```bash
./scripts/denetim.sh
```

Ana panel yerel Python GTK 3 penceresinde IMX477’nin renkli görüntüsünü açar. **HAZIR** göründüğünde **Denetimi başlat** ile taramayı başlatın. Kusur, hedef kumaşın kaybı veya eski kamera karesi **DURDUR** uyarısını kilitler. Kusur anının karesi ve işaretli bölgeler ekranda kalır. Operatör hattı durdurur, kumaşı geri alır ve temiz kumaş görüntüsünü doğrular. Bundan sonra **Duruşu onayla ve sıfırla** kullanılabilir. Numune toplamak için ana panelin kamera oturumunu kapatın ve önizleme penceresini açın.

USB-C ile bağlı, modelleri ve güncel kamera yazılımı kurulu Gemstone için Mac’te [canli-denetim.command](scripts/canli-denetim.command) dosyasını açın. Betik kapalı paneli yedekleyip günceller, uygulamayı başlatır ve VNC bağlantısını açar. Çalışan bir denetimi kesmez. **İşleme** kartın kontrol ettiği kare sayısını, **Ekran** GTK’ya gönderilen kare sayısını saniye başına gösterir. VNC üzerinden Mac’e ulaşan hız daha düşük olabilir.

### MacBook kamerasıyla USB-C üzerinden canlı deneme

Kartta proje, model dosyaları, kumaş referansları ve ARM64 paketleri kurulu olmalı. Mac'te Xcode komut satırı araçları ve `ssh gemstone` anahtarlı bağlantısı kullanılır. Bu modda IMX477 gerekmez.

1. Gemstone masaüstüne bağlanın. Mac'te VNC açık değilse `scripts/gemstone-ekran.command` dosyasını çalıştırın.
2. Mac'te `scripts/mac-kamera.command` dosyasını açıp gerektiğinde YouthX Kamera'ya kamera izni verin. Karttaki alıcıyı SSH başlatır. Kamera seçimi yalnızca Mac'in dahili kamerasıdır.
3. Gemstone panelinde **MacBook USB-C** yazısını kontrol edin. Kumaş soldaki görüntüyü doldursun. Delik ve boya modu otomatik incelemeye başlar. Eski model paketinde üç temiz kareden sonra denetim başlar ve duruş alarmı operatör onayı gerektirir.
4. Aktarımı bitirmek için Mac'teki **Aktarımı durdur ve kapat** düğmesini kullanın. Gemstone üzerinde bir duruş uyarısı kaldıysa yeniden bağlanmadan önce inceleyip eski pencereyi kapatın.

Mac AVFoundation'dan aldığı 640×480 NV12 kamera çıktısını SSH üzerinden iletir. Mikrofon kullanılmaz, görüntüler diske yazılmaz. Gemstone her kareyi ayrı ister. Kartın istek zamanı, gecikmiş yanıtları elemek için kullanılır. Gösterilen süreye VNC ekran gecikmesi dahil değildir. Kart merkezdeki 640×360 alanı seçer, 320×180 RGB'ye dönüştürür ve hedef kumaş kontrolünden geçirir. Edge ve ayrıntılı inceleme modelleri kartta çalışır. IMX477 referanslarının bu kamerayla başarımı ayrıca doğrulanmalıdır. Bu deneme yarışmanın bağımsız test betiğini değiştirmez.

### Delik ve boya

Kartta `runs/dual/pair-int8.onnx` ve `runs/dual/pair.json` varsa Mac kamera başlatıcısı iki sınıflı modu seçer. IMX477 için `scripts/denetim.sh --pair` kullanılır. Eski modeller ve eski denetim modu korunur.

Sol panel canlıdır. Sağdaki görüntü, iki **VAR / YOK** kararının ait olduğu karedir. **Sonucu tut** sağdaki görüntüyü ve iki kararı birlikte sabitler. Model en belirgin bölgeyi yaklaşık bir kutu ile gösterir. Yüzde model puanıdır. Çıktı kumaşın hasarlı alan yüzdesini ölçmez. Renk sürümünde boya hedefi koyu sprey boyayı ve mavi dahil renkli kalem izlerini kapsar. Kalem ve boya malzemesini birbirinden ayıramaz. Nesne veya belirsiz iz uyarısında sonuç yerine çizgi görünür. Kadrajı açıp tekrar kontrol edin. İki YOK sonucu kumaşın tümüyle kusursuz olduğunu göstermez.

Bu mod görsel uyarı verir. DURDUR, gösterilen kareye aittir. Yeni kare geldikçe değişir. Motor kontrolü ve kilitli duruş kullanılmaz. Yüzey belirsizse ekrandaki uyarıyı dikkate alın. Kameradan kumaşı kaldırırken veya bant hareketliyken sonuç daha önce incelenen kareye ait olabilir. [Eğitim ve ölçümler](training/PAIR.md).

### Önceki sade canlı ekran

Gemstone'da Edge ve ayrıntılı modellerin yanında `runs/detect-v2/preview.onnx` varsa sade ekran açılır. Bu dosyayı aynı YOLO11s ağırlıklarından oluşturmak için ONNX ve NumPy kurulu ortamda takım dizininden çalıştırın.

```sh
python3 training/preview_yolo.py runs/detect-v2/best.onnx runs/detect-v2/preview.onnx 224
```

- Solda denetim alanı canlıdır. Edge alarmı sırasında veya yüzey belirsizken sarı kutular yerel koyuluk farklarını gösterir. Tek başına kusur sınıfı belirtmez.
- Sağda YOLO11s son işlediği kareye kırmızı kutular çizer. Her kutuda sınıf ve o sınıfa ait model güven puanı yer alır. Güven puanı kumaşın hasarlı alan oranını veya doğrulanmış başarı oranını göstermez. Kutu eşiği %25'tir. **Sonucu tut** yalnızca sağdaki kareyi sabitler.
- **Kumaş doğrulanmadı** yazarken sağdaki sonuçlar yalnız önizlemedir. Bekleme durumunda denetim başlamaz. Sol taraftaki FPS tüm kare kontrol döngüsünü ölçer. YOLO ayrı iş parçacığında çalışır ve her seferinde güncel kareyi alır.
- **DURDUR** operatöre yönelik bir uyarıdır. Motoru yönetmez. Kusur duruşunda sağdaki kare sabitlenir ve ayrıntılı model aynı kareyi inceler. Üç temiz kare geldikten sonra duruşu onaylayıp ayrıca denetimi başlatın.

224 piksel sürümü telefon doğrulama kümesindeki 62 kusurlu karenin 23'ünde kutu üretti. 12 karede en az bir kutu hem tür hem konum açısından eşleşti (IoU ≥ 0,50). Üç temiz karede kutu üretmedi. Bu küçük sürüm hızlı önizleme içindir. MacBook kamerasıyla bağımsız doğruluk ölçülmedi.

### Önizleme modeli olmadan üç modelli denetim

`runs/stop-v2/edge.npz` varsa panel hedef kumaşı doğruladığı her karede Edge modelini çalıştırır. Canlı kararı Edge verir. **DURDUR** operatöre bir uyarıdır. Motoru kontrol etmez. Kırmızı çerçeve taranan alanı işaretler. DINOv2 ve YOLO11s aynı duruş karesini arka planda inceler. DINOv2 skoru ayrı bir görüş verir. YOLO11s yalnızca güven eşiğini geçen adaylara kutu çizer. Kutu bulunamaması alarmı silmez. Ana görüntü canlı kalır. Sağdaki küçük resim duruş karesini gösterir. **İncelenen kare** ile büyütün, **Canlı görüntü** ile akışa dönün. Sıfırladıktan sonra yeniden başlatmak gerekir.

Denetim başlamadan **Kareyi incele** ile sabit bir kareyi sınayabilirsiniz. Kamera çalışmaya devam eder. `--auto-start` ilk üç temiz kareyle denetimi yalnızca bir kez başlatır. `--legacy` eski referans modunu seçer. `--demo` gerçek modelleri kullanmaz.

Model klasörleri `runs/stop-v2/` (edge.npz, alarm.onnx, alarm.json) ve `runs/detect-v2/` (best.onnx) altında olmalı. Panel ayrıca `training/edge_alarm.py`, ONNX Runtime, Pillow ve NumPy kullanır. Kartta ARM64 Python 3.10 paketleri `runs/deneme-v2/runs/arm64-python` dizininden yüklenir. İsteğe bağlı `runs/operator-gain` dosyası IMX477 analog kazancını açılışta belirler. Bu ayar ortama özgüdür. Edge modelinin bölgesi `runs/operator-roi.json` ile aynı olmalı. Ayrıntılar için [model karşılaştırmasına](training/MODELS-v2.md) bakın.

Yeşil çerçeve denetim alanını gösterir. Sabit düzeneğin kamera alanı 320×180 önizleme pikseliyle `--roi X Y W H` seçeneğinde veya yerel `runs/operator-roi.json` dosyasında tanımlanabilir. Kamera ya da kumaş konumu değişirse yeşil çerçeveyi kumaşın üzerinde yeniden doğrulayın.

Gemstone XFCE oturumunda canlı önizleme için takım klasöründen `./scripts/onizle.sh` çalıştırın. Pencere IMX477’nin otomatik beyaz dengesi uygulanmış renkli görüntüsünü, model skorunu, FPS’yi ve karar gecikmesini gösterir. Belirgin kumaş kenarları tespit alanından çıkarılır. Görüntüdeki koyu ve açık yerel kontrast bölgeleri ayrı kutularla işaretlenir. Önizleme gözlem modunda çalışır ve Gemstone Desktop imajındaki Python GTK 3 (`python3-gi`, `gir1.2-gtk-3.0`) ile NumPy paketlerini kullanır.

Kumaş tanıma için makara veya parça kimliğini girin. **Temiz hedef kumaş** ve **Kumaş yok / yabancı yüzey** etiketlerinin her biriyle üç farklı görünümü kaydedin. Uygulama kalibrasyon sonrasında kusur incelemesini hedef kumaşla eşleşen karelerde gösterir. Eğitim sırasında gösterilen kutular ön inceleme adaylarıdır.

Yağ lekesi, kir, çizik, delik, dokuma bozukluğu ve yabancı cisim örneklerini ayrı etiketleyin. **Etiketli fotoğraf kaydet** düğmesi seçili kusur kutusunu ve fotoğrafı Gemstone’daki `runs/inspection-photos/` dizinine yazar. Kutuyu seçmek için üzerine tıklayın veya görüntü üzerinde sürükleyerek yeni bir kutu çizin. Uygulama, en az üç örneği bulunan kusur sınıflarını karşılaştırır. Sınıf eşleşmesi belirsizse görünür işareti genel adıyla gösterir. [Gerçek ve sentetik değerlendirme](training/README.md).

## Mac simülasyonu

Mac'te [simulasyon.command](scripts/simulasyon.command) dosyasını Finder'dan açın veya bu klasörde `./scripts/simulasyon.command` çalıştırın. Başlatıcı uygulamayı yerel tarayıcıda açar. Python 3, NumPy ve Pillow gerekir. Paketler eksikse bir sanal ortam kullanın:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy Pillow
./scripts/simulasyon.command
```

**Taramayı başlat** ile yağ, küçük kesik, büyük yırtık ve sprey boyanın sırasıyla kameradan geçmesini deneyin. Her duruşta hasarlı numuneyi değiştirin, kumaşı geri alın, yeniden taramayı onaylayın ve taramayı başlatın. Temiz kumaş ve kumaş yok senaryoları menüden seçilebilir. Kamera FPS değerini kademeli düşürerek hız sınırlamasını izleyin. Ani kare kaybı veya büyük encoder sıçraması duruşu tetikleyebilir.

Sentetik RGB kareler, renkli önizlemedeki kumaş tanıma ve kusur inceleme kodundan geçer. Simülatör hedef kumaş kaybını ve kusur kutularını ortak hareket denetleyicisine bağlar. Motor, encoder ve kare zamanları simüle edilir. Gemstone kamera, model başarımı, motor fren mesafesi ve gecikme ölçümleri için fiziksel koşu gerekir. **Testleri çalıştır** düğmesi veya `./scripts/simulasyon.command --check` 12 senaryoyu doğrular.

[14 Aralık 2026 tarihli şartname](https://cdn.t3kys.com/media/uploads/2026/12/14/JLb6L25H4OoanIiM8WmrttcpAl9Q3aul.pdf) uyarınca yarışma çıkarımı çevrimdışı olarak O1 üzerinde çalışır. Açık kaynak fork için upstream pull request açılır. Başvuru formuna fork ile 30–90 saniyelik kesintisiz, gerçek O1 çalışma videosunun bağlantıları girilir. Son teslim 20 Aralık 2026 saat 23.59 TSİ.

## Model

- **Mimari:** 128×128 örneklenmiş ROI üzerinde 8×8 bölge ve üç parlaklık/kontrast özelliği. Her bölgeyi bir eğitilmiş lojistik sınıflandırıcı puanlar. Görüntü skoru en yüksek bölge skorudur.
- **Model biçimi:** Aynı ağırlıkların [ONNX](model/baseline.onnx) ve [NumPy](model/baseline.npz) sürümleri.
- **Görev türü:** Temiz/kusurlu görüntü sınıflandırması. Birincil metrik F1, yardımcı metrikler precision ve recall. En yüksek skorlu bölgenin yeri tanılama günlüğüne yazılır.
- **Eğitim verisi:** Tekrarlanabilir 400 sentetik dokulu örnek. Gerçek kumaş numuneleri eklendiğinde fiziksel makara/numune bazında ayrım uygulanır.
- **Test verisi:** Eğitimden farklı tohumlarla üretilen 48 sentetik PGM dosyası. [Test seti](test-seti/README.md).
- **Eğitim süreci:** [Eğitim ve veri hazırlığı](training/README.md).
- **Hızlandırıcıya derleme:** `training/compile_tidl.py`, Gemstone J722S ile uyumlu TI x86_64 derleme ortamına ve temsil edici kalibrasyon örneklerine ihtiyaç duyar. TIDL artefaktları ve hızlandırıcı sonucu henüz üretilmedi.
- **Hızlandırıcıda / CPU'da çalışan kısım:** Mevcut testte kamera ön işlemesi, bölge modeli ve karar Gemstone CPU’sunda çalıştı. TIDL hedefinde ön işleme ve karar CPU’da kalır. Modelin hızlandırıcıya aktarımı derleme günlüğünden doğrulanacak.

## Sonuçlar

Gemstone’da yapılan geliştirme testleri:

| Test | Gözlem |
|---|---|
| Canlı kamera ve yerel çıkarım | 120 kare, yaklaşık 50 işlenen FPS, yakalamadan skora p95 yaklaşık 11 ms |
| Sentetik test seti | F1 0,8293, precision 1,00, recall 0,7083 |
| Kusur simülasyonu | `DEFECT_STOP`, hız sıfırlandı |
| Kare kesintisi simülasyonu | `FAULT_STOP`, hız sıfırlandı |

Canlı testte motor kullanılmadı. Sentetik metrikler gerçek kumaş başarımını ölçmez. FPS ve gecikme kamera ve NumPy denemesine aittir.

## Demo videosu

Kamera, motor ve gerçek kumaş birlikte doğrulandıktan sonra kesintisiz yarışma videosu çekilecek.

## Bu yarışmadaki katkı

Proje bu yarışma için geliştirilmiştir. Depo çevrimdışı çıkarım, adaptif hız kontrolü, encoder eşlemesi, duruş simülasyonu, model eğitimi ve değerlendirme kodunu içerir.

## Kullanılan yapay zekâ araçları

OpenAI Codex, yazılımın oluşturulması ve kart üzerindeki geliştirme testlerinde kullanıldı.

## Takım ve lisans

- **Takım:** YouthX.
- **Lisans:** [MIT](LICENSE).
- **Veri ve ağırlıklar:** Depodaki sentetik örnekler ve bu örneklerle eğitilen ağırlıklar bu proje kapsamında üretilmiştir.
- **Bağımlılıklar:** NumPy BSD-3-Clause, ONNX ve ONNX Runtime Apache-2.0 ve MIT, Pillow HPND. TI Edge AI bileşenleri üretici koşullarına tabidir.
