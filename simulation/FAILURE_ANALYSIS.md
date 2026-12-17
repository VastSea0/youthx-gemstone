# İlk hata taraması • 17 Aralık 2026

## Gerçek Color v2 modeli, sentetik sahneler

Simülasyon klasöründe `.venv\Scripts\python.exe bench.py 100 42 mixed` komutunu son argüman sırasıyla `mixed`, `spot`, `hole-vs-paint` olacak şekilde çalıştırdık. Aynı seed ailelerine sahip bu üç taramanın sonuçları ayrı değerlendirilmeli. 300 sahnede gerçek CPU ONNX ağı 268 kez çalıştı. Ön kontroller 32 sahnede çıkarımı başlatmadı. Original ve Guard her karede aynı ağ çıktısını kullandı. Her senaryo tek kare ve bağımsız Guard durumu ile başlıyor, zamansal doğrulama ölçülmedi. Kumaş yüzeyi varsayıldı. Aşağıdaki sonuçlar sahadaki başarıyı göstermiyor.

| Deney ve yerel rapor kimliği | Toplam sn¹ | ONNX çağrısı | ONNX P50 / P95 ms |
|---|---:|---:|---:|
| Karma 640 × 360 · 926f514c6ff3413d9f14cbb62435db93 | 10,99 | 85 | 27,67 / 30,11 |
| Nokta 960 × 540 · f38484fa6f4e480585924bcebeed95f1 | 13,25 | 100 | 26,44 / 29,40 |
| Delik ve boya 1920 × 1080 · dca0a50a89294d0183e66b3572babf42 | 28,33 | 83 | 26,76 / 30,07 |

¹ Sahne ve tüm algoritmalar dahil, rapor yazma hariç. Yerel raporlara `runs/<kimlik>/report.html` yoluyla erişilebilir. Raporlar çalışma anındaki HEAD kimliğini gösteriyor, deney dosyaları o sırada henüz commit edilmemişti.

Karma testte 29 sağlam karenin 25'inde iki mod da sağlam dedi. Diğer dördünde kadraj veya nesne uyarısı çıktı. İki modda da açık delik veya boya yanlış alarmı yoktu. 13 boyanın 6'sına iki mod da delik dedi. 41. karede 200 mm yükseklik, 0,65 ışık, 50 mm/sn hız ve 2 mm delik için Original doğru sınıfı verdi. Guard gölge olasılığıyla durdurdu. Durdurma ile doğru sınıflandırma ayrı ölçütler.

### Delik ve boya taraması

100 fiziksel kusurun tamamı üretim ROI'siyle kesişti. Aşağıda yalnız tek doğru sınıf başarı sayıldı. Diğer sütunu nesne, kadraj, belirsizlik ve durdurma uyarılarını kapsıyor.

| Mod ve gerçek tür | Delik | Boya | Sağlam | Diğer |
|---|---:|---:|---:|---:|
| Original · delik | 39 | 0 | 1 | 10 |
| Guard · delik | 37 | 0 | 1 | 12 |
| Original · boya | 19 | 14 | 1 | 16 |
| Guard · boya | 18 | 14 | 0 | 18 |

28 siyah boyanın 19'u Original tarafından delik sanıldı. Bunlar 2–15 mm çap ve 0,45–1,25 bağıl ışık aralığındaydı. Örneğin 26. sahnede 150 mm yükseklik, 1 ışık, 50 mm/sn ve 4 mm siyah boya iki modda da delik verdi. Ters yönde hata bu taramada görülmedi. Guard, 55 ve 69. sahnelerde doğru delik sınıfını olası nesne uyarısına çevirdi. Sırasıyla 15 ve 10 mm delik, 150 ve 200 mm kamera, 0,45 ve 0,75 ışık, her ikisinde 50 mm/sn. İkisinde de durdurma korundu.

Original için her grupta 20 örnekten doğru sayıları 115/130/150/175/200 mm için 12/13/10/9/9 ve ışık 0,45/0,75/1/1,25/1,55 için 14/12/11/15/1 oldu. Hız 10/50/200 mm/sn iken 16/33, 21/36 ve 16/31 doğru. Farklı kusur boyutları ve renkleri etkileri karıştırıyor. 130 mm ile ışık 1,25 ayrı taramalarda öne çıktı. Birlikte ideal oldukları gösterilmedi. Sonraki deneyde aynı fiziksel iz, kontrollü ışık ve arkadan aydınlatmayla tekrar görüntülenmeli.

### Üretim siyah nokta adayı

6 mm varsayılan lens, 5 ms pozlama, 10 mm/sn, bağıl ışık 1 ve her yükseklikte yeniden odaklama ile 100 noktadan 84'ü ROI ile kesişti. Bunların 0,1–0,75 mm grubunda 0/52, 1 mm'de 2/8, 1,5 mm'de 5/8, 2 ve 3 mm'de ayrı ayrı 8/8 eşleşti. Fiziksel sonuç 23/100. Bu örneklerde tüm ROI tekrarlarında aday bulunan en küçük denenmiş çap 2 mm. Adayın oluşması durdurma kararı anlamına gelmiyor. Yeniden boyutlandırmadan önce küçük bölgeyi daha yüksek çözünürlükte ikinci kez incelemek denenebilir.

