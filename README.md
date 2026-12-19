# YouthX · Gemstone O1 kumaş kontrolü

Canlı denetim sürümü **Color v2**. MacBook'un dahili kamerası USB-C üzerindeki SSH bağlantısıyla ham kare gönderir. Gemstone O1 üzerinde çalışan Python/GTK uygulaması algıladığı tüm kusurları **HATA** olarak gösterir. Delik ve boya modeliyle birlikte, doğrulanmış kumaşta genel kusur kontrolü de çalışır. Yabancı nesnede yeniden bakılmasını ister. Uyarılar görseldir. Bu mod motoru yönetmez.

## Hızlı başlangıç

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

## Mevcut Gemstone ve MacBook ile canlı deneme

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

## Temiz kart kurulumu ve güncelleme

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

`--install` çalışan model ile eşiklerini `runs/dual/` altına, denetim alanını `runs/operator-roi.json` yoluna ve genel kusur modelini `runs/stop-v2/edge.npz` yoluna kurar. Farklı dosyaların üzerine yazmaz. Canlı uygulama karttaki kaynak kodunu çalıştırır. Mac'te dosya değiştirmek kartı güncellemez. Güncellemeden önce kartın mevcut kodunu, modellerini ve kalibrasyonunu yedekleyin. `runs/inspection-photos` yerel yüzey referansları bu depoya dahil değildir. Temiz kartta hedef kumaşı ve boş düzeneği yeniden kalibre edin. Referanslar yokken yüzey ayrımına güvenmeyin.

IMX477 ile yalnız bu depodaki model dosyalarını kullanarak yerel GTK denetimini açmak için takım dizininde `./scripts/denetim.sh --pair` çalıştırın. Kartın mevcut kurulumunda tam model paketi varsa `./scripts/denetim.sh` da aynı **HATA** etiketini gösterir.

## Yarışma değerlendirmesi

`cd youthx-gemstone/takimlar/youthx && ./degerlendir.sh` ile depodaki sentetik veri değerlendirilir. Yerel testte 48 örnekte F1 0,8293 ölçüldü. Gerçek jüri verisi için Gemstone referans ortamı ve TIDL model çıktıları gerekir. Bu devirde gerçek jüri çalıştırması yapılmadı.

## Nereden devam edilmeli?

- Siyah leke denemeleri `codex/color-v2-review`, Windows simülasyonu `codex/youthx-digital-twin` dallarında bulunur. Bu dallar yeni deneylere ayrılmıştır. Canlı kart için `main` dalındaki doğrulanmış sürümü kullanın.
- [Model ve karar kodu](youthx-gemstone/takimlar/youthx/src/youthx/pair.py) ve [GTK ekranı](youthx-gemstone/takimlar/youthx/src/youthx/live_panel.py) en son değişen bölümler. [Model raporu](youthx-gemstone/takimlar/youthx/training/PAIR.md) etiketi ve yöntemi açıklar.
- **Öncelik** gerçek siyah nesne, gölge, koyu boya ve deliğin karışmasını sınamak. Açık renkli kumaşı sabit ışıkta düz tutun. Önce temiz kumaşı, sonra mavi çizgi, siyah sprey, gerçek delik, gölge ve kumaş üzerindeki siyah nesneyi ayrı ayrı en az 5 saniye gösterin. Aynı anda iki kusur bulunan yeni numuneleri de deneyin. Beklenen kararları, hatalı uyarıları ve gecikmeyi not edin.
- [Ölçüm raporunda](artifacts/color-v2/comparison.json) 45 mavi izli fotoğrafta 43 boya, 46 delikli fotoğrafta 43 delik tespit edildi. 15 yuvarlak boya örneğinde yanlış delik sayısı sıfırdı. Gerçek yabancı nesneler ve gölgeler için başarı oranı henüz bilinmiyor. Bu denemelerde nesne ve gölge örnekleri yapaydı. Eğitimde kullanılan kumaşlar testtekilere benzeyebilir.
- [Telefon veri toplama sitesi](youthx-saha-veri/README.md) için Node.js 20+ ile `cd youthx-saha-veri && npm run build && npm run validate` çalıştırın. `npm run local` yerel koleksiyon başlatır. Barındırılan sitenin ve verilerin yetkileri ayrı yönetilir.
- [Eğitim](youthx-gemstone/takimlar/youthx/training/PAIR.md) için ayrı bir çalışma kopyası kullanın. İlk sürümün eğitim çıktısı da `runs/dual` yoluna yazılır. Bu yüzden kartta eğitim çalıştırmayın. [Colab notları](youthx-gemstone/takimlar/youthx/training/COLAB.md) ve defterler takım dizinindedir.
- [Önceki ağırlıklar](https://github.com/VastSea0/youthx-gemstone/releases/tag/models-2026-12-17) yalnız yeniden eğitim ve eski deneyler içindir. Arşivi **ayrı eğitim kopyasındaki** takım dizininin `runs/` altına açın. Geçmişte kullanılan küçük parametre dosyaları ve raporlar `artifacts/` altındadır. Örneğin `artifacts/dual/pair.npz` ilk sürümdür. Güncel sürüm `artifacts/color-v2/` altındadır.
- Öğrenci gönderileri, `YouthX750.zip`, kimlik bilgileri, yerel fotoğraflar, derleme önbellekleri ve kartın önyükleme dosyaları dahil değildir. Etiketlerin indeksleri özel eğitim arşivindeki dosya sırasına bağlıdır. Yeni veriyle eğitimden önce eşlemeyi gözden geçirin.

## Kaynaklar

Ana proje yerel `youthx` dalındaki `06be0f9` kaydından, saha sitesi `9b3d2b4` kaydından aktarıldı. Eski yarışma deposuna gönderim yapılmadı. [Yarışma şablonu](youthx-gemstone/README.md) ve jüri değerlendirme yolu ayrı tutuldu. `model/baseline.onnx` jüri örneğidir. Gerçek zamanlı ekran `artifacts/color-v2/pair-int8.onnx` modelini kullanır.
