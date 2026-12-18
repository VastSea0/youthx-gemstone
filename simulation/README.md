# YouthX Digital Twin

**Kumaş İnceleme ve Simülasyon Laboratuvarı** · Windows 11 · Yerel çalışma · Color v2 INT8

Bu laboratuvarın amacı, fiziksel prototipe erişim yokken gerçek karar yazılımının hangi koşullarda yanıldığını bulmaktır. Kumaşı, ışığı ve kamera arızalarını yazılım üretir. Tam yüzey modu kaynak görüntüyü tarar. Original ve Guard aynı kare üzerinde depodaki eğitilmiş modeli çalıştırır. **Saha başarısı henüz doğrulanmadı.**

[Başlatma](#başlatma) · [Teknik devir](#teknik-devir) · [Üç hatayı yeniden üretme](#üç-hatayı-yeniden-üretme) · [Toplu deneyler](#toplu-deneyler) · [Testler](#testler) · [Sonraki işler](#sonraki-işler) · [Claude ile devam](#claude-ile-devam)

![Ham krem süprem, makara düzeneği ve iki kamera paneli](screens/laboratuvar.png)

## Otomatik test günlüğü

**18 Aralık 2026 · Standart deneylerin durma ölçütleri sağlandı.** Tarama sürümü `55aea95be60d`. Üç ardışık turun aynı tohumlarla tekrarı da geçti. Otomatik geliştirme döngüsü bu noktada sona erdi. Aşağıdaki komutlarla testler yeniden çalıştırılabilir. Sonraki çalışma için zor koşul profilini ve fiziksel kamera doğrulamasını kullanın.

| Standart tohum | Delik | Siyah boya | Nokta | Temiz | Kumaş kapsamı |
|---|---:|---:|---:|---:|---:|
| 2201806 | 32/32 | 31/32 | 32/32 | 32/32 | %99,71 |
| 2201807 | 31/32 | 32/32 | 32/32 | 32/32 | %99,70 |
| 2201808 | 31/32 | 32/32 | 31/32 | 32/32 | %99,71 |

384 sentetik karede iki delik boya sayıldı, bir boya belirsiz kaldı ve bir nokta kaçtı. Hiçbir siyah boya delik sayılmadı. Ek kutu ve maskeye giren zemin pikseli sıfırdı. 65 otomatik test geçti. Önceki 42 ve 731 serilerinde 1080p nokta eşleşmeleri 94/100 ve 93/100, 960 px genişlikte 42 serisi 81/100 oldu. İlk gürültü filtresi 731 serisinin 61. karesindeki 0,1 mm izi de elemişti. İkinci komşu piksel için tepe kararmasının üçte biri kullanılarak bu iz geri kazanıldı. Görünür delik sonuçları 43/50 ve 42/50, boya sonuçları iki seride de 50/50 kaldı. Daha zor optik koşullarda aynı doğruluk elde edilemedi. [Zor profil sonuçları](#gölge-zemin-ve-sıkıştırma--18-aralık-2026) ve sınırlar aşağıda yer alıyor.

```powershell
Set-Location simulation
.\.venv\Scripts\python.exe -X utf8 auto_scan.py
.\.venv\Scripts\python.exe -X utf8 auto_scan.py --seed 1812
.\.venv\Scripts\python.exe -X utf8 -m unittest discover
.\.venv\Scripts\python.exe -X utf8 test_surface.py
```

[Otomatik tarama](auto_scan.py) her turda aynı kadrajı temiz kumaş, delik, siyah boya ve nokta ile ayrı ayrı üretir. 32 grup, 128 adet 1080p kare eder. Değişen koşullar arasında beyaz dengesi, JPEG kalitesi, kumaş eni, zemin tonu, ışık, gölge, hız, açı, gürültü, çap ve kenara uzaklık var. Etiketler yalnızca ölçümde kullanılır. Delik ve boyada sınıfla konum, noktada konum aranır. Maske yoksa temiz kare başarısız sayılır. Ek kutuları ayrıca kontrol edin.

Her dört kareden sonra yerel `runs/auto/<tohum>-<grup sayısı>-<kod özeti>/` klasöründe grup JSON dosyası ve README güncellenir. Dosya adı sıfır tabanlı grup numarasıdır. Her satırda sahneyi üretmek için gerekli ayarlar ve karar bulunur. `complete.json` tamamlanmayı gösterir. Parametresiz komut aynı kod ve grup sayısıyla yarım kalan turu tamamlar, aksi halde yeni tohum seçer. Kod değiştiğinde önce eski tohumu yeniden çalıştırın. Değişiklikleri başka bir tohumda doğrulayın. Önbellekteki tamamlanmış turu yeni ölçüm saymayın. Sürelerin karşılaştırılmasında eşzamanlı CPU yükünü dikkate alın.

**Durma ölçütleri.** Üç yeni turda ayrı ayrı en az 31/32 delik, 31/32 siyah boya, 30/32 nokta ve 32/32 temiz kare hedeflenir. Boyayı delik sayma, ek kutu ve maskeye zemin sızıntısı olmamalı. Kumaş kapsaması en az %99,5 olmalı. Önceki 42 ve 731 ölçümlerini, kenar deneyini ve otomatik testleri de yeniden doğrulayın. Bu ölçütler simülasyondaki geliştirme hedefidir. Gerçek kumaşta başarı iddiası için bağımsız fiziksel ölçümler gerekir. Daha fazla ilerleme yalnız fiziksel örneklerle mümkünse nedeni kaydedip otomasyonu duraklatın.

### İlk tur · 18 Aralık 2026

Önceki sürüm `36fe780`. Tohum 1812, grup sayısı 32. İlk kod özeti `27e29077d8cf`, son ölçüm `3529b3d64b55`. Kamera beyaz dengesi değiştiğinde nötr delik sıcak renk aldı. Görüntüde kumaş dışında kalan koyu ve tutarlı piksellerden renk kaymasını ölçüyoruz. Zemin üzerinde kusur aranmıyor. Güvenilir referans bulunamazsa önceki sınıflandırma kullanılıyor.

| 1080p deneyi | Temiz | Delik | Siyah boya | Nokta | Ek kutu | Maskeye giren zemin |
|---|---:|---:|---:|---:|---:|---:|
| 1812 önce | 32/32 | 8/32 | 18/32 | 28/32 | 0 | 0 piksel |
| 1812 sonra | 32/32 | 26/32 | 30/32 | 28/32 | 0 | 0 piksel |
| 97241 ayrı kontrol | 32/32 | 27/32 | 29/32 | 32/32 | 0 | 0 piksel |

İlk düzeltmede 1812 grubunun 024 numaralı JPEG 85 örneğinde boya delik sayıldı. Renk yakınlığı koşulunu sıkılaştırınca bu karar belirsiz oldu. İki delik daha belirsiz kaldı. [Regresyon testleri](test_auto_scan.py) bu olayı, iki yönde renk kaymasını, eşlenmiş kareleri ve kesintiden devamı denetler. 41 test geçti. Son iki turda maske kapsamı %99,85, tarayıcı P95 yaklaşık 18 ms. İki tur birlikte çalıştı.

**İlk turdaki takip konusu.** Kontrol tohumu 97241, grup 023, 6 mm delik boya sayıldı. JPEG 95, beyaz dengesi 1,10, zemin 15, gölge 0,6. Önce bu sahneyi aynı koşullarda sıkıştırmasız ve gölgesiz ayrı ayrı üretin. Koyu sinyalde referansın güvenilirliğini ölçün. Tohum 1812 grupları 005, 013, 021, 031 içindeki 0,2 mm izler de kaçtı. Eski tohumları geliştirme için kullanıp yeni kontrol grubu ayırın. Hedefler henüz sağlanmadı.

### İkinci tur · 18 Aralık 2026

Tek karede 97241/023 numaralı 6 mm açıklık JPEG 95 ve gölgeyle boya sayılıyordu. JPEG kapatılınca veya gölge kaldırılınca doğru karar geri geldi. Renk farkını artık kenar geçişinin çap ve yerel kontrasta göre keskinliğiyle birlikte değerlendiriyoruz. Hareketle yayılan küçük izler için ikinci geçiş eklendi. Ölü pikselin ortalama filtresinde genişlemesi ve çapraz gürültü çiftleri yanlış alarm ürettiği için ham komşu pikseller kontrol ediliyor. 1812/005, 013, 021, 031 noktaları ve 97241/023 delik ile boya çifti regresyon testine alındı.

Yeni kontrol gruplarında tek kareli ara sürüm `be44d8375b94` toplam 96/96 temiz, 88/96 delik, 93/96 boya ve 93/96 nokta verdi. Tohumlar 4051, 6027, 8119. İki delik boya sayıldı. Üç nokta kutusu önizlemede vardı ama uzunluk oranı nedeniyle nokta sayacına girmedi. Kısa hareket izlerinin sayımı buna göre düzeltildi. Ek kutu ve zemin sızıntısı sıfırdı. Eşzamanlı yükte P95 tarama süresi 48–51 ms aralığına çıktı. Windows 4051 grubunda özet dosyasını geçici kilitledi. Tur kaldığı yerden tamamlandı. Artık geçici dosya adları ayrı ve kısa kilitlerde yazma tekrarlanıyor.

### Çift ışık ve arıza incelemesi · 18 Aralık 2026

**Aydınlatma → Çift ışık doğrulaması** seçeneğini Tam yüzey modunda açın. Normal alt panel değeri 0 olmalı. Uygun bir aday bulunursa simülatör aynı pozda, farklı sensör gürültüsüyle, panel gücü 0,85 olan ikinci görüntüyü üretir. Algoritma çekirdek parlaklığındaki artıştan çevredeki kumaş artışını çıkarır. Güçlü geçiş delik lehine kanıttır. Yetersiz panel yanıtında ilk karar korunur. Çelişki varsa belirsiz iz dönebilir. İkinci kare kayıtta panel klasöründe saklanır. Eski kayıtlarda ve donmuş kamerada yeni poz uydurulmaz. Yüklenen tek görüntüde bu yöntem çalışmaz.

Varsayılan tek kare yöntemi korunuyor. Gerçek kamerada ikili çekim için aynı konumun korunması, senkronizasyon ve alt aydınlatma gereklidir. Buradaki eşzamanlılık ve ışık geçirgenliği benzetim varsayımlarıdır. Donanım çalıştırılmadı.

| Tohumlar | Yöntem | Delik | Siyah boya | Nokta | Temiz |
|---|---|---:|---:|---:|---:|
| 41873, 9337, 50012 | Tek kare | 89/96 | 95/96 | 95/96 | 96/96 |
| Aynı sahneler | Çift ışık | 96/96 | 96/96 | 95/96 | 96/96 |
| 32671, 64103, 98321 | Tek kare | 90/96 | 90/96 | 96/96 | 96/96 |
| Aynı sahneler | Çift ışık | 96/96 | 95/96 | 96/96 | 96/96 |

İlk üç turun ardından 41873/014 numaralı zayıf hareket izini kaçıran ek tepe eşiği kaldırıldı. Son üç turda ek kutu ve zemin sızıntısı sıfır, maskenin kapsaması %99,84–99,85 oldu. 98321/011 sahnesinde ilk karar delikti, panel bunu reddetti. Doğru boya sınıfını doğrulamak için kanıt yetersiz kaldı. Tek değişkenli denemede JPEG kapatılınca, beyaz dengesi nötre dönünce, gölge kalkınca veya hareket durunca aynı boya doğru tanındı. 8119/007 ve 8119/024 deliklerini panel doğruladı. Geliştirme grubunda tek kare için de iyileştirme gerekiyor.

[İnceleme aracı](investigate.py) tamamlanan turun hatalarını güncel kodla tekrar çalıştırır. Her seferinde yalnız bir kamera veya hareket ayarını değiştirir ve aynı klasöre probes.md ile probes.json yazar. Sonuç bir etkenle ilişki gösterir, kesin nedensellik kanıtı sağlamaz.

```powershell
.\.venv\Scripts\python.exe -X utf8 auto_scan.py --seed 98321 --panel
# Komutun yazdırdığı klasörü kullanın
.\.venv\Scripts\python.exe -X utf8 investigate.py runs/auto/98321-32-panel17958009d74c
```

Yukarıdaki klasör yerel örnektir. Yeni kodla özet değişir. 42 ve 731 ara sürüm tekrarlarında 1080p nokta eşleşmesi 94/100 ve 93/100, delik 43/50 ve 42/50, boya her iki grupta 50/50 oldu. 36 kenar karesinde 72/72 eşleşme ve sıfır zemin pikseli ölçüldü. 40 gürültülü, ölü pikselli karede eski yöntem 3, yeni yöntem 0 ek kutu üretti. Kuvvetli ışıkta kadrajı dolduran boş levha sorunu için loş karelerde doku tekrarı kontrolü eklendi. Dokusuz veya düşük çözünürlüklü loş yüzeylerde çekim tekrarı gerekebilir. Tek işlemde 30 temiz kare üzerinde tarama P95 yaklaşık 26 ms'den 18 ms'ye indi. Bu süre render, ikinci poz, önizleme ve ONNX sürelerini içermez.

### Yakın kusurlar ve kesintisiz deneyler · 18 Aralık 2026

[Yakınlık testi](test_nearby.py) aynı görüntüde bir delik, bir siyah boya ve iki küçük nokta üretir. 6 mm çaplı her lekenin yanına 0,4 mm nokta yerleştirilir. Kenarlar arasındaki boşluk 0,25, 0,5, 1 veya 2 mm olur. Kontrol karesinde yalnız noktalar kaldırılır. Çift ışıkla sınıf ve konum bire bir eşleştirilir.

130000 tohumlu 40 karede eski çevre filtresi 80 noktanın 57'sini buldu. Birkaç koyu pikselden oluşan çekirdeği koruyunca 80/80 oldu. 273100 kontrol tohumunda da 80/80 bulundu. İki dizinin 80 noktasız kontrol karesinde ek kutu çıkmadı. Toplam 160 karede 320 büyük iz eşleşti. Büyük kusurlar bu deneyde daireseldir. Bitişik ve üst üste binmiş izlere genelleme yapılmamalı.

[Deney dizisi](campaign.py) varsayılan tek kare tarayıcısını ardışık yeni tohumlarla ölçer. Her turdan sonra en çok üç sorunlu sahneye tek değişkenli kontroller uygular. Kaynakları veya ağırlıkları kendisi değiştirmez. Kod değişirse, üç ardışık tur hedeflere ulaşırsa ya da süre veya tur sınırı dolarsa durur. Süre kontrolü tur sınırında yapılır. Yeniden başlatırken aynı komutu kullanın. Süre yeniden başlar, aynı sürümde tamamlanmış turlar tekrar hesaplanmaz. Deney klasörüne boş bir STOP dosyası koymak da o turdan sonra durdurur.

```powershell
# simulation klasöründe
.\.venv\Scripts\python.exe -X utf8 test_nearby.py --seed 273100
.\.venv\Scripts\python.exe -X utf8 campaign.py --start 2201800 --minutes 260 --rounds 240
```

**İlk dizi.** 00.28'de başlayan dizinin cihazdaki günlüğü `runs/auto/series-2201800-e080f60ed0f1/README.md`. Dizi özeti tur başına, alt klasörlerdeki README dosyaları dört kare başına güncellenir. İlk tohum 2201800, kod özeti d7003212eee3. İlk turda delik 29/32, boya 31/32, nokta ve temiz 32/32, ek kutu ve zemin sızıntısı sıfır. Önce dizinin günlüğünü ve probes.md sonuçlarını inceleyin. Tek karede yinelenen en sık hatayı yeni bir regresyon testiyle ele alın. Deneysel çift ışık sonuçlarını tek kare hedeflerini kapatmak için kullanmayın. Sonraki adımda JPEG ile beyaz dengesinin birbirini nasıl etkilediğini ve gerçek sahada aynı kare çiftinin elde edilip edilemeyeceğini ayrı değerlendirin.

### Yüksek hız ve sıkıştırma · 18 Aralık 2026

İlk beş ardışık turda ilk üç hataya yönelik tek değişkenli kontroller JPEG kaynaklı renk kaymalarını öne çıkardı. 2201801/011 ve 2201801/027 sahnelerinde 2 mm boya delik sanılmıştı. Koyu çekirdeğin renk bilgisinin güvenilmez olduğu küçük izler için önce yalnız sınır geçişi kullanıldı. Bu ilk deneme 180 mm/sn hızda 24 gerçek delikten yalnız 9'unu buldu ve devre dışı bırakıldı. Kullanılan sürüm dikey hareket bulanıklığını yatay ve dikey parlaklık değişimini karşılaştırarak tanır. Yumuşak kenarın hareketten kaynaklanması olasıysa boya kararı için ek renk kanıtı arar.

[Hız ve sert kenar deneyi](boundary_scan.py) için `.venv\Scripts\python.exe -X utf8 boundary_scan.py` çalıştırın. Aşağıdaki ölçümler 2 mm kusurlarda tek kare kararlarıdır. Her iki sütun aynı görüntüleri kullanır.

| Koşul | Önce doğru delik | Sonra doğru delik | Önce doğru boya | Sonra doğru boya |
|---|---:|---:|---:|---:|
| 7254, sert kenarlı boya | 21/24 | 23/24 | 23/24 | 23/24 |
| 7254, hız 180 mm/sn | 15/24 | 22/24 | 24/24 | 24/24 |
| 42751, sert boya ve 100 veya 180 mm/sn | 19/32 | 24/32 | 29/32 | 29/32 |

İlk iki satırda bazı sahneler ortak olduğu için bunları toplamayın. Son satırda bir boya hâlâ delik, bir delik boya sayıldı. İki boya ve yedi delik belirsiz kaldı. Tek RGB görüntüyle her durumda kesin ayrım yapılamıyor. Hareketin büyük ölçüde dikey olduğu varsayıldı.

**Yüksek hız turunun kaydı.** 58 otomatik test geçti. İlk deney dizisi kaynak kod değişince durdu. Yeni dizinin cihazdaki günlüğü `runs/auto/series-2201806-f16fada49dc1/README.md`, tarama sürümü `faeacbd7f38c`. Başlangıç komutu `.venv\Scripts\python.exe -X utf8 campaign.py --start 2201806 --minutes 250 --rounds 240`. Çalışan diziye ikinci kopya başlatmayın. Son tur günlüklerinden yeni tek kare hatalarını seçin. Özellikle hızlı kumaşta sert kenarlı siyah boyanın delik sayılmasını, hareket açısını ve odak kaymasını sınayın. Panel deneyi ayrı izlenmeli. Yeni kod eklendiğinde önceki dizi güvenli biçimde durur, güncel kodla yeni bir dizi başlatın.

### Gölge, zemin ve sıkıştırma · 18 Aralık 2026

Yarım kalan 240008 taraması 13. gruptan devam etti ve sekiz turluk ilk zor koşul dizisi tamamlandı. `--stress` profili hız, odak kayması, gamma, kamera dönüşü, ölü piksel, zemin tonu, boya kenarı, gürültü ve JPEG sıkıştırmasını birlikte değiştirir. Standart dizinin eşiklerine ve sahnelerine dokunulmadı. İki profil farklı klasörlere kaydedilir.

Gölge kadrajı baştan sona kestiğinde tek parça kumaş iki bölgeye ayrılıyor, içerideki kusurlar maskenin dışında kalıyordu. En az 1280 piksel genişlikte artık iki tarafı da kumaş olan dar ve kademeli gölge geçişlerini kontrol ediyoruz. Sert kenarlı boşlukları dışarıda tutuyoruz. Bu işlem tek ve kesintisiz bir kumaş şeridi varsayar. Büyük ve keskin gölgelerde eksik tarama hâlâ mümkün. Yüksek çözünürlükte dış sınır payı iki piksele çıkarıldı. 240008/010 karesinde JPEG, ölü pikselin komşularını da koyulaştırıyordu. Küçük iz için bitişik iki pikselin benzer düzeyde kararması aranıyor.

| Zor profil | Delik | Siyah boya | Nokta | Temiz | Ek kutu | Zemin pikseli | Kumaş kapsamı |
|---|---:|---:|---:|---:|---:|---:|---:|
| 240001 önce | 26/32 | 30/32 | 26/32 | 32/32 | 0 | 1.312 | %98,65 |
| 240001 sonra | 27/32 | 30/32 | 27/32 | 32/32 | 0 | 0 | %99,73 |
| 240008 önce | 31/32 | 32/32 | 28/32 | 31/32 | 2 | 520 | %99,85 |
| 240008 sonra | 31/32 | 32/32 | 28/32 | 32/32 | 0 | 0 | %99,74 |
| 823551 yeni kontrol | 24/32 | 29/32 | 26/32 | 32/32 | 0 | 0 | %99,73 |

Zemin sayısı tüm karelerin maskesinde yanlışlıkla içeri alınan piksellerin toplamıdır. 36 karelik ayrı kenar testinde 72/72 nokta bulundu, ek kutu ve zemin pikseli sıfır kaldı. Kenardaki güvenlik payı yüzünden kapsama %99,84'ten %99,67'ye indi. Yeni zor grupta yedi delik belirsiz kaldı ve biri boya sayıldı. Gerçek kamera üzerinde doğrulama yapılmadı.

```powershell
# simulation klasöründe
.\.venv\Scripts\python.exe -X utf8 auto_scan.py --stress --seed 240001
.\.venv\Scripts\python.exe -X utf8 auto_scan.py --stress --seed 240008
.\.venv\Scripts\python.exe -X utf8 auto_scan.py --stress --seed 823551
.\.venv\Scripts\python.exe -X utf8 investigate.py runs/auto/823551-32-stress55aea95be60d --limit 4
.\.venv\Scripts\python.exe -X utf8 campaign.py --start 2201806 --rounds 3
```

## Başlatma

Depoyu ilk kez alıyorsanız yetkili GitHub hesabıyla aşağıdaki komutları çalıştırın. Mevcut kopyada yeni klon oluşturmayın. Önce `git status -sb` ile yerel değişikliklere ve açık dala bakın.

```powershell
git clone --branch codex/youthx-digital-twin https://github.com/VastSea0/youthx-gemstone.git
Set-Location youthx-gemstone
```

Aşağıdaki yollar depo köküne göredir. İlk kurulumda Python ve pip, Git, Node.js, npm ve internet gerekir. Test edilen ortamda Node 24.19, Python 3.12.16 ve Windows 11 Pro kullanıldı. Kurulum betiği sistem Python'uyla yerel uv aracını kurar, Python 3.12 ortamını hazırlar, sabitlenmiş Python ve npm paketlerini yükler, donanımı kaydeder, dosya özetlerini doğrular, modeli dener, arayüzü derler ve testleri çalıştırır.

| İşlem | Windows Gezgini | PowerShell |
|---|---|---|
| İlk kurulum | [01-Kurulum.bat](01-Kurulum.bat) | `.\simulation\setup.ps1` |
| Normal kullanım | [02-YouthX-Simulasyon.bat](02-YouthX-Simulasyon.bat) | `.\simulation\start.ps1` |
| Arayüzü yeniden derleme ve test | [03-Testleri-Calistir.bat](03-Testleri-Calistir.bat) | `.\simulation\test.ps1` |
| Kapatma | [04-Sistemi-Durdur.bat](04-Sistemi-Durdur.bat) | `.\simulation\stop.ps1` |

Kurulu Victus'ta **02** ile başlayın. Tarayıcı otomatik açılmazsa konsolda yazan `http://127.0.0.1:<port>` adresini kullanın. Port her başlangıçta değişebilir. Tek sunucu ve tek etkin sekme kullanın. Aynı sunucuya bağlı iki sekme aynı fizik saatini ilerletir.

- İlk kurulumdan sonra normal çalışma çevrimdışıdır. Docker, WSL, GTK, SSH veya fiziksel cihaz gerekmez. PDF üretimi Microsoft Edge, arayüz testi Google Chrome kullanır.
- PowerShell betiği yürütme ilkesi nedeniyle başlamazsa BAT dosyasını kullanın. Sistem genelinde ilke değiştirmeyin.
- Görüntü alanı boşsa tarayıcıdaki WebGL2 desteğini, eski arayüz görünüyorsa yeniden derlemeyi kontrol edin. Sunucu `dist/` içeriğini sunar.
- SHA-256 hatasında [verify.py](verify.py) ve [SHA256SUMS](../artifacts/SHA256SUMS) ile dosyayı kontrol edin. Doğrulayıcı Windows satır sonlarını bazı metinlerde bellekte normalleştirir. İkili ONNX dosyasını olduğu gibi denetler. Beklenen özeti yeni dosyaya uydurmayın.

## İlk oturum

Başlangıçta manuel hareket, 1 cm/sn hedef hız, durgun kumaş, Native zamanlama ve Tam yüzey seçilidir. Normal açılışta Maksimum profil, düşük donanım profilinde 320 px kullanılır. Dengeli profil 640 × 360, Maksimum 1920 × 1080 üretir. Üretim hattı her ikisini de 320 × 180 önizlemeye indirir.

| İş | Nasıl yapılır? | Neye bakılır? |
|---|---|---|
| Kumaşı hareket ettirme | Space ile başlatın veya bırakın. W/S ileri ve geri, A/D yana, Shift hızlı çekiş. Kumaşı fareyle sürükleyebilirsiniz. | İlerleme mesafesi, sarım açısı ve hız |
| Kareyi inceleme | P ile duraklatın, F ile tek fizik adımı ilerleyin, R ile sıfırlayın. | Canlı kare ve karar karesinin zamanı |
| Kusur yerleştirme | Tür ve çap seçip kumaşa çift tıklayın. **+ Kusur ekle** boş yer bulur. Kamera görüntüsüne tek tıklayarak da konumu seçebilirsiniz. | Tam yüzeyde yeşil kumaş sınırı, sarı küçük iz, kırmızı delik, mavi boya, mor belirsiz iz |
| Optiği değiştirme | Kamera yüksekliğini ve netlik mesafesini ayrı ayarlayın. LED, gölge ve alt ışığı sırayla değiştirin. | Ölçek, bulanıklık, netlik, karar ve skorlar |
| Karşılaştırma | Algoritmalar sekmesini açın. Aynı karede Original ve Guard sonuçlarını inceleyin. | Sınıf, durdurma ve uyarı gerekçesi |
| Deneyi saklama | Dışa aktar ile ayarları kaydedin. Zaman içindeki kareler için Kaydet ile kayıt başlatıp bitirin. | Kayıtlar sekmesinde kareyi seçin ve eşikleri değiştirerek yeniden analiz edin. |

[50 hazır senaryo](scenarios.js) var. **15 ve 16** sabit lens tozunu hareketli kumaş izinden ayırmak, **21** tekrar geçişi, **22–24** bağlantı, donma ve analiz kesintilerini, **33** sekiz noktayı, **43** iki karar arasında kaçan kusuru, **50** birleşik arızaları incelemek için iyi başlangıçlardır. Bazı senaryolar yaklaşık koşul üretir. Örneğin 48, hatalı referansı beyaz dengesi değişimiyle temsil eder.

## Teknik devir

### Projenin geçmişi ve kapsamı

| Kayıt | Anlamı |
|---|---|
| [6707320](https://github.com/VastSea0/youthx-gemstone/commit/670732080dde124e25cf6ec258813e75d58390cc) | Kaynak dal `codex/color-v2-review` için devralınan Color v2 sürümü |
| [4117f5e](https://github.com/VastSea0/youthx-gemstone/commit/4117f5e1eef558cb79c9f2e7b19176f212aaa4bc) | Tekil kusur takibi ve gecikmeli kare kaydı. Tekrar benchmarklarının kaydettiği kod sürümü |
| [84f97bc](https://github.com/VastSea0/youthx-gemstone/commit/84f97bc413687cbfd3629ce521e77ba73b029331) | Windows sürümü, ekran görüntüleri ve Türkçe belgelerin ilk teslimi |

**Çalışma dalı** `codex/youthx-digital-twin`. Güncel kimliği `git rev-parse HEAD` ile alın. İlk teslimde ağırlıklar, eğitim verisi ve üretim algoritmaları değiştirilmedi. Laboratuvar çalışmaları için gerçek karta kurulum yapmayın, modeli yeniden eğitmeyin ve özel verileri dış servislere taşımayın. Deneysel eşikler otomatik olarak üretime aktarılmaz.

Fiziksel sistem iki makaralı, manuel çekilen masaüstü prototiptir. Hedef tek kumaş, boyasız ham krem süpremdir. Üretimde HQ kamera arızası sonrası MacBook kamerası kullanılmıştır. Buradaki Webcam profili bu geçmiş akışı yaklaşık temsil eder. Gerçek bilgisayar kamerası yalnız kullanıcı açarsa devreye girer. Motor, ileride denenmesi için modellenmiştir ve cihaza komut göndermez.

### Kodda nereden başlanır?

| Değiştirmek istediğiniz şey | Okunacak dosyalar | Dikkat edilecek nokta |
|---|---|---|
| Parametreler, kısayollar, senaryolar | [controls.js](controls.js), [main.js](main.js), [scenarios.js](scenarios.js) | Bir kontrolün hem başlangıç değerini hem ilgili hesapta kullanımını kontrol edin. |
| 3B model ve fare etkileşimi | [rig.js](rig.js), [style.css](style.css), [index.html](index.html) | Three.js görünümü operatör içindir. Ağ, ekran görüntüsünü girdi olarak kullanmaz. |
| Taşıma, sarkma, fren, sıcaklık | [physics.py](physics.py) · `Machine.advance` | 1/120 sn sabit adım. Arayüz cm/sn, mekanik durum mm ve mm/sn, makara açısı radyan. |
| Süprem, kusur, ışık ve kamera | [optics.py](optics.py) · `geometry`, `render` | Kusur malzemeye, lens tozu sensöre bağlıdır. Geri çekişte aynı kimlik korunur. |
| Canlı akış, kayıt ve API | [server.py](server.py) · `Lab.tick`, `Lab.process`, `replay` | Canlı kare ile geçmişte yakalanan karar karesini karıştırmayın. |
| Model ve üretim kararları | [production.py](production.py) · `detector`, `predict`, `_Once` | Ağı bir kez çalıştırın. Aynı çıktıyı iki karar yolu arasında paylaşın. |
| Deneysel adaylar | [analysis_lab.py](analysis_lab.py) | Black Hat, yerel ortalama ve Gauss farkı koyu bölgeler arar. Aday sayısı model olasılığı değildir. |
| Ölçüm ve hata arama | [evaluation.py](evaluation.py), [bench.py](bench.py) | Etiketleri yalnız sonuç çıktıktan sonra kullanın. Tek kare ve fiziksel kusur sayımlarını ayırın. |
| Kayıt, kalibrasyon ve rapor arayüzü | [extras.js](extras.js), [meta.py](meta.py) | Rapor kimliği, Git sürümü, model özeti ve donanım bilgilerini birlikte saklayın. |

### Tam yüzey taraması

**Kamera ve lens → Eni sığdır** düğmesi kumaş enini, yanal kaymayı, kamera dönüşünü ve odak uzaklığını kullanarak yükseklik ve netliği ayarlar. 150 mm kumaş için varsayılan yükseklik 150 mm, görüş yaklaşık 157 mm. Görüntünün sağ veya sol kenarında kumaş devam ediyorsa uyarı görünür. Yüksek hız, kare kaybı ve kayma nedeniyle rulonun tamamının tarandığı garanti edilemez. Gösterilen yüzde, görüntüdeki kumaş payıdır.

[Tarayıcı](surface_scan.py) yalnızca kaynak piksellerini ve mm/px ölçeğini alır. Aydınlık kumaşın dış konturunu doldurur, iç delikleri korur ve zemine komşu bir piksellik şeridi, 1280 piksel ve üzeri genişlikte ise iki piksellik şeridi dışlar. Yerel aydınlık düzeyine göre koyu bölgeleri kaynak çözünürlükte arar. Koyu çekirdekte kumaşın sıcak tonunun korunması boya, nötr çekirdek ve ölçülebilen kumaş tonu delik lehine kanıttır. Renk bilgisi yetersizse belirsiz iz verebilir. Levhaya açılan yırtıklar, koyu kumaşlar, parlak zemin, yoğun gölge ve değişen beyaz dengesi yanıltabilir. Bir iz bulunursa veya kumaş seçilemezse otomatik fren açık motor modunda duruş istenir.

**Algoritmalar** sekmesinde izlerin ölçüsü, konumu ve karar gerekçesi bulunur. Küçük, koyu ve yuvarlak bölgeler 3,35 mm sınırına kadar ayrıca nokta adayı olarak sayılabilir. Bu nedenle küçük bir boya kutusu iki ölçümde de bulunabilir. ONNX skorları ve tekil üretim takibi sabit ROI karşılaştırmasına aittir. [Ölçümler ve sınırlar](FAILURE_ANALYSIS.md#tam-yüzey-karşılaştırması) bölümünde eski ve yeni sonuçlar yer alır.

### Bir kare modelden nasıl geçer?

1. `Machine.advance(dt, p)` konumu, hızı, yanal kaymayı, makara yarıçaplarını ve sanal zamanı verir. Kusur kaydında `id`, `kind`, `x`, `y` ve `size` bulunur. Boyuna konum, gerilme öncesi yaklaşık `state.x - defect.x` kadardır.
2. `optics.render(p, defects, x, lateral, v, t, seed)` bir BGR uint8 görüntüsü ve ayrı bir geometrik etiket listesi döndürür. Delik alttaki zemini açar. Boya pigmenti örgü üzerinde kalır. CPU üzerindeki bu hesap, 3B sahneden bağımsızdır.
3. Adaptör görüntüyü OpenCV `INTER_AREA` ile 320 × 180'e küçültür ve RGB'ye çevirir. [operator-roi.json](../artifacts/operator-roi.json) değerleri `[58, 8, 160, 164]` biçiminde sol, üst, en ve boydur. Bunlar önizleme pikselidir. 1080p kaynakta karşılığı `[348, 48, 960, 984]` olur.
4. [operator.py](../youthx-gemstone/takimlar/youthx/src/youthx/operator.py) içindeki `CheckedFrame` oluşturulur. Gerçek sağlam kumaş ve boş zemin referansları depoda olmadığı için yüzey `fabric` kabul edilir. Ön kontrol başarısızsa sonuçta skor dizisi boştur. Bu kareyi sağlam saymayın.
5. [PairDetector.predict](../youthx-gemstone/takimlar/youthx/src/youthx/pair.py) ROI'yi Pillow bicubic ile 196 × 196'ya indirir. Ağın girdisi float32 NCHW, çıktı haritası 14 × 14 × 4'tür. Kanal sırası delik, koyu sprey, renkli iz ve yabancı nesnedir. `patch_scores` her kanalın en yüksek iki logitinin ortalamasına sigmoid uygular.
6. [PairReview](../youthx-gemstone/takimlar/youthx/src/youthx/pair_review.py) belirsizlik, gölge, yabancı nesne ve yakın konumda sınıf değişimini inceler. [black_spots.py](../youthx-gemstone/takimlar/youthx/src/youthx/black_spots.py) 196 × 196 aşamasından önce önizleme ROI'sinde çalışır. En az 2 × 2 çekirdek, 5 piksel alan ve 3 piksel açıklık koşulları küçük izleri etkiler. En fazla altı aday döner.
7. Değerlendirme, model kutularını kaynak piksel koordinatlarına geri taşır ve görünür etiketlerle eşleştirir. `truth`, kusur türü, fiziksel konum veya tohum karar mekanizmasına geçirilmez.

**Model kimliği** · [pair-int8.onnx](../artifacts/color-v2/pair-int8.onnx) · [pair.json](../artifacts/color-v2/pair.json) · [eğitim ve değerlendirme notları](../youthx-gemstone/takimlar/youthx/training/PAIR.md)

```text
SHA-256  51ab05a717ddcf865dacfa384025186b07e7dafe45f610b8059019c1d461a517
```

Varsayılan delik eşiği 0,425 ve boya eşiği 0,500. Üretim kodundaki yabancı nesne eşiği 0,550 ve belirsizlik marjı 0,120. Arayüz delik ve boya eşiklerini istek bazında değiştirir. Deneysel alan, yarıçap ve kontrast ayarları üretimdeki siyah nokta kurallarını değiştirmez.

| Mod | Operatörün aldığı sonuç |
|---|---|
| Tam yüzey | Varsayılan deneysel maske ve kaynak çözünürlükte aday taraması |
| Original | Temel Color v2 kararı |
| Shadow | Temel karar ve ayrı Guard önerisi. Durdurma ve kusur kutuları temel karardan gelir. |
| Guard | İnceleme gerekçesi sınıfı geri çekebilir. Önceden bulunan kusur için DURDUR uyarısı korunabilir. |
| Experimental | Deneysel aday kutuları ve aday varsa durdurma. Üretim skorları karşılaştırma için yine hesaplanır. |

![Aynı karede Original ve Guard kararlarının karşılaştırılması](screens/analiz.png)

## Üç hatayı yeniden üretme

Aşağıdaki PowerShell örneğini kurulumdan sonra **depo kökünde** çalıştırın. Rapor klasörlerine, tarayıcıya veya Gemstone donanımına ihtiyaç duymaz. `sample` sıfırdan, rapordaki sahne numarası birden başlar. Üç örnek aynı 100 sahnelik `hole-vs-paint` taramasından gelir.

```powershell
Push-Location simulation
@'
from bench import sample
from optics import render
from production import predict

for number in (26, 55, 69):
    case = sample(number - 1, 42, "hole-vs-paint")
    image, truth = render(case["p"], case["defects"], 0, 0, case["v"], 0, case["seed"])
    result = predict(image, case["p"])
    print(number, truth[0]["kind"], result["original"], result["guard"])
'@ | .\.venv\Scripts\python.exe -X utf8 -
Pop-Location
```

| Sahne | Fiziksel koşul | Original | Guard |
|---|---|---|---|
| 26 | 4 mm siyah boya, 150 mm yükseklik, bağıl ışık 1, hız 50 mm/sn | Delik | Delik |
| 55 | 15 mm delik, 150 mm yükseklik, ışık 0,45, hız 50 mm/sn | Delik | DURDUR · Olası nesne |
| 69 | 10 mm delik, 200 mm yükseklik, ışık 0,75, hız 50 mm/sn | Delik | DURDUR · Olası nesne |

Bu sonuçlar mevcut sürümde yeniden üretildi. 26. sahne bir sınıf karışıklığıdır. Diğer ikisinde durdurma korunmuş, doğru sınıf bilgisi kaybolmuştur. Yeni bir yöntem geliştirirken bu üç örneği tanılama için kullanın. Önerinin başarısını farklı tohumlarla ölçün.

## Toplu deneyler

Sunucuyu başlatmadan depo kökünden çalıştırabilirsiniz. `benchmark.ps1` karma taramayı başlatır. `hunt.ps1` hedef seçer. Her biri kendi rapor klasörünü oluşturur.

```powershell
.\simulation\benchmark.ps1 -Scenarios 100 -Seed 42
.\simulation\hunt.ps1 -Target spot -Scenarios 100 -Seed 42
.\simulation\hunt.ps1 -Target spot-hd -Scenarios 100 -Seed 42
.\simulation\hunt.ps1 -Target hole-vs-paint -Scenarios 100 -Seed 42
.\simulation\hunt.ps1 -Target dust -Scenarios 30 -Seed 57
.\simulation\hunt.ps1 -Target shadow -Scenarios 30 -Seed 57
.\simulation\hunt.ps1 -Target optimize -Scenarios 30 -Seed 57
```

- **mixed** çeşitli görüntü koşullarını tarar. **spot** 960 px ve **spot-hd** 1920 px genişlikte beş yükseklik ile on çapı döngüsel dener. **hole-vs-paint** tek delik ve tek boya sahnelerini sırayla üretir.
- **dust** ve **shadow** sağlam yüzeyde yanlış alarm arar. Etkiyi ölçmek için aynı sahneyi yalnız ilgili parametre kapalıyken de çalıştırın.
- **optimize** üç yöntem, üç kontrast eşiği ve iki minimum alan değerinden oluşan 18 kombinasyonu dener. Maliyet `5 × kaçırılan + fazla kutu`. Kalibrasyon ve test için tek ve çift tohumlar ayrılır. Otomatik üretim güncellemesi yapılmaz.
- 1–10.000 sahne desteklenir. Önce 100 örnekle deneyin. Bütün hedeflerde aynı tohum dizisini kullanmak, taramaları bağımsız saha örnekleri haline getirmez.

![Failure Hunter sonuç ekranı](screens/arama.png)

### Raporu doğru okuma

Her koşu `simulation/runs/<kimlik>/` altında `report.json`, `report.csv`, `report.html` ve Edge kullanılabiliyorsa `report.pdf` üretir. İlk altı hata için işaretli PNG ile `raw-` önekli kaynak görüntü kaydedilebilir. Ağın kararını yalnızca ham görüntü üstünde tekrar deneyin. İşaretli görüntüdeki kutular giriş piksellerini değiştirir.

| JSON alanı | Anlamı |
|---|---|
| `meta`, `seed`, `target`, `n` | Kod ve model kimliği, ortam ve deney tanımı |
| `production.original`, `production.guard` | Gerçek sınıfa göre kare kararlarının sayıları. Kararsızlıkları doğru sınıfa eklemeyin. |
| `surface`, `surfaceMsP50P95` | Tam yüzey eşleşmeleri ve tarama süresi. `bySize` sırasıyla Original ve Tam yüzey eşleşme sayılarını verir. |
| `production.spots` | Üretim siyah nokta adaylarının kutu eşleşmeleri |
| `production.onnxCalls`, `production.onnxP50P95ms` | Gerçek ağ çağrısı sayısı ve yalnız ONNX çağrılarının süreleri |
| `summary`, `systemRecall`, `comparison` | Deneysel aday performansı. `summary` ve `systemRecall` Black Hat içindir. Bunları Color v2 sınıflandırma başarısı diye aktarmayın. |
| `rows[i]` | Sahne parametreleri, hız, kusurlar, görünür kutular, model sonucu ve hata gerekçesi |

Kutu eşleştirmesi bire birdir. IoU en az 0,25 olduğunda veya iki kutunun en büyük boyutu en fazla 2 mm ve merkez uzaklığı en fazla 0,4 mm olduğunda eşleşme kabul edilir. Küçük izlerde bu tolerans sonucu etkileyebilir. Canlı `Track` aynı kimliği yeniden geçişte tek fiziksel kusur sayar. Sınıflı toplam delik ve boyayı kapsar. Toplu deneyler her sahnede Guard geçmişini sıfırlar.

### 17 Aralık 2026 ölçümleri

Üç tarama aynı tohumlarla tekrarlandı. Toplam **300 farklı sahne** var. Her turda 268 gerçek ONNX çağrısı çalıştı. Ön kontroller 32 kareyi durdurdu. Aşağıdaki süreler HP Victus üzerindeki ikinci turun sonuçlarıdır. İlk tur ve daha ayrıntılı koşullar [hata analizinde](FAILURE_ANALYSIS.md) yer alır.

| 100 sahnelik tarama | Çözünürlük | ONNX çağrısı | ONNX P50 / P95 | Rapor yazımı hariç |
|---|---|---:|---:|---:|
| Karma | 640 × 360 | 85 | 19,30 / 20,70 ms | 8,47 sn |
| Siyah nokta | 960 × 540 | 100 | 18,63 / 20,28 ms | 10,69 sn |
| Delik ve boya | 1920 × 1080 | 83 | 18,90 / 20,37 ms | 23,89 sn |

**Delik ve boya.** Original 50 deliğin 39'unu ve 50 boyanın 14'ünü doğru sınıflandırdı. Guard'da sayılar 37 ve 14 oldu. 28 siyah boyanın 19'u Original, 18'i Guard tarafından delik olarak etiketlendi. Ters yönde hata bu taramada görülmedi. Karma deneydeki 29 sağlam karede iki mod da 25 sağlam ve dört inceleme uyarısı verdi. İki mod arasında daha düşük yanlış alarm oranı gösterilemedi.

**Siyah noktalar.** 100 fiziksel izden 84'ü ROI ile kesişti. Aday eşleşmesi fiziksel izlerde 23/100, ROI ile kesişenlerde 23/84 oldu. 0,1–0,75 mm grubunda 0/52, 1 mm'de 2/8, 1,5 mm'de 5/8, 2 ve 3 mm'de ayrı ayrı 8/8 bulundu. Bu deneyde 6 mm tahmini lens, 5 ms pozlama, 10 mm/sn hareket ve her yükseklikte yeniden netleme kullanıldı. 2 mm, bu koşullarda tüm tekrarların geçtiği en küçük denenmiş çaptır.

**Yükseklik ve ışık.** Delik ve boya taramasında Original için 130 mm grubunda 13/20, bağıl ışık 1,25 grubunda 15/20 doğru sınıf elde edildi. Işık 1,55 olduğunda sonuç 1/20'ye düştü. Başka özellikler de değiştiği için iki iyi görünen ayarı birlikte optimum kabul etmeyin.

## Zamanlama ve kayıt

**Native** modunda süreler bilgisayarda ölçülür. **Gemstone** modunda [physics.py](physics.py) kamera yakalama, aktarım, kuyruk, ön işlem, çıkarım, son işlem ve gösterim zamanlarını simüle eder. Tek bir ekran güncellemesine birden fazla olay sığarsa son tamamlanan karar gösterilir. Simüle edilmiş olay sayısı fiilen çalışmış ONNX sayısından farklı olabilir.

Önceki prototipte aktarılan yaklaşık 26–30 FPS ve 1,5 sn karar aralığı başlangıç referansıdır. 1 cm/sn hızda iki karar arası yaklaşık 15 mm, 12 cm/sn hızda 180 mm'dir. 130 mm yükseklik, 6,287 mm sensör eni ve 6 mm lens varsayımında boyuna görüş yaklaşık 76,6 mm'dir. Yüksek hızda görünür bir kusur iki karar arasında tamamen geçebilir. **43 numaralı senaryo** bu olayı 2 sn karar aralığıyla dener.

120 sanal saniyede nominal yükte 80 olay ve 76,5 °C, iki kat yükte 42 olay ve 90,2 °C hesaplandı. Bu sıcaklıklar gerçek Gemstone ölçümü değildir.

- Sunucu aynı kaynaktan JSON istekleri alır. `/tick` saati ilerletir, `/meta` oturumları listeler, `/replay` kayıtlı kareyi açar, `/media` seçilmiş dosya karesini analiz eder, `/bench` taramayı çalıştırır. Kod [server.py](server.py) içindedir.
- Oturumlar `runs/S…/` altında `meta.json`, zaman damgalı PNG ve JSON çiftleriyle tutulur. Gecikmeli sonuçlarda `analysisSource` ayrı `analysis/` görüntüsünü gösterebilir. Canlı önizleme JPEG, kayıt PNG'dir.
- `.\simulation\replay.ps1 -Session S…` komutunda gerçek klasör adını kullanın. Açık sunucuda Kayıtlar sekmesini tercih edin. Yeniden analiz temiz bir Guard geçmişiyle başlar. Bir kareden zamansal uyarıların tamamı yeniden üretilemez.
- Ayar JSON'u oturum geçmişini taşımaz. `runs/`, `.venv/`, `node_modules/`, `dist/` ve yerel donanım çıktısı Git dışında kalır. **Yeni klonda eski oturumlar bulunmaz.** Tekrar üretim için hedef, tohum, sahne sırası, model özeti ve Git sürümünü kaydedin.

## Testler

```powershell
# Depo kökünde
.\simulation\03-Testleri-Calistir.bat
Push-Location simulation
.\.venv\Scripts\python.exe -X utf8 verify.py
.\.venv\Scripts\python.exe -X utf8 ui_check.py
Pop-Location
```

| Test grubu | İlk teslimdeki sonuç |
|---|---|
| [Optik](test_optics.py) | 10/10 |
| [Mekanik ve zamanlama](test_physics.py) | 9/9 |
| [Üretim adaptörü](test_production.py) | 5/5. Altı görüntüde üç modun skorları, harita, kutular, adaylar ve kararlar doğrudan üretim çağrısıyla karşılaştırıldı. |
| [Kayıt ve ölçüm](test_sessions.py) | 5/5 |
| [Tarayıcı akışı](ui_check.py) | Chrome ve Playwright ile 1366 × 768 ve 1920 × 1080 geçti. Test ekran görüntülerini yeniler. |
| [Mevcut üretim testleri](../youthx-gemstone/takimlar/youthx/tests/) | Windows'ta 42/51. Sekiz hata, bir başarısız beklenti. Komut ve tanılama [test raporunda](TEST_REPORT.md). |

Üretim testlerinde Windows saat çözünürlüğü, POSIX soket ve C derleyici beklentileri, açık geçici dosya üzerinde yeniden adlandırma sorunları görüldü. Tanılama için farklı saatle alınan 47/51 sonucu başlangıç ölçümünün yerine geçmez. Test beklentilerini gevşetmeyin. Bir model hatasını doğru kaydeden simülasyon testi geçebilir.

## Sonraki işler

Aşağıdaki sıra mevcut bulgulara dayanan geliştirme önerisidir. Ayrıntılı [sınırlar](LIMITATIONS.md), [kalibrasyon akışı](CALIBRATION.md) ve [uygulama durumu](IMPLEMENTATION_STATUS.md) birlikte okunmalıdır.

| Öncelik | Deney | Başarıyı nasıl değerlendirmeli? |
|---|---|---|
| 1 | Yüksek çözünürlük karşılaştırmasını gerçek, etiketli kamera PNG’leriyle tekrarlayın. | Çap ve yükseklik bazında eşleşme, sağlam kare başına yanlış alarm ve P95 işlem süresi. Üretim ayarını koruyun. |
| 2 | Aynı delik ve boya örneğini, konumu ve tohumu sabit tutarak alt ışık açık ve kapalı çekin. | Siyah boya → delik hatası azalırken kaç gerçek delik ve durdurma kayboluyor? Eşlenmiş iki görüntüyü tek fiziksel örnek sayın. |
| 3 | Lens tozu ve kumaş izini ileri, duruş ve geri çekiş dizilerinde izleyin. | Gerçek görüntü hareketinden yararlanın. Simülatörün gerçek hızını algoritmaya vermeyin. Durgun kumaşta belirsizliği ayrıca ölçün. |
| 4 | Gemstone modunda gecikme ve hız taraması yapın. | Kameraya hiç girmeyen, ROI dışında kalan ve karar aralığında kaçan kusurları ayırın. Olay sayısını gerçek çıkarım sayısıyla karşılaştırın. |
| 5 | Kart geri geldiğinde cetvel, temiz kumaş, boş zemin, delik, boya ve nokta örnekleri toplayın. | Ölçülen görüş, ton, doku, netlik, gecikme ve sıcaklıkları sentetik dağılımla karşılaştırın. Gerçek test verisini kalibrasyondan ayrı tutun. |

**Bilinen açıklar.** Prototip fotoğrafı elde olmadığından 600 × 300 mm taban, 150 mm kumaş eni, 150 mm kamera yüksekliği ve 50 × 200 mm makara tahmindir. Kumaşın lif bileşimi ve iplik numarası bilinmiyor. Mekanik model tek modlu sarkma yaklaşımı kullanıyor. Tam katlanma ve öz temas, fiziksel Bayer/ISP zinciri, ölçülmüş LED dağılımı, tüm zamansal hata kategorileri, gelişmiş doku yöntemleri ve üretim eşikleri için kapsamlı optimizasyon tamamlanmadı. Arayüz JavaScript ve HTTP kullanıyor. CPU üzerindeki ONNX ile GPU arasında doğruluk karşılaştırması yapılmadı.

## Claude ile devam

Aşağıdaki metni yetkili yerel çalışma kopyasına erişen Claude oturumuna başlangıç talimatı olarak verebilirsiniz.

```text
YouthX Digital Twin projesini devral. Türkçe çalış. Önce git status -sb ve
git log -5 --oneline ile açık dalı ve kullanıcı değişikliklerini doğrula.
Beklenen dal codex/youthx-digital-twin. Kök README.md, simulation/README.md,
LIMITATIONS.md, FAILURE_ANALYSIS.md ve TEST_REPORT.md dosyalarını oku.

Hedef Windows'ta ham krem süprem üzerinde gerçek Color v2 INT8 modelinin
hatalarını yeniden üretmek. Üretim PairDetector, PairReview ve black_spots
kodunu doğrudan kullan. Ağırlıkları, veri setini, kartı ve üretim
varsayılanlarını değiştirme. Eğitim, force push veya otomatik merge yapma.
Özel kodu, kayıtları ve görüntüleri dış servislere yükleme.

İlk olarak modeli doğrula, simülasyon testlerini çalıştır, README'deki
26, 55 ve 69 numaralı sahneleri tekrar üret. Fark varsa önce sürüm, girdi,
ön işleme, ROI ve tohumları karşılaştır. Kullanıcının yeni hedefi varsa
onu önceliklendir. Aksi halde ilk öneri, 320 × 180 önizlemede kaçan
küçük siyah noktalar için yüksek çözünürlüklü deneysel aday karşılaştırması.

Her yönteme aynı görüntüleri ver. Etiket ve kusur konumlarını yalnız
değerlendirmede kullan. Aynı fiziksel kusuru bir kez say. Ayar seçimini
ayrı kalibrasyon tohumlarıyla yap. Bağımsız testte yanlış alarm, kaçırma,
kararsızlık ve işlem süresini birlikte raporla. Ölçülen PC performansını,
tahmini kart zamanlamasını ve saha sonuçlarını ayrı tut. Çalıştırmadığın
testleri yaz, açık sorunları saklama ve belgeleri güncelle.
```

[Operatör kılavuzu](USER_GUIDE_TR.md) · [Mimari](ARCHITECTURE.md) · [Geliştirme](DEVELOPMENT.md) · [Donanım](HARDWARE_PROFILE.md) · [Üretim inceleme kuralları](../youthx-gemstone/takimlar/youthx/REVIEW.md) · [Ana README](../README.md)
