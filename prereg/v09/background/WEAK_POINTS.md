# v0.9'un en zayıf noktaları: iki çözüm, karşılaştırma ve öneri (2026-12-29)

**Durum:** araştırma ve öneri. Hiçbir tanım değişmedi, hiçbir onay verilmedi. Sıra: Astra'nın bağımsız çözümü (`isler/v09_zayif`), benimki onun yanıtı açılmadan (`COZUM_Claude.md`), ortak sınav (`YARISMA_kurallari.md`, `YARISMA_sonuc.txt`), Astra'nın benimki için görüşü (`isler/v09_zayif2`).

## 1. İki çözüm

| | Astra | Claude |
|---|---|---|
| Asıl öneri | **Dünyayı dönüştür:** kopyaları, her şeyi koruyarak kural denetimlerinin içine taşı | **Yöntemi düzelt (F):** bir sınıf olgusu 14 denetimde kullanılır; hepsinde birden doğru ya da yanlış sayılmalı |
| İkinci öneri | Ağırlıkta "belki bağımsızdır" olasılığını ortala | – (aynı formülü oyuncakta denemiş, bırakmıştım) |
| v0.9 için ilk sözü | S-16 ile olduğu gibi bitirin | S-16F'yi yeni çiftlerde yazılı kuralla seçime sokun |
| **Benimkini gördükten sonra** | **"Önceki önerimi değiştiriyorum, F alınsın"** | – |

## 2. Ortak sınav: 500 yeni çift, kurallar önceden yazıldı

Gerçek güvenilirliğe oran, G / Δ:

| Yöntem | v0.9 düzeni, kopya var | v0.9 düzeni, kopya yok | Kopyalar kurallarda | Aynısı, kopya yok |
|---|---|---|---|---|
| S-14R (yalnız kurallar) | 0,478 / 0,475 | 0,476 / 0,473 | 0,548 / 0,545 | 0,586 / 0,591 |
| S-16 | 0,519 / 0,516 | 0,542 / 0,544 | 0,584 / 0,583 | 0,649 / 0,654 |
| S-16, ortalamalı ağırlık (Astra) | 0,513 / 0,513 | 0,541 / 0,542 | 0,582 / 0,583 | 0,649 / 0,653 |
| S-14R + F | 0,581 / 0,575 | 0,579 / 0,574 | 0,636 / 0,635 | 0,691 / 0,691 |
| **S-16 + F** | **0,629 / 0,628** | **0,647 / 0,647** | **0,664 / 0,663** | **0,741 / 0,742** |

- F iki kuralı da geçti; sekiz karşılaştırmanın en küçüğünde kazancı referansın %8'i.
- Astra'nın ağırlığı kendi kuralını geçemedi.
- F'nin formülü, bütün hata örüntülerini sayan hesapla 200 örnekte aynı; Astra da türetimi doğruladı.

## 3. S-16'nın durumu değişti
Seçildiği çiftlerde 0,559 / 0,561, yeni çiftlerde 0,519 / 0,516. Yarıya göre t yalnız 1,1 ve 0,9; ön kayda girme sınırımız 3'tü. "%99 geçer" öngörüsü geri çekilir. Eski ve yeni çiftler birlikte %94, yalnız yeniler %38; ikisi de kesin değil. Astra aynı görüşte.

## 4. Zayıf noktaların son durumu

| Zayıf nokta | Sonuç |
|---|---|
| 1 Kopyalar kurallara girmiyor | Girince bütün yöntemler iyileşti. Ama Astra uyardı: fazladan denetim de geliyor, kopyanın zararı büyüyor (S-16'da G'de 0,02'den 0,07'ye). Nokta küçüldü, kapanmadı → **v0.10'un ana sorusu** |
| 2 Yalnız bu tür kopya | Oyuncakta F ile grup kopyası 0,63, ortak yanılma 0,60. Gerçek üreteçte denenmedi → v0.10 |
| 3 Sonuç bekleniyor | Yeni çiftlerde seçim ve dürüst öngörü; tam çözümü v0.10'un yeni dünyaları |
| 4 Kopya yokken geride | F ile 0,54 → 0,65. S-14 + F orada hâlâ önde (0,70) |
| 5 Eşiğin çoğu kurallardan | F ile kurallar tek başına 0,58. **Kopyayı hafifletmenin kendi payı 0,05**; raporda ayrı gösterilmeli |
| 6 ρ, D için en iyi değil | Ölçülen fark %1'in altında. Astra: kuramsal sınır yine de durur, metinde kalsın |
| 7 Gerçek veri | Açık. Yayınlar az sayıda etiketli ifadenin çok şey değiştirdiğini söylüyor → v1.0 yolu |

## 5. Astra'nın benim çözümüme itirazları ve karşılığı

| İtiraz | Karşılık |
|---|---|
| Üçüncü kez sonuçlara bakıp iyileştiriyoruz | **Haklı.** Bu yüzden v0.9 için son aday; bundan sonra yeni aday yok |
| Kazancın çoğu kopyadan değil, tekrarlanan olgudan geliyor; yanıltıcı sunulabilir | **Haklı.** S-14R + F ve S-14 + F karşılaştırma kolu olur |
| "Kopyanın kurallara girmesi sorun değil" sözüm fazla güçlü | **Haklı,** düzelttim (§4, 1. satır) |
| Yanlış bir ilk tahmin doğru olguyu yanlış gösterip kendini besleyebilir | **Kabul.** Başlangıca duyarlılık ve yakınsama kapıda raporlanır |
| Dört varlık aynı anda yanılıyor; F bunu bilmiyor | Bilerek: grup bilgisi sisteme verilmiyor. Metinde yazılır |

## 6. Öneri (Astra ile ortak)
1. **S-16F, v0.9'da S-16'nın yerine son bir seçime girer.** Tanım ve kural önce yazılır; 1.000 yeni çift bir kez koşulur. S-16F iki ölçüde %1 payla iyi olmalı ve yarıya göre t ≥ 3 vermeli. Seçilmezse S-16 aynı çiftlerde t ≥ 3 vermeli; o da vermezse ön kayıt yazılmaz.
2. **İddia, eşik, düzey, N ve dünyalar değişmez.** Kapıya S-16F'nin eşitlikleri, karşılaştırmaya S-14R + F ve S-14 + F eklenir.
3. **%99 öngörüsü kalkar;** yerine yeni çiftlerin sonucu yazılır.
4. **Astra'nın dönüşümü** bu 500 çiftin sonucuyla v0.9 raporunda arka plan olarak yayımlanır, v0.10'un ana sorusu olur.
5. **v0.8'in hükmü değişmez:** S-14'ün tanımı yayımlandığı gibiydi. Raporda bu yaklaşıklığın bulunduğu not edilir.

## 7. Yayınlar
- [Berti-Equille 2026](https://www.alphaxiv.org/abs/2611.04805): bağımlılığı hafifletmek, en güçlü grup bağımlıysa zarar verir; etiketsiz ayırt edecek bir ölçü bulunamamış.
- [Rühling Cachay ve ark. 2021](https://arxiv.org/abs/2106.10302): gereğinden çok bağımlılık modellemek hiç modellememekten kötü olabilir.
- [Li ve ark. 2015, derleme](https://arxiv.org/abs/1505.02463): kopyanın asıl izi ortak yanlışlardır. Bizde ortak yanlış ancak kural denetimlerinde görülebilir; v0.10 için yön.
