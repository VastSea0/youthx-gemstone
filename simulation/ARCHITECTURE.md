# Veri yolu ve sınırlar

Vite ve Three.js ile oluşturulan statik arayüz, 127.0.0.1 üzerinde çalışan Python HTTP sunucusuyla aynı portu paylaşır. Portu işletim sistemi seçer. Tek operatör ve tek etkin oturum içindir. Aynı anda birden fazla sekme aynı saati ilerletir. Tarayıcı istekleri seri yürür. Ayrı iş parçacığı toplu testi çalıştırır. WebSocket kullanılmaz.

- physics.py sabit adımlı taşıma, kütle ve gerilimden tek modlu sarkma, rulo kesit alanı korunumu ve sanal olay kuyruğu hesaplar. rig.js bu durumu üç boyutlu ağ üzerinde gösterir.
- optics.py malzeme konumundan sensöre ters örnekleme yapar. İlmek rölyefi, pigment ve açıklıklar, ışık, optik bulanıklık ve gürültü ile BGR görüntü üretir. Geometrik etiketler ayrı döner.
- production.py kaynak görüntüyü alan ortalamasıyla 320 × 180 RGB yapar. Operatör ROI değeri [58,8,160,164]. youthx.operator.CheckedFrame ve youthx.pair.PairDetector.predict kullanılır. Pillow bicubic 196 × 196, float32 NCHW ve 14 × 14 × 4 çıktı üretim kodundadır. Tek karede ağ çıktısı iki karar yolu arasında paylaşılır. Hole 0,425, Paint 0,500, Occlusion 0,55, marj 0,12. Siyah nokta için 2 × 2 çekirdek, en az 5 piksel ve 3 piksel açıklık dahil üretim kontrolleri geçerlidir.
- evaluation.py karar sonrasında tekil eşleştirme yapar. Zaman çizelgesindeki sınıflı izleme delik ve boya içindir. Her fiziksel kimlik bir kez sayılır. Yaklaşık üretim kutusu ile maskenin uyuşmaması kare sınıfı doğru olsa bile eşleşmeyi engelleyebilir.
- bench.py her örnekte geçmişi sıfırlar. Tek kare kıyaslaması zamansal Guard davranışını ölçmez. Kamerada görülen tekil etiketleri ve hiç görünmeyen fiziksel kusurları ayrı değerlendirin.
- server.py görüntüleri kayıpsız PNG olarak saklar. Canlı ekrana JPEG gider. Gemstone modunda gecikmeli analiz karesi ayrı saklanır. Yeniden inceleme temiz geçmişle başlar.

Üretim ağacı youthx-gemstone/takimlar/youthx altında. Kamera protokolü, referans denetimi, GTK ve SSH çalıştırılmaz. Kaynak ağacına ve artifacts klasörüne yazılmaz.
