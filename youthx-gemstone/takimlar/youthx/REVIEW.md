# Color v2 ile belirsiz izleri inceleme

Bu dalın varsayılanı eski karardır. Model, eşikler, sabit ROI, kamera ve motor kodu değişmez.
Denemeyi karttaki çalışan dizinden ayrı bir kopyada yapın. Başlatıcının gerçekten bu
kopyayı kullandığını kontrol edin. Ayar kartta, modelin pair.json dosyasıyla aynı
dizinde okunur. Mac'teki kopyaya yazmak kartı etkilemez.

## Deneme

Takım dizininde, kurulu Color v2 ve doğrulanmış kumaş/zemin referanslarıyla başlayın.
Her ayar değişikliğinden sonra uygulamayı yeniden başlatın.

- İlk deneme için `echo shadow > runs/dual/review.mode` kullanın. Ekran eski kararları
  verir. Review satırları dört puanı, temel kararı ve önerilen uyarıyı gösterir.
- `echo guard > runs/dual/review.mode` ile ekranda tekrar inceleme isteyin.
  Temel alarm varsa DURDUR yazısı kalır, tür ve kutu geçici olarak gizlenir.
  Bu modda yüzey doğrulanamıyorsa önce referansları kontrol edin.
- `echo off > runs/dual/review.mode` eski davranışa döner. Dosya yoksa da kapalıdır.

Kumaşı sabit tutarak temiz yüzey, gölge, siyah nesne, gerçek delik, koyu boya,
renkli iz ve iki ayrı kusuru sırayla gösterin. Her örnekte en az üç karar bekleyin.
Yanlış sınıf, kaçırılan alarm ve tekrar inceleme sayılarını ayrı kaydedin.
İnceleme istekleri artarken doğru kararlar azalıyorsa guard modunu kullanmayın.

## Kapsam

Tek aday için 14×14 haritada tepenin iki hücre çevresinde rakip sınıf,
nesne ve dağınık kanıt kontrol edilir. Açık kumaştaki geniş, düz siyah alan veya
yumuşak kararma yalnızca tekrar bakma gerekçesidir. Aynı konumda üç saniye içinde
sınıf değişmesi de uyarı verebilir. Hareket eden kumaşta farklı izler aynı yere
gelebilir. Bu fiziksel iz takibi değildir. İki ayrı alarm ve modelin mevcut
ret kararları korunur. Sınırdaki negatifler de incelemeye gidebilir.
Bu sezgisel eşikler sahada doğrulanmadı. Gerçek boya veya delik de uyarı üretebilir.

## Mevcut görüntülerle ölçüm

Kumaş ROI'sine önceden kırpılmış bağımsız örnekleri, tercihen eğitimden ayrılanları,
CSV dosyasına listeleyin. Yollar CSV'ye göredir. Geçerli etiketler
clean, hole, paint, both, object ve shadow.

```csv
path,label
ornekler/delik.png,hole
ornekler/koyu.png,paint
```

`PYTHONPATH=src python3 training/check_review.py liste.csv --root runs/dual`
her resmi bir kez çalıştırır. Kareler bağımsızdır, zaman kontrolü ve yüzey
kalibrasyonu ölçülmez. Her grup için n toplam, exact tam doğru, wrong yanlış,
review kararsız sayısıdır. Sıfır sayaçlar yazılmayabilir. Nesnede beklenen
sonuç tekrar incelemedir. Nesne için review/n, kumaş için exact/n karşılaştırın.
Kararsızları başarıya eklemeyin. Testler için takım dizininde `make test` çalıştırın.

## Küçük siyah noktalar

Color v2 kareyi reddetmediyse ve yüzey kumaş olarak doğrulandıysa yardımcı
kontrol, model için yeniden boyutlandırılmamış RGB alanını inceler. Açık kumaşta
çevresinden belirgin biçimde koyu, yaklaşık nötr renkli ve kompakt izler aranır.
Tek pikseller, ince uzun çizgiler ve renkli mürekkep elenmeye çalışılır.
En az 5 piksel, 2×2 dolu çekirdek ve 3 piksel genişlik veya yükseklik gerekir.
ROI sınırında iki piksel çevre payı olmayan izler bu ek kontrolde atlanır.
Yoğun desenlerde ve altıdan fazla benzer adayda filtre gerçek kusurları da
eleyebilir. Ölçüler piksel cinsindendir, fiziksel boyut garantisi vermez.

- shadow günlüğünde noktalar alanı ROI başlangıcına göre sol, üst, sağ, alt
  koordinatlarını gösterir. Sağ ve alt sınır dahil değildir.
- guard modunda en fazla altı sarı kutu incelenen karede gösterilir.
  Model temiz dediyse nokta adayı tekrar inceleme ister. Önceden verilen
  delik veya boya kararları sırf nokta bulunduğu için değiştirilmez.
  Sarı kutu bir sınıf veya model güven yüzdesi belirtmez.
- off modunda ek kontrol çalışmaz.

Aynı ışık ve mesafede önce temiz doku, sonra gerçek nokta, delik ve
yabancı parçacık deneyin. Küçük noktalar değerlendirme tablosunda ayrıca
incelenmelidir. Mevcut sınıf ölçümü nokta kutularının konumunu puanlamaz.
