# Kapı sonucu (v0.7)

**KAPI GEÇTİ**

Ayar g = 2, J = 40; deney başına N = 1000 çift.

| Koşul | Satır | Gereken | Bulunan | Sonuç |
|---|---|---|---|---|
| N2 | ham G: yanlış geçme | en çok 38 | 21 / 500 (Wilson üst sınırı 0,0594) | geçti |
| N2 | ham Δ: yanlış geçme | en çok 38 | 18 / 500 (Wilson üst sınırı 0,0524) | geçti |
| N2 | ham G: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = -0,1939 (500000 çift) | geçti |
| N2 | ham Δ: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = -0,2312 (500000 çift) | geçti |
| N3 | ham G: yanlış geçme | en çok 38 | 27 / 500 (Wilson üst sınırı 0,0732) | geçti |
| N3 | ham Δ: yanlış geçme | en çok 38 | 22 / 500 (Wilson üst sınırı 0,0617) | geçti |
| N3 | ham G: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = 1,1369 (500000 çift) | geçti |
| N3 | ham Δ: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = 1,1461 (500000 çift) | geçti |
| N7 | C2: yanlış geçme | en çok 38 | 18 / 500 (Wilson üst sınırı 0,0524) | geçti |
| N7 | C4: yanlış geçme | en çok 38 | 18 / 500 (Wilson üst sınırı 0,0524) | geçti |
| N7 | ana iddia: yanlış geçme | en çok 38 | 14 / 500 (Wilson üst sınırı 0,0429) | geçti |
| N7 | C2: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = 0,2045 (500000 çift) | geçti |
| N7 | C4: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = 0,2475 (500000 çift) | geçti |
| T | özdeşlik: C2 = G(r)/2 ve C4 = Δ(r)/2 | her çiftte tam | bozulan deney: 0 / 500 | geçti |
| T | C2 (ilk deney) | geçti | geçti | geçti |
| T | C4 (ilk deney) | geçti | geçti | geçti |
| N6 | özdeşlik: C2 = -(3/2)·G(r) | her çiftte tam | bozulan deney: 0 / 500 | geçti |
| N6 | C2 (ilk deney) | kaldı | kaldı | geçti |
| N6 | C4 (ilk deney) | kaldı | kaldı | geçti |
| N6 | C4 ortalaması (ilk deney) | negatif | negatif | geçti |
| havuz normal | ilk iki çiftte yavaş yol | hızlı yolla aynı | aynı | geçti |
| N1 | C2: yanlış geçme | en çok 38 | 15 / 500 (Wilson üst sınırı 0,0453) | geçti |
| N1 | C4: yanlış geçme | en çok 38 | 19 / 500 (Wilson üst sınırı 0,0547) | geçti |
| N1 | K: yanlış geçme | en çok 38 | 6 / 500 (Wilson üst sınırı 0,0230) | geçti |
| N1 | ana iddia ya da K: yanlış geçme | en çok 38 | 12 / 500 (Wilson üst sınırı 0,0381) | geçti |
| N1 | C2: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = -0,8580 (500000 çift) | geçti |
| N1 | C4: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = -0,0536 (500000 çift) | geçti |
| N1 | K: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = -1,1409 (500000 çift) | geçti |
| havuz n1 | ilk iki çiftte yavaş yol | hızlı yolla aynı | aynı | geçti |
| N5 | K: yanlış geçme | en çok 38 | 21 / 500 (Wilson üst sınırı 0,0594) | geçti |
| N5 | K: yan yatma | mutlak değeri en çok 4 | ortalama / standart hata = 0,1183 (500000 çift) | geçti |
| N5 | özdeşlik: güvenilirliklerin farklı olduğu dalda K = 0 | her çiftte tam | bozulan deney: 0 / 500 | geçti |
| havuz n5 | ilk iki çiftte yavaş yol | hızlı yolla aynı | aynı | geçti |
| B1 | özdeşlik: sayım dereceleri ile r aynı G ve Δ | her çiftte tam | bozulan deney: 0 / 1 | geçti |
| B1 | C2 (ilk deney) | geçti | geçti | geçti |
| B1 | C4 (ilk deney) | geçti | geçti | geçti |
| havuz b1 | ilk iki çiftte yavaş yol | hızlı yolla aynı | aynı | geçti |
| P1 | ham G (ilk deney) | geçti | geçti | geçti |
| P1 | K (ilk deney) | geçti | geçti | geçti |
| havuz p1 | ilk iki çiftte yavaş yol | hızlı yolla aynı | aynı | geçti |

## Havuzlar

| Havuz | Deney | Uygun çift | Atılan çift | Süre (s) |
|---|---|---|---|---|
| normal | 500 | 500000 | 0 | 16729 |
| n1 | 500 | 500000 | 0 | 16633 |
| n5 | 500 | 500000 | 0 | 14431 |
| b1 | 1 | 1000 | 0 | 47 |
| p1 | 1 | 1000 | 0 | 196 |

Gerçek güvenilirlikler (normal havuz, 500000 çift): ortalama G = 0,1500, ortalama Δ = 0,1201.
