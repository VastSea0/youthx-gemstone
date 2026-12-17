# Uygulama durumu · 17 Aralık 2026

Kaynak dal codex/color-v2-review, başlangıç 670732080dde124e25cf6ec258813e75d58390cc. Referanstan sonra ek commit yoktu. Başta erişim beklenirken bağımsız çalışma yapıldı. Erişim açıldığında dal kaynak geçmişine taşındı. Değişiklikler simulation altında. Eğitim, üretim kodu, veri ve ağırlıklar değişmedi.

| Alan | Sonuç |
|---|---|
| Yerel kurulum | Python 3.12, npm kilidi, Windows başlatıcıları, localhost |
| 3B ve mekanik | Parametrik görünüm, ölçüm, sürükleme, insan ve deneysel motor |
| Görüntü | Ham süprem, 7 temel işaret türü, optik ve LED etkileri, 50 hazır koşul |
| Model | Gerçek CPU INT8, PairDetector, PairReview, black_spots, deneysel adaylar |
| Deney | Tek karelik tarama, ayrı kalibrasyon tohumları, 3 × 100 sentetik sahne |
| Etkileşim | Türkçe arayüz, kayıt, geçmiş kare, yeniden analiz ve raporlar |
| Doğrulama | 29 simülasyon testi, Playwright akışı, 51 üretim testinde 9 sorun |

Kapsam kısmen tamamlandı. Eksik işler ve ölçüm sınırları LIMITATIONS.md içinde. Öncelikli sonraki çalışma, cetvel ve sağlam süprem referanslarıyla kamera kalibrasyonu, ardından eşlenmiş alt ışık deneyi ve yüksek çözünürlüklü nokta doğrulaması.
