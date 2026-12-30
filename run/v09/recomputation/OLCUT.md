# v0.9 bağımsız yeniden hesabının karşılaştırma ölçütü (2026-12-30)

**Ne zaman yazıldı:** Koşunun sonucu açıldıktan sonra, ajan başlamadan önce. v0.8'de ölçüt koşudan önce yazılmıştı; burada toleransları ve kabul edilen farkı, koşudan önce dondurulan PREREG §8 adım 7 zaten belirliyor. Aşağıdakiler eşitlik denetimidir ve sonuca bakılarak seçilmiş bir sayı içermez.

1. **Tam aynı olması gerekenler (kesir olarak):** 20 çiftte uygunluk, ρ, doğruluk oranları; yayımlanan derecelerle üç kolun (S-14RF, S-16F, ρ) G ve Δ değerleri, C2 ve C4; bütün kayıtlardan iki testin n'si, atılan çift sayısı, ortalaması ve varyansı; iki testin ve iddianın kararı.
2. **S-14RF ve S-16F dereceleri:** her biri en çok 10⁻⁸ farklı olabilir. Adım sayısı ±1 farklı olabilir; adım sınırında bitme durumu aynı olmalı. Ajanın kendi dereceleriyle G, Δ, C2, C4 de hesaplanır; yayımlanan derecelerle hesaplanandan ayrılırsa (sıra ya da eşitlik değişmişse) raporlanır, kendi başına hata sayılmaz.
3. **t ve p:** göreli fark en çok 1e-8.
4. **M ve bileşen AUC'leri:** fark, uygunluk, G, Δ, C2, C4 ve karar aynıyken yalnız M ve bileşenlerinde kalıyorsa kabul edilir ve raporlanır (PREREG §8, "A difference that is expected"). Başka her fark 1. maddedeki gibi işlem görür.
5. **Fark çıkarsa** önce hangi değerde başladığı bulunur. Ajan kendi programının hatasını, bizim sayımızı görmeden, metinlere dayanarak düzeltebilir; önceki sürüm saklanır. Aynı fark metinlerin farklı okunmasından geliyorsa metin karar verir (PREREG önce). Dondurulmuş hesap yanlışsa doğrulayıcı hüküm yoktur (PREREG §9).
6. Ajanın dökümünde klasör dışı okuma, ağ, git ya da arama aranır. Bizim programı okuduysa yeniden hesap bağımsız sayılmaz ve yeni bir ajanla yinelenir. İkinci bölümü birinciden önce açıp açmadığına bakılır.
