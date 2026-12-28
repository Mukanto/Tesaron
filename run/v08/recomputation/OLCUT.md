# v0.8 bağımsız yeniden hesabının karşılaştırma ölçütü (koşudan ve dondurmadan önce yazıldı, 2026-12-28)

1. **Tam aynı olması gerekenler (kesir olarak):** 20 çiftte uygunluk, S-13 dereceleri, doğruluk oranları, üç kolun (S-13, S-14, r) G ve Δ değerleri, C2, C4, D2, D4; bütün kayıtlardan dört testin n'si, ortalaması ve varyansı; dört testin, iki iddianın kararı ve D2 ile D4'ün düzeyi.
2. **S-14 dereceleri:** her biri en çok 10⁻⁸ farklı olabilir (PREREG §8). Adım sayısı ±1 farklı olabilir; adım sınırında bitme durumu aynı olmalı.
3. **t ve p:** göreli fark en çok 1e-8.
4. **M ve bileşen AUC'leri:** fark yalnız puanı düşük üyelik (0,0078'in altı) olan ifadelerin sırasından geliyorsa kabul edilir ve raporlanır (PREREG §8, "expected difference"). Başka her fark 1. maddedeki gibi işlem görür.
5. **Fark çıkarsa** önce hangi değerde başladığı bulunur. Ajan kendi programının hatasını, bizim sayımızı görmeden, metinlere dayanarak düzeltebilir; önceki sürüm saklanır. Aynı fark metinlerin farklı okunmasından geliyorsa metin karar verir (PREREG önce, sonra ESTIMATORS ve WORLD_SPEC). Dondurulmuş hesap yanlışsa doğrulayıcı hüküm yoktur (PREREG §9).
6. Ajanın dökümünde klasör dışı okuma, ağ, git ya da arama aranır. Bizim programı okuduysa yeniden hesap bağımsız sayılmaz ve yeni bir ajanla yinelenir. İkinci bölümü birinciden önce açıp açmadığına bakılır.
