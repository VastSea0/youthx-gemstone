# YouthX Digital Twin
Kumaş İnceleme ve Simülasyon Laboratuvarı · Windows 11

![Ana çalışma alanı](screens/laboratuvar.png)

Bu yerel laboratuvar, ham krem süprem görüntülerini depodaki gerçek Color v2 INT8 ağına ve karar modüllerine gönderir. Kumaş, optik, yük ve ısı parametreleri kalibre edilmemiştir. Sentetik oranları sahaya taşımayın.

1. Depo kökünün tamamını kullanın. İlk kurulumda Python, Git, Node.js, npm ve internet gerekir. PDF dışa aktarımı Edge, arayüz testi Chrome kullanır.
2. Bu klasörde **01-Kurulum.bat** çalıştırın. Python 3.12 ortamı, paketler, model doğrulaması, üretim derlemesi ve simülasyon testleri hazırlanır.
3. **02-YouthX-Simulasyon.bat** tarayıcıyı açar. İlk açılışta kamera ve saat çalışır, kumaş durur. Space ile çekin.
4. **03-Testleri-Calistir.bat** simülasyon testlerini ve derlemeyi tekrarlar. **04-Sistemi-Durdur.bat** yerel sunucuyu kapatır.

[Kılavuz](USER_GUIDE_TR.md) · [Bulgular](FAILURE_ANALYSIS.md) · [Testler](TEST_REPORT.md) · [Kalibrasyon](CALIBRATION.md) · [Sınırlar](LIMITATIONS.md) · [Durum](IMPLEMENTATION_STATUS.md) · [Geliştirme](DEVELOPMENT.md) · [Mimari](ARCHITECTURE.md) · [Donanım](HARDWARE_PROFILE.md)
