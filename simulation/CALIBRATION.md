# Süprem ve kamera kalibrasyonu

Bu laboratuvarın ölçüm tabanı henüz yok. Bir testin başarılı olması fiziksel doğrulama sayılmaz. Her kayıtla birlikte ölçüm tarihi, birim, cihaz kimliği, yöntem ve belirsizliği ayrı bir deney günlüğüne yazın. Üretim profilini değiştirmeyin.

| Durum | Anlamı | İlk kurulumdaki örnek |
|---|---|---|
| MEASURED | Gerçek düzenekte kaydedilmiş nicelik | Henüz yok |
| ESTIMATED | Başlangıç kabulü | 130 mm yükseklik, 6 mm lens, 150 mm kumaş, 0,60 mm sütun aralığı |
| SIMULATED | Hesaplanan değer | Görüş alanı, örtülme, bulanıklık ve hareket |
| UNKNOWN | Belge veya ölçüm eksik | Takılı lens, iplik numarası, lif karışımı, geçirgenlik, gerçek LED tayfı |

[Resmî Raspberry Pi teknik tablosu](https://www.raspberrypi.com/documentation/accessories/camera.html) IMX477 için 4056 × 3040 aktif piksel, 1,55 µm adım ve 6,287 × 4,712 mm etkin alan bildirir. Bunlar nominal verilerdir. Görüntü hattı 16:9 merkez kırpma ve yatayda tam sensör kullanımı varsayar. Gerçek sürücü, mod, kırpma ve yeniden örnekleme görüşü değiştirebilir. Genel webcam için de aynı ölçek kontrolünü tekrarlayın.

## Ölçüm sırası

1. Kumaşı gerip cetveli kumaş düzlemine yerleştirin. Lens odağı, pozlama, kazanç ve beyaz dengesini sabitleyin. Kamera eksenini kumaşa dik tutun. Eksen kaçıklığı ve eğim varsa bunları not edin. Modeldeki açı yalnızca görüntü düzlemi içinde dönmedir.
2. Görüntü merkezinde bilinen iki çizgi arasındaki milimetreyi piksel farkına bölün. Aynı işlemi kenarlarda ve iki yönde tekrarlayın. Yatay görüş, merkezdeki mm/px ile kaynak genişliğinin çarpımıdır. Yaklaşık odak uzunluğu için sensör genişliğini çalışma mesafesiyle çarpıp yatay görüşe bölün. Lens üzerindeki gerçek işareti ayrıca kaydedin. Hesaptan bulunan değer etkin odaktır.
3. 115, 130, 150, 175 ve 200 mm için bu işlemi tekrarlayın. Kareli hedefte merkezden kenara göreli ölçek farkına bakın. Radyal terim yaklaşık olarak 1 + k r² kullanır. Yatay kenarın ortasında r = 1 olur. Kare çevresinde artık hatayı kaydedin. Asimetrik bozulmayı tek katsayıya zorlamayın.
4. ROI sınırlarını kaynak pikselleriyle ölçün. Ortalanmış yüzde kırpma uymuyorsa farklılıkları raporlayın. Küçültülmüş görüntüdeki kutuları kaynak koordinatlarına dönüştürmeden karşılaştırmayın.
5. Aynı topun temiz bölgelerinde 10 mm boyunca sütun sayısını ölçün. 10'u bu sayıya bölerek ilmek adımını bulun. [Ön yüzde V biçimli bacaklar, arka yüzde yarım daireler](https://repository.lib.ncsu.edu/bitstreams/68542e33-cd8c-4c25-aa60-d75f8622860e/download#page=41) aranır. Modelde sıra adımı sütun adımının %80'i, yüzey ise periyodik bir yükseklik dokusudur. İplik çapı katsayısını büyütmek boşlukları azaltır. Gerçek fotoğraftaki kusurları temiz referansa katmayın.
6. Sabit karelerde ortamı ve her LED'i ayrı ölçün. Sağlam kumaş, açık delik, koyu boya ve ölçülmüş siyah noktaları aynı konumda alt ışık açık ve kapalı kaydedin. Histogram, kanal ortalamaları, standart sapma ve Laplasyen varyansını eşit çözünürlükte aynı ROI ile karşılaştırın. Ardışık iki sabit karenin farkının standart sapmasını √2'ye bölerek bağımsız gürültü düzeyini tahmin edin. Örgü frekansını satır ve sütun kesitlerinin Fourier tepesinden kontrol edin.
7. Kare yakalama, aktarım, ön işleme, çıkarım, son işlem ve ekran zamanlarını aynı monoton saat ile kaydedin. Isınmanın başı ve kararlı sıcaklıktaki medyan ve p95 değerlerini ayırın. Sanal zamanlama girdilerini bu sonuçlarla güncelleyin.
8. Ayarları sabitledikten sonra başka kusurlarla ve başka top bölgeleriyle doğrulama yapın. Aynı fiziksel kusurun farklı karelerini tek olay olarak etiketleyin. Üretim modeli erişilebilir olduğunda sınıf skor dağılımlarını da karşılaştırın. Tek bir sentetik görüntüden saha eşiği seçmeyin.

## Görüntüyü yorumlama

Açıklıklar alt yüzeyi gösteren alfa maskeleridir. Boya mevcut ilmek parlaklığını kanal bazında çarpar. Küçük dairesel noktalar piksele düşen alanla örneklenir. Etikette nominal çap, bulanıklık öncesi görünür kutu ve yaklaşık görünür alan oranı bulunur. Örtülü veya kadraj dışındaki kusur görünür listede bulunmayabilir. Hareket bulanıklığı sabit hızda hız × pozlama süresi / piksel ölçeğine dayalı ayrık çizgi çekirdeğidir. Işık şiddeti, gölge, el, vida, sıcak piksel ve odak tepkileri yaklaşık görsel modellerdir. Senaryo 48 yanlış referans etkisini beyaz dengesi kayması ile temsil eder. Sensör RAW zinciri, gerçek elastik lifler ve ölçülmüş ışık geçirgenliği modellenmez.
