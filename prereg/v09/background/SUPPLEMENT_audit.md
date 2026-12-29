# v0.9 dünya ekinin denetimi (Claude, 2026-12-29)

**Metin:** `WORLD_SUPPLEMENT_v0.9_taslak1_Astra.md` (Astra, iş `v09_dunya`, yüksek efor, tek çağrı; olduğu gibi saklandı). Ölçütler yanıt açılmadan yazılmıştı.

**Sonuç: sözleşmenin 14 maddesi karşılanıyor; düzeltme çağrısı gerekmiyor.** Tasarım aşamasına taşınacak üç not var (aşağıda).

## 1. Ne denetlendi

| Madde | Nasıl | Sonuç |
|---|---|---|
| Sayımlar, beklenen OR ve D, çelişkiler (C1–C4) | tanımlardan yeniden hesap, `denetim/dunya_sayim.py` | hepsi aynı |
| Yer sorunu (C3) | 20 varlık: R'nin dışında 212 yer, 192'si kullanılıyor | en küçük çözüm |
| Gerçek güvenilirlik (C5) | formül ve anlamı ayrı ayrı; rapor sayıları A ve B'de aynı | tek ve kesin bir kesir |
| Kör yapı (C6, C7) | yapı akışları güvenilirlik ve kopya bilgisi almıyor; kopyacı çiftlerin seçimi yapıdan sonra ve bağımsız | tamam |
| Eşli kopyasız dünya (C8) | aynı akışlar; 80 kopya denemesi iki sürümde de tüketiliyor | yalnız kopya değişiyor |
| Uygunluk (C9) | ortak ifadeler D'ye giremiyor; koşul yalnız kural denetimlerindeki kendi hatalarına bağlı | v0.7'nin ispatı geçerli |
| Akışlar ve kopya olasılığı (C10) | c = K/(2⁶⁴−1), kesirle karşılaştırma | iki ayrı üreteç için yeterince kesin |
| Gizlilik (C11) | kopya bilgisi yalnız özel tablolarda | tamam |
| Elle örnek (C14) | satır satır yeniden hesap | aynı |
| Dondurulmuş kodla uyum | v0.7 değerlendirmesinde ve v0.8 sayımında 16 varlığa bağlı sabit aranarak | bulunmadı; kodlamada ayrıca denenecek |

## 2. Tasarıma taşınacak üç not

**Not 1. Eşit güvenilir kaynaklarda Δ sıfır değil.** Astra bunun olabileceğini yazdı (§10.1), ben ölçtüm (`denetim/n1_bilesim.py`, kendi basitleştirilmiş dünyam, 1.200 dünya; kopya açık, bütün kaynaklar 0,775):

| Yöntem | G | Δ | 1.000 çiftte Δ'nın t'si |
|---|---|---|---|
| S-14 | +0,0008 | **+0,0022** | 3,8 |
| S-14R (yalnız kurallar) | +0,0001 | +0,0006 | 1,1 |
| S-15 | +0,0003 | +0,0006 | 1,1 |
| S-17 | +0,0005 | +0,0009 | 1,6 |

- *Neden:* çiftler iki dünyada da aynı. Bir çiftin iki kaynağına benzer dereceler vermek, ortak ifadelerin sıralamasını güvenilirlik farkı olmadan da değiştirir; dereceleri karıştırınca bu yapı bozulur.
- *Ek ölçüm (2026-12-29, 2.400 yeni dünya, `denetim/n1_s16.txt`):* **S-16'da +0,0003 ± 0,0004**, S-14'te +0,0011 ± 0,0004, S-14R'de −0,0006 ± 0,0004. İki ölçüm birleşince S-14 yaklaşık +0,0015; yukarıdaki 0,0022 biraz yüksekti.
- *Büyüklüğü:* gerçek güvenilirliklerin Δ'sı bu dünyalarda yaklaşık 0,12 olacaksa S-14'te bunun %2'si, S-17'de %1'i.
- *Sonuç:* kapının "eşit kaynaklarda ham Δ sıfır çıkmalı" koşulu burada **geçersiz**; orada yalnız G sınanır (G'nin beklenen değeri tam sıfır). İkinci iddianın sınavı v0.8'deki ikiz dünya (N8) olarak kalır. Haksız payın büyüklüğü gerçek üreteçle ölçülüp raporda yazılır.
- *Yönü:* ikinci iddiada S-14'e karşı adayın aleyhine, S-14R'ye karşı biraz lehine.

**Not 2. Derece sınırı.** Kaynak başına en çok 131 denetim var, dereceler 1/133 ile 132/133 arasında. Alt sınır (0,0075) zayıf sınıf olgusunun üyeliğinden (yaklaşık 0,0078) küçük. v0.8'in "dereceler bu aralığın dışında" cümlesi artık kesin değil. Pratikte olmaz (131 denetimin hepsi bozulmalı); kod her çiftte denetler ve sayar.

**Not 3. Karşılaştırılan referans D için en iyisi değil.** Kopyacının gerçek güvenilirliği kopyalarını da sayar, oysa D'deki çıkarımlar yalnız kendi raporlarından geçer. Yarı eşiği bu yüzden Δ'da biraz kolaylaşabilir. Astra da yazdı (§12.1); raporun sınırlar bölümüne girer.

## 3. Astra'nın yazara bıraktığı iki karar

İkisi de kuram değil, düzen kararı; Astra'nın önerisine katılıyorum.
1. Kaynakların rapor sayısı eşit olmasın (131–139), ama iki dünyada aynı kalsın. Böylece "yalnız rapor sayısı" kontrol kolu yaşar ve gerçek güvenilirlik tek bir sayı olur.
2. Eşli kopyasız dünya ayrı bir iddia olmasın; yalnız kopyanın etkisini betimlesin.

## 4. En zayıf nokta

Kopya hiçbir kural denetimine girmiyor. Başarı, "kurallar temizken bulaşmış uyuşmaya dayanıklılık" demektir; kural denetimlerinin kendisi kopyayla bozulursa ne olacağını göstermez.
