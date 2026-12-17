# Windows test raporu

17 Aralık 2026 · Kaynak kod 6707320 · İzole Python 3.12.

## Üretim testleri

İlk denemede Pillow eksikti. 51 test 3,874 saniyede tamamlandı, unittest iki başarısızlık ve 17 hata bildirdi. Pillow 11.3.0 kurularak ve hem takım dizini hem src, PYTHONPATH içine eklenerek testler tekrarlandı.

```powershell
$team = 'youthx-gemstone/takimlar/youthx'
$env:PYTHONPATH = "$team/src;$team"
simulation/.venv/Scripts/python.exe -m unittest discover -s "$team/tests" -v
```

Referans koşusu 4,022 saniyede 51 testten 42 başarılı, 1 beklenti uyuşmazlığı ve 8 hata verdi. Üretim kodu değiştirilmedi.

- Windows üzerinde Python 3.12 monotonic saati GetTickCount64 ile 15,625 ms çözünürlük bildirdi. operator.py aynı zaman damgasına sahip ardışık kareleri yok sayıyor. Bu durum hızla kare üreten testlerde başlangıç ve duruş koşullarını etkiliyor. Sadece teşhis amacıyla ayrı Python sürecinde time.monotonic yerine time.perf_counter kullanılarak tekrarlandığında 51 testin 47'si geçti. Bu sonuç referans koşusuna dahil edilmedi.
- Üç Mac kamera testi cc derleyicisi ve Windows soket tanıtıcılarıyla POSIX tarzı okuma/yazma uyumsuzluğundan etkilendi.
- references.save_photo, Windows'ta açık geçici dosyayı yeniden adlandırırken ve silerken WinError 32 verdi.

## Model ve grafik

simulation/verify.py ile SHA-256 listesi doğrulandı. 14 metin dosyasındaki CRLF yalnız bellekte LF biçimine çevrildi. ONNX modelinin ikili özeti doğrudan doğrulandı. prepare.smoke() kamera açmadan sonlu skorlar üretti. Sınıflandırma doğruluğu bu testin kapsamında değildir.

Playwright ve Chrome ile 780 × 525 boyutlu ayrı 3B görüntü alanı açıldı. İzometrik ekran görüntüsü incelendi, yan, ön, üst, HQ, teknik, görüş konisi, ölçüm ve tel kafes komutları JavaScript hatası vermedi. Prototip fotoğrafıyla benzerlik doğrulanmadı.

## Son kontroller

03-Testleri-Calistir.bat ile 29/29 test 2,343 saniyede geçti. Optik 10, fizik ve zamanlama 9, üretim adaptörü 5, kayıt ve değerlendirme 5. Bunlar üretim ağacındaki 51 testten ayrıdır. Toplam 80 birim testinin referans sonuçlarında 71 başarı, 8 hata ve 1 başarısız beklenti var.

- Altı sentetik görüntüde Original, Guard ve Shadow için doğrudan PairDetector ile skor, logit, kutu, karar ve aday karşılaştırmaları geçti. Bu karşılaştırma ortak RGB önizleme ve fabric varsayımından başlar.
- 01 ile kurulum, bağımlılık denetimi, SHA ve smoke, Vite derlemesi başarılı. 02 ile yerel sunucu HTTP 200 verdi. 04 ile işlem sonlandı ve port kaydı kaldırıldı.
- Playwright ile Chrome üzerinde 1366 × 768 ve 1920 × 1080 boyutlarında tek uçtan uca akış geçti. İleri ve geri çekme, 150 mm yükseklik, delik, boya, siyah nokta, sol LED, gölge, kamera kesme ve geri getirme, Guard, kayıt, oynatma, beş sahnelik arama, rapor bağlantısı ve Gemstone kararı denendi. WebGL2 ve WebGPU adaptörü erişilebilirdi. JavaScript kullanıldığından TypeScript kontrolü, HTTP kullanıldığından WebSocket testi yok.
- Zamanlama, görüntü ve çıkarım için üç adet 100 sahnelik test aynı tohumlarla yinelendi. Ayrıntılar FAILURE_ANALYSIS.md içinde. Başarılı yazılım testleri modelin sınıflandırmayı doğru yaptığını göstermez.

![Simülasyon](screens/laboratuvar.png)
![Algoritmalar](screens/analiz.png)
![Başarısızlık taraması](screens/arama.png)

## Kusur düzenleyicisi

32 simülasyon testi geçti. Yeni üç test kamera dönüşü, distorsiyon ve hareket altında tıklanan konumu, sekiz ardışık eklemenin ayrı koyu bölgeler oluşturmasını ve açıkta kalan zemine eklemenin reddedilmesini kontrol eder. Önceki üretim testi sonuçları ayrı tutulur.

Chrome üzerinde hem ui_check.py hem defect_ui_check.py geçti. İkinci akış geçici bir klasörde yedi türü art arda ekler. Duraklatılmış laboratuvarı, küçük ve büyük önizlemeye tıklamayı, 3B çift tıklamayı, kadrajlamayı, tekil silmeyi, temizlemeyi, geri almayı, kayıt ve yeniden analizi sınar. Numaralar yalnız kullanıcı arayüzünde gösterilir. Algoritma ham kareyi alır.

![Kusur laboratuvarında dokuz ayrı iz](screens/kusurlar.png)
