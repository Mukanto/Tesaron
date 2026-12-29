# v0.9 seçim koşusu: sonuç (2026-12-29)

**S-16F seçildi ve ön kayda girebiliyor.** 1.000 yeni çift bir kez hesaplandı (tohum 0–999, `diagnostic`, `v09-select/`); hepsi uygun, hiçbiri yeniden koşulmadı. Kural koddan ve çiftlerden önce yazılmıştı (`SPEC_v0.9_S16F.md` §4).

## Kural

| Adım | G | Δ | Gereken |
|---|---|---|---|
| 1. S-16F − S-16 − %1 pay | t = 6,88 | t = 6,94 | 1,646 |
| 2. S-16F − yarı | t = 13,82 | t = 13,61 | 3 |

S-16 da yarıyı geçerdi (t = 4,94 ve 4,67).

## Gerçek güvenilirliğe oranlar, G / Δ

| Yöntem | Kopya var | Kopya yok |
|---|---|---|
| S-13 | 0,494 / 0,473 | 0,620 / 0,580 |
| S-14 | 0,496 / 0,489 | 0,676 / 0,664 |
| S-14R (yalnız kurallar) | 0,512 / 0,510 | 0,514 / 0,509 |
| S-15C | 0,539 / 0,543 | 0,617 / 0,614 |
| S-15 | 0,540 / 0,537 | 0,596 / 0,592 |
| S-16 | 0,556 / 0,554 | 0,585 / 0,583 |
| S-17 | 0,577 / 0,570 | 0,640 / 0,631 |
| S-14F (olgu düzeltmesi, her uyuşma sayılır) | 0,546 / 0,539 | **0,716 / 0,705** |
| S-14RF (olgu düzeltmesi, yalnız kurallar) | 0,603 / 0,603 | 0,605 / 0,601 |
| **S-16F** | **0,633 / 0,635** | 0,660 / 0,659 |

## Dürüstçe söylenmesi gerekenler
- **Yalnız kuralları kullanan S-14RF de yarıyı rahat geçiyor** (t = 10,9 ve 10,4). Ana iddia geçse bile uyuşmayı hafifletmenin katkısını tek başına göstermez. O katkı 0,031 / 0,032 (t = 6,8 ve 6,8).
- **Kopya yokken S-14F daha iyi** (0,056 / 0,046 fark).
- **Kopyanın zararı sürüyor:** S-16F kopyasız sürüme göre G'de 0,0079, Δ'da 0,0045 geride (t = −11,9 ve −8,4).
- 1.000 çiftin 329'unda en az bir derece ½'nin altında; gerçek güvenilirlikler en az 0,58.
- Bağımsız çiftlerin %45'i de haksız yere hafifletiliyor (S-16'da %46).
- **Çözüm tek değil:** yineleme 3/4 yerine 0,55'ten başlatılınca 160 çiftin 49'unda başka derecelere varıyor; 0,95'ten 1'inde, 0,55–0,95 arası rastgele başlangıçlarda 7 ve 5'inde. Tanım 3/4'ü sabitliyor, değişmez.

## Denetim
- 20 çiftte (0, 50, …, 950) kendi programım 1.800 değerin hepsini aynı buldu; özet ancak bundan sonra üretildi (`bagimsiz_20_cift.txt`).
- Kuralı ve tabloyu ham kayıtlardan ayrı bir betikle saydım, aynı (`bagimsiz_sayim.txt`; betik sonuç görülmeden yazıldı).
- Kod özetleri koşudan önce ve sonra aynı (`KOD_OZETLERI.txt`). Koşu 32 dakika sürdü, kesilmedi.
