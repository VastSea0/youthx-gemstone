# YouthX · Yapay zekâ destekli kumaş kalite kontrolü

YouthX, hareket eden **ham krem süprem kumaşta** delik ve boya izlerini arayan masaüstü bir yarışma prototipidir. Bu dalda aynı Color v2 modelini iki ortamda çalıştırabilirsiniz.

| Nerede çalışıyorsunuz? | Başlangıç noktası | Ne yapabilirsiniz? |
|---|---|---|
| Windows bilgisayarda, kart olmadan | [Digital Twin laboratuvarı](simulation/README.md) | Sanal kumaşı çekin, kusur ekleyin, gerçek modeli çalıştırın, başarısız kareleri tekrar inceleyin. |
| Gemstone O1 ve kamera ile | [Fiziksel sistem](#fiziksel-sistem) | Karttaki Python/GTK operatör ekranını ve mevcut MacBook kamera aktarımını kullanın. |
| Projeyi geliştirici olarak devralıyorsanız | [Teknik devir ve ilk deney](simulation/README.md#teknik-devir) | Modelin girişini, ölçüm sınırlarını, örnek bir yanlış kararı ve geliştirme sırasını inceleyin. |

> **Claude ile devam etmek için** özel depoda `codex/youthx-digital-twin` dalını açın. [Devir notunu](simulation/README.md) okuyun ve [ilk çalışma talimatını](simulation/README.md#claude-ile-devam) kullanın. Yalnızca `simulation/` klasörünü kopyalarsanız model ve üretim modülleri eksik kalır.

## Windows üzerinde ilk deney

Yeni kurulumda [01-Kurulum.bat](simulation/01-Kurulum.bat) dosyasını bir kez çalıştırın. Kurulu bilgisayarda doğrudan [02-YouthX-Simulasyon.bat](simulation/02-YouthX-Simulasyon.bat) dosyasını açın. Çalıştırıcılar yerel kopyadaki `simulation` klasöründedir. Kart, SSH, harici kamera veya motor gerekmez.

1. **Senaryo seç** listesinden **01 Delik benzeri siyah boya** seçin. Senaryo fiziksel izi belirler. Modelin ne diyeceği önceden atanmaz.
2. **Algoritmalar** sekmesinde Original ile Guard kararlarını ve dört model skorunu karşılaştırın. Sarı kutular siyah nokta adaylarıdır.
3. **Kaydet** düğmesine basın, Space ile kumaşı çekin ve kaydı bitirin. **Kayıtlar** sekmesinde şüpheli kareyi seçip farklı eşiklerle inceleyin.
4. Çıkarken [04-Sistemi-Durdur.bat](simulation/04-Sistemi-Durdur.bat) dosyasını çalıştırın.

![Windows üzerinde YouthX Digital Twin çalışma alanı](simulation/screens/laboratuvar.png)

## Neyi öğrendik?

17 Aralık 2026 tarihli üç sentetik tarama 300 sahneyi kapsıyor. Ağ 268 karede çalıştı. Üretim ön kontrolü 32 karede çıkarımı başlatmadı.

| Soru | Gözlem | Neden önemli? |
|---|---|---|
| Siyah boya delik sanılıyor mu? | Original, 28 siyah boya örneğinin 19'una delik dedi. Guard'da sayı 18 oldu. | Guard iki gerçek delikte de sınıfı geri çekti ve durdurma uyarısını korudu. |
| Küçük siyah noktalar nerede kayboluyor? | İnceleme alanıyla kesişen 0,1–0,75 mm grubunda 0/52, 2 mm grubunda 8/8 aday bulundu. | Kaynak çözünürlüğü ile 320 × 180 önizlemeyi aynı kare üzerinde karşılaştırmak gerekiyor. |
| Sonuçlar sahaya aktarılabilir mi? | Lens, ışık, kumaş ve zamanlama henüz fiziksel düzenekle kalibre edilmedi. | Aşağıdaki eski fotoğraf raporu ile sentetik taramanın örnekleri ve ölçütleri farklıdır. |

[Deney koşulları ve hata analizi](simulation/FAILURE_ANALYSIS.md) · [Test raporu](simulation/TEST_REPORT.md) · [Kalibrasyon](simulation/CALIBRATION.md) · [Bilinen sınırlar](simulation/LIMITATIONS.md)

---

## Fiziksel sistem

Aşağıdaki bölüm devralınan Color v2 kurulumunu açıklar. Windows laboratuvarını kullanıyorsanız kart kurulumu ve eğitim adımlarını atlayın.

17 Aralık 2026 tarihinde devredilen sürüm **Color v2**. MacBook'un dahili kamerası USB-C üzerindeki SSH bağlantısıyla ham kare gönderir. Gemstone O1 üzerinde çalışan Python/GTK uygulaması **Delik** ve **Boya** kararlarını verir. Aynı kutuya düşen belirsiz iz veya yabancı nesnede yeniden bakılmasını ister. **DURDUR** görsel bir uyarıdır. Bu mod motoru yönetmez.

### Üretim kodunu ilk kez doğrulama

Bu özel depo üzerinde çalışın. İçerideki `youthx-gemstone/` ve `youthx-saha-veri/` normal dizinlerdir. Başka Git deposu veya alt modül çekmeniz gerekmez. GitHub hesabınızın bu özel depoya erişimi olmalı.

```sh
gh repo clone VastSea0/youthx-gemstone youthx-dev
cd youthx-dev
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r tools/runtime.txt
python tools/prepare.py --smoke
(cd youthx-gemstone/takimlar/youthx && make test)
```

Python 3.10 veya 3.11 ve C derleyicisi kullanın. `--smoke` model ve raporların SHA-256 değerini kontrol eder, görüntü kaydetmeden yapay bir kareyle ONNX modelini çalıştırır. Doğruluk ölçümü yapmaz. Kamera ve kart gerektirmez.

### Mevcut Gemstone ve MacBook ile canlı deneme

1. Kartın güç ve konsol USB-C girişini bağlayın. `ssh -o BatchMode=yes gemstone hostname` komutunu doğrulayın. Yeni Mac'te SSH yapılandırması için `Host gemstone`, `HostName 192.168.7.2` ve `User gemstone` kullanılır. Kendi yetkili anahtarınızı kullanın. VNC ve SSH erişimini cihaz sahibi ayrı sağlar.
2. Karttaki mevcut kurulum `~/youthx-gemstone/takimlar/youthx` altındadır. Mac başlatıcısı bu yolu kullanır. Çalışan kartta yeniden kurulum gerekmez. Ana dizinin üzerine yeni klon açmayın. Bu sürümde IMX477 gerekmiyor.
3. Mac'te Xcode komut satırı araçları kurulu olmalı. Aşağıdaki komutları özel depo kökünden çalıştırın. Açılan VNC Terminal penceresini açık bırakın. macOS kamera izni sorarsa YouthX Kamera için izin verin.

```sh
cd youthx-gemstone/takimlar/youthx
open scripts/gemstone-ekran.command
open scripts/mac-kamera.command
```

Sol panel canlıdır. Sağdaki kararlar yalnızca orada görünen kareye aittir. **Sonucu tut** kareyi sabitler. Denemeyi bitirirken Mac uygulamasında **Aktarımı durdur ve kapat** seçin. Görüntü hızı yaklaşık 26–30 FPS, karar aralığı yaklaşık 1,5 saniyedir. Hareketli kumaşta iki karar arasındaki kusur kaçabilir. Son günlüğü görüntülemek için Mac'ten çalıştırın.

```sh
ssh gemstone 'cd ~/youthx-gemstone/takimlar/youthx && tail -n 20 "$(cat runs/mac-camera-latest)"'
```

### Temiz kart kurulumu ve güncelleme

Yeni kartta GTK 3, Python 3.10, PyGObject, python3-gi-cairo, derleyici, make, flock ve `:1` ekranında çalışan XFCE/VNC gerekir. Donanım notları [donanim](donanim/README.md) altında. NVMe kurulum betiği diski biçimlendirebilir. Bu proje için çalıştırılması gerekmez.

Kartta bu özel depoyu `~/youthx-dev` konumuna klonlayın veya temiz bir kopyasını aktarın. Yalnız yeni kartta, `~/youthx-gemstone` henüz yoksa bağlantıyı oluşturun.

```sh
cd ~/youthx-dev
python3 tools/prepare.py --install
test -e "$HOME/youthx-gemstone" || ln -s "$PWD/youthx-gemstone" "$HOME/youthx-gemstone"
team="$PWD/youthx-gemstone/takimlar/youthx"
python3 -m pip install --target "$team/runs/deneme-v2/runs/arm64-python" -r tools/runtime.txt
PYTHONPATH="$team/runs/deneme-v2/runs/arm64-python" python3 tools/prepare.py --smoke
make -C "$team" build/mac_nv12.so
```

`--install` çalışan model ile eşiklerini `runs/dual/` altına, denetim alanını `runs/operator-roi.json` yoluna kurar. Farklı dosyaların üzerine yazmaz. Canlı uygulama karttaki kaynak kodunu çalıştırır. Mac'te dosya değiştirmek kartı güncellemez. Güncellemeden önce kartın mevcut kodunu, modellerini ve kalibrasyonunu yedekleyin. `runs/inspection-photos` yerel yüzey referansları bu depoya dahil değildir. Temiz kartta hedef kumaşı ve boş düzeneği yeniden kalibre edin. Referanslar yokken yüzey ayrımına güvenmeyin.

### Fiziksel testler, veri toplama ve eğitim

- [Model ve karar kodu](youthx-gemstone/takimlar/youthx/src/youthx/pair.py) ve [GTK ekranı](youthx-gemstone/takimlar/youthx/src/youthx/live_panel.py) en son değişen bölümler. [Model raporu](youthx-gemstone/takimlar/youthx/training/PAIR.md) etiketi ve yöntemi açıklar.
- **Öncelik** gerçek siyah nesne, gölge, koyu boya ve deliğin karışmasını sınamak. Açık renkli kumaşı sabit ışıkta düz tutun. Önce temiz kumaşı, sonra mavi çizgi, siyah sprey, gerçek delik, gölge ve kumaş üzerindeki siyah nesneyi ayrı ayrı en az 5 saniye gösterin. Aynı anda iki kusur bulunan yeni numuneleri de deneyin. Beklenen kararları, hatalı uyarıları ve gecikmeyi not edin.
- [Ölçüm raporunda](artifacts/color-v2/comparison.json) 45 mavi izli fotoğrafta 43 boya, 46 delikli fotoğrafta 43 delik tespit edildi. 15 yuvarlak boya örneğinde yanlış delik sayısı sıfırdı. Gerçek yabancı nesneler ve gölgeler için başarı oranı henüz bilinmiyor. Bu denemelerde nesne ve gölge örnekleri yapaydı. Eğitimde kullanılan kumaşlar testtekilere benzeyebilir.
- [Telefon veri toplama sitesi](youthx-saha-veri/README.md) için Node.js 20+ ile `cd youthx-saha-veri && npm run build && npm run validate` çalıştırın. `npm run local` yerel koleksiyon başlatır. Barındırılan sitenin ve verilerin yetkileri ayrı yönetilir.
- [Eğitim](youthx-gemstone/takimlar/youthx/training/PAIR.md) için ayrı bir çalışma kopyası kullanın. İlk sürümün eğitim çıktısı da `runs/dual` yoluna yazılır. Bu yüzden kartta eğitim çalıştırmayın. [Colab notları](youthx-gemstone/takimlar/youthx/training/COLAB.md) ve defterler takım dizinindedir.
- [Önceki ağırlıklar](https://github.com/VastSea0/youthx-gemstone/releases/tag/models-2026-12-17) yalnız yeniden eğitim ve eski deneyler içindir. Arşivi **ayrı eğitim kopyasındaki** takım dizininin `runs/` altına açın. Geçmişte kullanılan küçük parametre dosyaları ve raporlar `artifacts/` altındadır. Örneğin `artifacts/dual/pair.npz` ilk sürümdür. Güncel sürüm `artifacts/color-v2/` altındadır.
- Öğrenci gönderileri, `YouthX750.zip`, kimlik bilgileri, yerel fotoğraflar, derleme önbellekleri ve kartın önyükleme dosyaları dahil değildir. Etiketlerin indeksleri özel eğitim arşivindeki dosya sırasına bağlıdır. Yeni veriyle eğitimden önce eşlemeyi gözden geçirin.

## Kaynaklar

Ana proje yerel `youthx` dalındaki `06be0f9` kaydından, saha sitesi `9b3d2b4` kaydından aktarıldı. Eski yarışma deposuna gönderim yapılmadı. [Yarışma şablonu](youthx-gemstone/README.md) ve jüri değerlendirme yolu ayrı tutuldu. `model/baseline.onnx` jüri örneğidir. Gerçek zamanlı ekran `artifacts/color-v2/pair-int8.onnx` modelini kullanır.
