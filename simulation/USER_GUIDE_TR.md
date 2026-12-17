# İlk çalışma

**Simülasyon** sekmesinde sol tuşla boşlukta döndürün, sağ tuşla kaydırın, tekerlekle yakınlaşın. Kumaşı sürükleyin. Ölç düğmesini seçip iki yüzeye tıklayın. Görüş, lens izdüşümünü gösterir. HQ görünümü 3B perspektiftir. Model sağdaki sanal kamerayı kullanır.

**Space** çekişi açar ve kapatır. W/S basılıyken ileri/geri, Shift hız çarpanı, A/D yanal kayma, P duraklatma, F tek 1/120 s adım, R varsayılanlara dönüş sağlar. Sayı düzenledikten sonra kısayollar için boş bir alana tıklayın. Hareket ve motor bölümünde insan veya motor seçilebilir. Motor freninden sonra çekişi bırakıp yeniden başlatın.

**Kusur ekle** bölümünden tür ve çap seçin. **+ Kusur ekle** ile kameranın merkezine yakın ilk boş yere ekleyin. Konumu kendiniz seçmek için sanal kamera görüntüsünde tek tıklayın veya 3B kumaş üzerinde çift tıklayın. Kusur laboratuvarı sekmesindeki **Kadrajla** simülasyonu duraklatır ve kumaşı taşır. **Sil** yalnız seçilen izi kaldırır. Kamera dışındaki izler de 3B görünümde numaralandırılır. İşaretler düğmesi bu katmanı gizler. Oynatma sırasında önce Canlıya dön seçilmelidir. Yeni bir senaryo, sahneyi sıfırlar. Önce Dışa aktar ile ayar ve malzeme konumlarını saklayabilirsiniz. Oturum geçmişi için Kaydet düğmesini kullanın.

**Kamera** bölümünde IMX477 seçimi 1920 × 1080, Webcam ise 1280 × 720 varsayımlı akışa geçer. Dengeli 640 × 360 kullanır. Yükseklik değiştirirken netliği ayrıca ayarlayın. Yeşil kutu ROI, sarı kutu siyah nokta adayı, kırmızı kutu seçilen yöntemin bulgusudur. Sarı aday tek başına bir kusur kararı sayılmaz. Puan görülmüyorsa ön kontrol, bağlantı veya işlem durumunu kontrol edin.

**Algoritmalar** bölümünde Original temel kararı uygular. Shadow, temel kararı korur ve Guard önerisini gösterir. Guard karar vermekten kaçınabilir. Experimental yalnız koyu bölgeleri işaretler. Yüksek çözünürlüklü Black Hat, yerel ortalama ve Gauss farkı ayarları üretim eşiklerini değiştirmez. Üretim ROI değerleri 320 × 180 önizleme pikselidir.

**Örnek deney** için 43 numaralı geçişi seçin. Karar aralığını 2000 ms ve hızı 12 cm/sn tutun. Yaklaşık 77 mm boyuna görüşe karşılık iki karar arasında 240 mm geçer. İlk kararla sonraki kararın arasındaki görünürlük aralığını Kayıtlar üzerinden inceleyin. Aynı deneyi 1 cm/sn ile tekrarlayın.

**Kayıtlar** sekmesi son oturumu açar. Çubuktan kare seçebilir veya eşikleri değiştirip yeniden analiz edebilirsiniz. Orijinal kayıt korunur. Yerel kamera ancak kullanıcı düğmeye bastığında izin ister. Video ve kamerada istediğiniz kareyi seçip analiz edin. Kalibrasyonda piksel ölçmek için iki noktaya tıklayın.

**Failure Hunter** içinde hedefi, adedi ve tohumu seçin. HTML, CSV, JSON ve PDF dosyaları runs altında oluşur. Hatalı sahneye aktarmak mekanik saati sıfırlar. Kesin girdi için rapordaki ilk altı hata görselinin raw- önekli PNG dosyasını kullanın. Kayıtlar ve görüntüler bilgisayarda kalır, uzun kayıtlar çok disk kullanabilir.
