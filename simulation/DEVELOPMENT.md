# Geliştirme

Depo kökünden Windows PowerShell ile çalıştırın. Gerekirse BAT dosyalarının kullandığı süreç kapsamlı yürütme seçeneğini kullanın.

```powershell
.\simulation\setup.ps1
.\simulation\start.ps1
.\simulation\stop.ps1
.\simulation\test.ps1
.\simulation\benchmark.ps1 -Scenarios 1000 -Seed 42
.\simulation\hunt.ps1 -Target hole-vs-paint -Scenarios 100 -Seed 42
.\simulation\replay.ps1 -Session SESSION_ID
Set-Location simulation
.\.venv\Scripts\python.exe -X utf8 ui_check.py
```

Toplu hedefler mixed, spot, hole-vs-paint, dust, shadow ve optimize. 1–10000 kare. Optimizasyon, bağımsız tohum grubunda Black Hat, yerel ortalama ve Gauss farkı için aday maliyetini tarar. Üretim eşikleri kendiliğinden değişmez.

Arayüz JavaScript modüllerinden oluşur. Değişikliklerden sonra test.ps1 ile yeniden derleyin. Playwright denemesi kendi yerel portunda çalışır ve screens altındaki örnekleri yeniler. Üretim test komutu TEST_REPORT.md içindedir. Çalışan ortama bağımlılık eklemek için proje içindeki uv.exe ve .venv yolunu kullanın. tools/prepare.py --install gerekli değildir.