## Ön deneyler · yalnız klasik aday çıkarımı

Aşağıdaki ilk taramalar üretim bağlanmadan önce yapıldı. Önceki ve güncel çalıştırmaların aynı sahneleri bağımsız örnek sayılmamalı. Her senaryoda tek kare var. Eşleştirme bire bir, IoU ≥ 0,25 veya iki kutunun en büyük boyutu ≤ 2 mm iken merkez uzaklığı ≤ 0,4 mm. Bu tolerans küçük noktaların sonucunu iyimser gösterebilir. İlmek tabanı 16 doku karosuyla sınırlı. Tekrarlar bağımsız saha örnekleri sayılmamalı.

## Karma deney

Simülasyon klasöründe `.venv\Scripts\python.exe bench.py 100 42 mixed`. Görüntü 640 × 360. Toplam hesaplama 8,43 sn, dışa aktarma hariç. İlk rapor klasörü `runs/13596cd08f704feeb6e6be10f8bd5cf9`. Raporlardaki Git kimliği çalıştırma sırasında HEAD konumundaki commit'i gösteriyor. Bu ölçümler sırasında yeni deney dosyaları henüz commit edilmemişti.

| Yöntem | Eşleşen / görünen | Fazladan kutu | Yanlış alarm veren sağlam kare | Aday süresi P50 / P95 ms |
|---|---:|---:|---:|---:|
| Black hat | 38 / 70 | 1610 | 11 / 29 | 3,43 / 5,31 |
| Yerel ortalama | 31 / 70 | 123 | 11 / 29 | 2,86 / 4,19 |
| Gauss farkı | 20 / 70 | 171 | 10 / 29 | 3,52 / 5,10 |

Toplam 71 kusurun birinin görünür kutusu yoktu. Black hat fiziksel kapsaması 38/71. Özellikle yağda 4/19 ve görünür iplikte 2/8 eşleşme var. Delikte 13/16, boyada 11/13 aday bulundu. Bu sayılar sınıflandırma başarısını ölçmüyor. Bağıl ışık 0,35 / 0,65 / 1 / 1,3 iken eşleşmeler 6/18, 13/23, 11/15 ve 8/14. Başka koşullar da değiştiği için en iyi ışık çıkarımı yapılamaz.

## Nokta çapı taraması

`.venv\Scripts\python.exe bench.py 100 42 spot` ile 960 × 540, 6 mm lens, 5 ms pozlama, 10 mm/sn hız, bağıl ışık 1 ve her yükseklikte yeniden ayarlanan odak. Her çap ve yükseklikte iki örnek. Rapor `runs/73f785b586224378bbb3f0c58937ce5c`.

| Yükseklik (mm) | 0,1 mm | 0,2 mm | 0,3–3 mm | Fazladan kutu |
|---:|---:|---:|---:|---:|
| 115 | 0/2 | 2/2 | 16/16 | 35 |
| 130 | 0/2 | 1/2 | 16/16 | 1 |
| 150 | 0/2 | 1/2 | 16/16 | 0 |
| 175 | 0/2 | 0/2 | 16/16 | 0 |
| 200 | 0/2 | 0/2 | 16/16 | 0 |

Black hat ile tüm tekrarların geçtiği en küçük denenmiş çap 0,3 mm. Aradaki değerler denenmedi. 150 mm ikinci tur için uygun bir aday. 115 mm'de ek kutuların artması örgü frekansı, odak ve ölçek için ayrı kontrollü deneyi gerektiriyor.

## Toz, gölge ve ayar araması

`bench.py 30 57 dust` ile 30 sağlam karenin 19'unda, `bench.py 30 57 shadow` ile 5'inde alarm görüldü. Aynı senaryoları yeniden üretip yalnız ilgili parametreyi sıfırlayınca her iki grupta da 4 karede alarm kaldı. Toz 15, gölge 1 ek alarm üretti. Ardışık görüntülerde sabit sensör koordinatını kumaşın ölçülen hareketiyle karşılaştırmak öncelikli geliştirme önerisidir.

`bench.py 30 57 optimize` deneyinde ayrı 30 kalibrasyon sahnesinde 18 ayar tarandı. Tek ve çift seed ile doku aileleri ayrıldı. Maliyet 5 × kaçan + yanlış kutu. Ayrı 30 test sahnesinde öneri (yerel ortalama, kontrast 30, alan 2) 11/19 yerine 13/19 eşleşme, 158 yerine 94 fazla kutu üretti. Ancak sağlam kare alarmı 0/11'den 1/11'e çıktı. Üretim ayarı değiştirilmedi.

## Tahmini kart zamanlaması

`Machine().advance(120, dict(gemstone=1, load=1, direction=1))` ile 120 sanal saniyede 80 zamanlama olayı, 76,5 °C son sıcaklık, 961 ms son çıkarım süresi ve 1500 ms karar aralığı oluştu. Aynı deneyde yük katsayısı 2 olduğunda 42 olay, 90,2 °C, 3035 ms ve 3095 ms elde edildi. 10 mm/sn hızda kararlar arası son mesafe yaklaşık 15 ve 31 mm. Bu olaylar simüle edilen çalışma sürelerinden hesaplandı. Kart ölçümü veya gerçekleşmiş ONNX kararları sayılmamalı.


