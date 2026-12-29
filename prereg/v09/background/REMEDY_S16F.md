# v0.9'un zayıf noktaları: benim çözümüm (2026-12-29, Astra'nın yanıtı açılmadan yazıldı)

## 1. Bulgu: sorun kopyadan çok, sınıf olgularının sayılışında

Tesaron'un sınıf olgusu ("bu varlık c1 sınıfında") A dünyasında 14 ayrı kural denetimine girer. S-14 ailesi (S-14, S-14R, S-16, S-17) bu olguyu her denetimde yeniden yanılabilir sayar. Oysa tek bir olgu ya doğrudur ya yanlıştır; 14 denetimin hepsinde aynı değeri taşır. Denetimler bu yüzden birbirinden bağımsız değildir ve kestirici bunu bilmediği için hem kanıtı kaçırır hem kaynakları haksız yere suçlar.

**Düzeltme (F):** her sınıf olgusu için tek bir olasılık. Önce bütün denetimlerinin birlikte söylediğinden olgunun yanlış olma olasılığı hesaplanır, sonra kaynakların hata olasılıkları bu olasılığa göre bulunur. Kapalı formül; rastgelelik, yeni ayar sayısı, üreteç bilgisi yok.

Olgu f, denetimleri k = 1…K, denetimin iki kaynağı i ve j, t = 2q − 1, z = +1 (tutuyor) ya da −1:
- Λ = Σ_k [ln(1 − z_k t_i t_j) − ln(1 + z_k t_i t_j)]; π_f = 1 / (1 + exp(−(Λ + ln((1 − q_c)/q_c)))).
- i'nin k'de yanılma olasılığı: (1 − π_f)·(1 − q_i)(1 − z t_j)/(1 + z t_i t_j) + π_f·(1 − q_i)(1 + z t_j)/(1 − z t_i t_j).
- q_c = (Σ_f (1 − π_f) + 1) / (olgu sayısı + 2). Geri kalan her şey S-14 ya da S-16'daki gibi.

## 2. Bulguya nasıl vardım? (oyuncak, yalnız G)

| Soru | Ölçüm | Yanıt |
|---|---|---|
| Kopya payları bilinseydi? | keşif çiftleri: 0,65 (S-16 0,56) | hafifletmede pay var, ama 40 ortak ifadeyle kopya payı kabaca kestirilebiliyor |
| En iyi yöntem aynı kanıttan ne çıkarır? | Bayes ortalaması 0,70 (S-16 0,54) | sınır veri değil, yöntem |
| Fark nereden geliyor? | sınıf olguları S-14'teki gibi sayılınca Bayes de 0,60 | büyük payı sınıf olguları |
| Dereceleri ½'nin altına indirmemek yeter mi? | 0,556 → 0,562 | **hayır**, denedim ve bıraktım |
| Belirsizliği ortalayan ağırlık (B16) | S-16 ile aynı | **hayır** |
| Olgu düzeltmesi (F), kapalı formül | S-16 0,556 → **0,631**, altı durumun hepsinde +0,06–0,08 | **evet** |

## 3. Zayıf noktalara etkisi (oyuncak, 400 dünya; önce → sonra)

| Zayıf nokta | Ne ölçtüm | Sonuç |
|---|---|---|
| 1 Kopya kurallara girmiyor | girdiği dünya: S-16 0,572 → 0,632 | kopyanın kurallara girmesi yöntemi bozmuyor; v0.9 bunu göstermiyor, sonraki sürüm göstermeli |
| 2 Yalnız bu tür kopya | grup 0,576 → 0,634; kopyasız ortak yanılma 0,529 → 0,599 | hepsinde yarının üstünde |
| 3 Sonuç bekleniyor | – | düzeltme bunu çözmez; stres dünyalarında önceden yazılmış okuma çözer |
| 4 Kopya yokken geride | 0,586 → 0,665; S-14 0,672 | arayı büyük ölçüde kapatıyor |
| 5 Eşiğin çoğu kurallardan | S-14R 0,513 → 0,583 | kuralların payı büyüyor; bu bir kusur değil, Tesaron'un asıl fikri |
| 6 ρ, D için en iyi değil | keşif çiftleri: kişisel güvenilirlikler 0,997 ve 1,001 | **sorun yok,** nokta düşer |
| 7 Gerçek veri | – | değişmez; gerçek veride de bir olgu birçok kuralda geçer, düzeltme orada da gerekir |

## 4. Önerim
1. **v0.9'a yeni aday olarak girsin,** ama sonucu görülmüş veriyle değil: S-16F'nin tanımı ve seçim kuralı yazılır, **yeni** 1.000 geliştirme çiftinde bir kez koşulur. S-16F'nin S-16'dan belirgin iyi olması istenir (G ve Δ'da, %1 payla, tek yanlı 0,05). Tutmazsa v0.9 S-16 ile olduğu gibi yürür.
2. **Kapsam büyümesin:** iddia, eşik, düzey, dünyalar, kapı düzeni aynı kalır; yalnız kestirici değişir.
3. **Stres dünyaları** (kurallara giren kopya, grup, ortak yanılma) v0.10'un sorusu olur.
4. **Birkaç etiketli ifade** ancak gerçek veride, v1.0 yolunda.

**Bedeli:** bir kodlayıcı turu, benim ikinci hesabım, yaklaşık 25 dakikalık koşu, tasarım ve ön kayıtta S-16'nın geçtiği yerlerin değişmesi.
**Vazgeçme sayısı:** gerçek üretecin eldeki çiftlerinde Δ oranı artmıyorsa (S-16F − S-16'nın t'si iki ölçüde 2'nin altındaysa) öneri düşer.

## 5. En güçlü itiraz
Bu, sonuçları gördükten sonra bulunan üçüncü iyileştirme (S-12 → S-13 → S-16 → S-16F). Her seferinde "bir düzeltme daha" demek sonu gelmeyen bir döngüdür. Yanıtım: bu bir ayar değil, modeldeki bir yanlışın düzeltilmesi; v0.8'deki S-14'ü de etkiler. Yine de v0.9'u olduğu gibi koşup bunu v0.10'a bırakmak da dürüst bir yoldur.
