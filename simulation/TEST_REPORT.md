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
