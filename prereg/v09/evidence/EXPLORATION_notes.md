# v0.9 keşfinin sonucu (2026-12-29; geliştirme verisi, hüküm değil)

**Koşu:** 1.000 çift, 00.47–01.09, sekiz süreç, hata yok, kod koşu boyunca değişmedi. **Temiz:** bağımsız programım sonuç açılmadan önce 20 çiftte 1.480 değeri yeniden hesapladı, fark 0. Seçimi ham kayıtlardan ayrıca saydım (`sayim.txt`), sonuç aynı.

## 1. Gerçek güvenilirliğe oranlar (eşik 0,50)

| Yöntem | Kopya var: G | Kopya var: Δ | Kopya yok: G | Kopya yok: Δ |
|---|---|---|---|---|
| S-13, basit sayım | 0,490 | 0,474 | 0,629 | 0,591 |
| S-14, v0.8'in en iyisi | 0,490 | 0,492 | **0,681** | **0,669** |
| S-14R, yalnız kurallar | 0,499 | 0,500 | 0,501 | 0,500 |
| S-15C, ortak sınır | 0,531 | 0,532 | 0,618 | 0,614 |
| S-15, ya hep ya hiç | 0,537 | 0,537 | 0,597 | 0,595 |
| **S-16, kurallara çapalı hafifletme** | **0,559** | **0,561** | 0,584 | 0,583 |
| S-17, çapasız hafifletme | 0,578 | 0,572 | 0,644 | 0,635 |

Kopyasız sütundaki değerler v0.8'inkinden yüksek, çünkü yeni düzende çift başına 40 ortak ifade var.

## 2. Yazılı kuralın vardığı yer (SPEC §5)

| Adım | G'nin t'si | Δ'nın t'si | Sınır | Sonuç |
|---|---|---|---|---|
| S-16, S-15'ten belirgin iyi mi (%1 payla) | 2,11 | 2,29 | 1,65 | evet, yeri alıyor |
| S-17, S-16'dan belirgin iyi mi | 1,20 | 0,13 | 1,65 | hayır |

**Seçilen aday: S-16.**

| İddia | t değerleri | Kural | Sonuç |
|---|---|---|---|
| Ana: iki ölçüde en az yarı | 5,37 ve 5,51 | ikisi de ≥ 3 | **ön kayda girer** |
| İkinci: üç rakipten de iyi | S-14: 6,02 ve 6,11; S-14R: 9,54 ve 9,73; S-15C: **2,993** ve 3,19 | altısı da ≥ 3 | **yazılmaz** (biri 0,007 ile kaçırıyor) |

## 3. Dürüst okunuşu

- **Kopya, v0.8'in iki yöntemini de yarının altına indiriyor.** S-14 0,68'den 0,49'a düşüyor.
- **S-16 kopyaya dayanıklı:** 0,58'den 0,56'ya. Bedeli, kopya yokken S-14'ün belirgin altında kalması (0,58'e karşı 0,68).
- **S-17'nin ortalamaları iki durumda da S-16'dan yüksek.** Kural onu seçmedi, çünkü kopyalı çiftlerdeki üstünlüğü istenen payı aşmıyor. Kopyasız çiftlerdeki açık üstünlüğü (G'de t = 8,6) kurala göre seçimi etkilemez. Bu, sonraki bir sürüm için not edilir.
- **Kural ikinci iddiayı kıl payı eliyor.** t ≥ 3 geçerlilik değil, güç sınırıydı: yeni bir koşuda testin yaklaşık %90 geçmesi. Sınırı şimdi gevşetmek hükmü geçersiz kılmaz, ama verilmiş sözü sonuç görüldükten sonra değiştirmek olur.
- **Oyuncak hesap** G'de S-14'ü 0,483, S-15'i 0,536, S-17'yi 0,565, S-15C'yi 0,528, S-14R'yi 0,493 öngörmüştü; gerçek üreteç 0,490, 0,537, 0,578, 0,531 ve 0,499 verdi.
