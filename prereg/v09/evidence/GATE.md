# Kapı sonucu (v0.9)

**KAPI GEÇTİ**

Ayar g = 2, J = 40; deney başına N = 1000 çift.

## Bağlayıcı satırlar

| Koşul | Satır | Gereken | Bulunan | Sonuç |
|---|---|---|---|---|
| T | özdeşlik: C2 = G(ρ)/2 ve C4 = Δ(ρ)/2 | her çiftte tam | bozulan çift: 0 / 1000 (beklenen 1000) | geçti |
| T | C2 | geçti | geçti | geçti |
| T | C4 | geçti | geçti | geçti |
| N6 | özdeşlik: G = −G(ρ) | her çiftte tam | bozulan çift: 0 / 1000 (beklenen 1000) | geçti |
| N6 | C2 | kaldı | kaldı | geçti |
| N6 | C4 | kaldı | kaldı | geçti |
| özdeşlikler | özdeşlik: eşit derecelerle G = Δ = 0 | her çiftte tam | bozulan çift: 0 / 1000 (beklenen 1000) | geçti |
| özdeşlikler | özdeşlik: sabit derecelerle D iddiaları kopyalamalı ve kopyalamasız aynı | her çiftte tam | bozulan çift: 0 / 1000 (beklenen 1000) | geçti |
| özdeşlikler | özdeşlik: S-14RF iki sürümde aynı | her çiftte tam | bozulan çift: 0 / 1000 (beklenen 1000) | geçti |
| özdeşlikler | özdeşlik: bütün ağırlıklar 1 iken S-16F = S-14F | her çiftte tam | bozulan çift: 0 / 1000 (beklenen 1000) | geçti |
| elle kurulan örnekler | ağırlıklar çalışıyor (207/280, 177/245, 13/21, 53/84) | tutar | tuttu | geçti |
| elle kurulan örnekler | her olgu tek denetimde: S-14F = S-14 | tutar | tuttu | geçti |
| N1 | S-16F, ham G: yanlış geçme | en çok 38 | 23 / 500 (Wilson üst sınırı 0,0640) | geçti |
| N1 | S-16F, ham G: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = 0,7975 (500000 değer) | geçti |
| N3 | rapor sayısı, ham G: yanlış geçme | en çok 38 | 28 / 500 (Wilson üst sınırı 0,0754) | geçti |
| N3 | rapor sayısı, ham G: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = 1,5113 (500000 değer) | geçti |
| N7 | C2: yanlış geçme | en çok 38 | 18 / 500 (Wilson üst sınırı 0,0524) | geçti |
| N7 | C2: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = -1,2551 (500000 değer) | geçti |
| N7 | C4: yanlış geçme | en çok 38 | 18 / 500 (Wilson üst sınırı 0,0524) | geçti |
| N7 | C4: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = -1,2442 (500000 değer) | geçti |
| havuz n1 | ilk iki çiftte iki yol | aynı değerler | aynı | geçti |
| havuz normal | ilk iki çiftte iki yol | aynı değerler | aynı | geçti |
| havuz one | ilk iki çiftte iki yol | aynı değerler | aynı | geçti |
| üretecin büyük sınamaları | BUYUK_SINAMALAR.json | on bir kalem geçti, boyutlar ve worlds dosyaları aynı | geçti | geçti |

## Bildirilen satırlar (bağlayıcı değildir)

Ortalama ± standart hata. Bu satırların hiçbiri kapının hükmünü değiştirmez.

| Ne | Bulunan | Not |
|---|---|---|
| N1: S-16F, ham Δ | 0,000881 ± 0,000026 (500000 değer) | ±0,0012 içinde |
| N3: ham Δ | 0,000387 ± 0,000068 (500000 değer) | ±0,0012 içinde |
| N7: C2 ve C4 birlikte geçen deney | 16 / 500 |  |
| S-16F − S-14RF, G | 0,006705 ± 0,000771 (1000 değer) | |
| S-16F − S-14RF, Δ | 0,005327 ± 0,000663 (1000 değer) | |
| S-16F − S-14F, G | 0,014887 ± 0,001407 (1000 değer) | |
| S-16F − S-14F, Δ | 0,012794 ± 0,001128 (1000 değer) | |
| S-14F kopyalamasız − kopyalamalı, G | 0,029668 ± 0,001427 (1000 değer) | |
| S-14F kopyalamasız − kopyalamalı, Δ | 0,021862 ± 0,001133 (1000 değer) | |
| N1: adım sınırında biten S-16F / S-14RF | 1 / 3 (500000 çift) | |
| one: adım sınırında biten S-16F / S-14RF | 0 / 0 (1000 çift) | |

### S-16F başka başlangıçlardan

| Başlangıç | 10⁻⁶'dan çok oynayan çift | G değişimi | Δ değişimi | Adım sınırında (çapa / son) |
|---|---|---|---|---|
| 0,55 | 332 / 1000 | -0,001418 ± 0,000671 (1000 değer) | -0,000544 ± 0,000581 (1000 değer) | 0 / 0 |
| 0,95 | 7 / 1000 | -0,000431 ± 0,000256 (1000 değer) | -0,000375 ± 0,000200 (1000 değer) | 0 / 0 |
| rastgele 1 | 49 / 1000 | -0,001350 ± 0,000652 (1000 değer) | -0,001088 ± 0,000580 (1000 değer) | 0 / 0 |
| rastgele 2 | 33 / 1000 | -0,001393 ± 0,000562 (1000 değer) | -0,001348 ± 0,000491 (1000 değer) | 0 / 0 |

## Havuzlar

| Havuz | Deney | Uygun çift | Atılan çift | Süre (s) |
|---|---|---|---|---|
| n1 | 500 | 500000 | 0 | 90579 |
| normal | 500 | 500000 | 0 | 30488 |
| one | 1 | 1000 | 0 | 2005 |
