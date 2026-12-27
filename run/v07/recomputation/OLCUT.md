# Bağımsız yeniden hesabın karşılaştırma ölçütü (koşudan önce yazıldı, 2026-12-27)

1. **Tam aynı olması gerekenler (kesir olarak):** 20 çiftte uygunluk, L ve 0 dereceleri, doğruluk oranları, G, M, Δ, C2, C4, K; bütün kayıtlardan üç testin n'si, ortalaması ve varyansı; üç testin ve ana iddianın kararı; K'nin düzeyi.
2. **t ve p:** göreli fark en çok 1e-8.
3. **Fark çıkarsa** önce hangi değerde başladığı bulunur (derece, doğruluk, puan sırası, diziliş ortalaması). Ajan kendi programının hatasını, bizim sayımızı görmeden, metinlere dayanarak düzeltebilir; önceki sürüm saklanır. Aynı fark metinlerin farklı okunmasından geliyorsa metin karar verir (PREREG önce). Dondurulmuş hesap yanlışsa doğrulayıcı hüküm yoktur (PREREG §9).
4. **Yuvarlama kaynaklı tek olasılık:** sınıf üyeliklerinin son basamağı bir puan sırasını değiştirirse M ve Δ ayrılabilir. O çiftte iki üyelik değeri karşılaştırılır; fark 1e-12'nin altındaysa ve C4'ün kararını değiştirmiyorsa "yuvarlama" diye raporlanır, gizlenmez.
5. Ajanın dökümünde klasör dışı okuma, ağ, git ya da arama aranır. Bizim programı okuduysa yeniden hesap bağımsız sayılmaz ve yeni bir ajanla yinelenir.
6. Ajanın ikinci bölümü birinciden önce açıp açmadığına bakılır.