## Tekrarlanabilirlik kontrolü

4117f5e sürümünde aynı 300 sahneyi aynı parametrelerle tekrar çalıştırdık. Sınıf sayıları ve siyah nokta eşleşmeleri değişmedi. Sıcaklık, güç modu veya arka plan yükü sabitlenmedi. Bu nedenle süreler koşudan koşuya değişiyor. ONNX süresi kamera ve ön işleme süresini dışarıda bırakır.

| Yerel rapor | Saniye | ONNX P50 / P95 ms |
|---|---:|---:|
| Karma · e374bd4c717c4842bcc14462b16fbc6d | 8,47 | 19,30 / 20,70 |
| Nokta · fb752381143249039204fac3311d96b7 | 10,69 | 18,63 / 20,28 |
| Delik ve boya · e5e95195935c4972b2158cf8ce6a3878 | 23,89 | 18,90 / 20,37 |

Color v2 INT8 SHA-256 değeri 51ab05a717ddcf865dacfa384025186b07e7dafe45f610b8059019c1d461a517. Rapor dosyaları yereldir ve Git dışında bırakılmıştır.

## Tam yüzey karşılaştırması

17 Aralık 2026 tarihli deneyde her satır ayrı bir ölçümdür. Tohum 42 için önceki üç koşunun 300 sahnesinde kamera parametreleri, kusurlar, görünür etiketler, Original ve Guard kararları ve üretim nokta kutuları önceki raporlarla bire bir eşleşti. Geliştirme sırasında bu grubu inceledik. Tohum 731 ile aynı üreticiden ayrı bir kontrol grubu oluşturduk. Her iki yöntem her sahnede aynı kaynak görüntüyü aldı.

| Deney | Tohum | Original | Guard | Tam yüzey |
|---|---:|---:|---:|---:|
| Nokta, 960 × 540 | 42 | 23/100 | 23/100 | 81/100 |
| Nokta, 1920 × 1080 | 42 | 23/100 | 23/100 | 93/100 |
| Nokta, 1920 × 1080 | 731 | 16/100 | 16/100 | 91/100 |
| Delik, 1920 × 1080 | 42 | 39/50 | 37/50 | 43/50 |
| Boya, tüm renkler | 42 | 14/50 | 14/50 | 50/50 |
| Siyah boyayı delik sayma | 42 | 19/28 | 18/28 | 0/28 |
| Delik, 1920 × 1080 | 731 | 39/50 | 36/50 | 42/50 |
| Boya, tüm renkler | 731 | 17/50 | 17/50 | 50/50 |
| Siyah boyayı delik sayma | 731 | 17/26 | 16/26 | 0/26 |

Nokta ölçümü konum eşleşmesini sayar. 1080p'de 0,2–3 mm aralığında 180/180, 0,1 mm'de 4/20 eşleşme oldu. 1,5–3 mm aralığındaki 60 nokta aynı zamanda boya etiketi aldı. Boya ve delikte üretim için kare sınıfı, Tam yüzey için sınıf ve konum birlikte arandı. Tam yüzeyde 15 delik belirsiz kaldı. Sentetik pigment, krem örgünün renk oranlarını koruyor. Nötr zemin bu ayrımı kolaylaştırıyor. Gerçek siyah boya ile açıklık tek RGB karede aynı görünebilir. Fiziksel doğrulama için arka ışık açık ve kapalı çekimlerle bağımsız ölçüm gerekir.

Karma 640 × 360 deneyinde 29 sağlam karenin tamamında yeni yöntem boş sonuç verdi. Delik eşleşmesi 7/16, boya 8/13 oldu. Gölge deneyinde 100 sağlam karede 0 yanlış kutu vardı, ancak beşinde kumaş seçilemedi ve duruş istendi. Ayrı çalışan deneyler sırasında yalnız tarayıcının 1080p P95 süresi 11,83–15,12 ms arasında ölçüldü. Oluşturma, ONNX, aktarım ve arayüz buna dahil değildir.

**Kenar testi** için simülasyon klasöründe `.venv\Scripts\python.exe test_surface.py` çalıştırın. 36 adet 1080p karede en, kayma, açı, ışık ve zemin tonu değişti. Geometrik referans sadece ölçümde kullanıldı. Kumaşın 51.083.304 pikselinden 82.853'ü dışarıda kaldı. Kapsama %99,84 oldu. Maskeye giren zemin pikseli 0, kenardan 2 mm içerideki 0,5 mm noktalarda eşleşme 72/72, ek kutu 0 oldu.

Yeniden üretmek için `bench.py 100 42` komutuna sırayla `spot`, `spot-hd`, `hole-vs-paint`, `mixed` ekleyin. Kontrol grubu için `bench.py 100 731` ile `spot-hd`, `hole-vs-paint`, `shadow` kullanın. Her koşunun satır bazında sonuçları yerel runs dizinindedir.
