# YouthX saha veri toplama

Telefon formunda fiziksel kumaş kodunu girin. Fotoğrafı çekin, temiz, kusurlu veya kumaş yok seçeneğini belirleyin. Kusurlu fotoğrafta her kusuru türünü seçip ayrı kutuya alın. Kadrajda yalnız kumaş veya boş düzenek olsun. Form fotoğrafı yeniden kodlar ve saklama sırasında JPEG üstverisini çıkarır.

## Okulda Mac üzerinden toplama

Mac'i ve telefonları aynı, istemciler arası bağlantıya izin veren Wi-Fi ağına bağlayın. Finder'da `okulda-baslat.command` dosyasını açın. Node.js 20 veya üstü gerekir. Açılan **Sınıf QR kodu** ekranını öğrencilere gösterin. QR doğrudan öğrenci formunu açar. Aynı bağlantı Terminal'de de görünür. Kayıtlar Mac üzerindeki `local-data/` dizininde kalır. Mac açıkken Terminal'i açık bırakın.

Ekip arşivini Mac'te `http://127.0.0.1:18812/ekip` adresinden, aynı Terminal'deki ekip anahtarıyla açın. Öğrenci cihazları yalnız formu ve gönderim uç noktasını kullanabilir. **Veriyi indir** fotoğrafları ve kutuları tek JSONL dosyasında verir.

## Barındırılan sürüm

Worker aynı formu ve ekip arşivini çalıştırır. Dosyaları özel `BUCKET` bağlamasında tutar. Barındırılan formu açmak ve gönderim yapmak için paylaşılan davet bağlantısı kullanılır. `ADMIN_KEY` ekip arşivini korur.

## Eğitim

YouthX deposunda takım klasöründen JSONL arşivini `training/import_school.py` ile içeri aktarın. Aynı fiziksel kumaşın farklı fotoğrafları aynı K kodunu kullanır. Eğitim dışında tutulan kumaş kodlarını `--test-group` ve `--calibration-group` ile belirleyin. Telefon fotoğraflarını Gemstone kamera doğrulama verisinin yerine kullanmayın.
