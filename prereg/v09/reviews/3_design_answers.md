# Astra'nın v0.9 tasarım okuması: bulguların karşılığı (2026-12-29)

İş: `isler/v09_tasarim` (tek çağrı, yüksek efor, TEMİZ). Astra'nın son satırı: "Ready for coding after the named repairs". Düzeltilmiş metinler: `PREREG_v0.9_taslak2.md`, `TASARIM_v0.9.md` (taslak 2); taslak 1'ler duruyor. Kendi yanıtlarım yanıt açılmadan yazılmıştı.

| Bulgu | Önemi | Karşılık |
|---|---|---|
| F1 Δ'dan N1 payını düşmek yanlış niceliği düşer | engelleyici | **Kabul.** Düşme satırı kalktı. Önerdiği 384 dağıtımlı karşılaştırma (Δ_P) alındı ve 1.000 keşif çiftinde hesaplandı: S-16'nın oranı 0,561 yerine 0,562, t 5,51 yerine 5,57. S-14'te pay eşit kaynaklarda +, asıl düzende −; itirazı ölçümle doğrulandı (`v09_kod/kesif_kosusu/blok_dagitim.txt`) |
| F2 uygun çiftlerde N1 ve N3'ün sıfırı tam değil | engelleyici | **Kabul.** Etkisi önemsiz (uygunsuzluk olasılığı en çok 10⁻⁵), ama ham G uygunluk istemiyor; artık bütün çiftlerde sınanıyor |
| F3 iki yolun yuvarlama farkında ne olacağı yazmıyor | engelleyici | **Kabul, metinde.** Kod zaten böyle çalışıyor: dereceler 10⁻⁸ içinde karşılaştırılır, puanlama kayıtlı derecelerle yapılır. Keşifte iki derece arasındaki en küçük fark 4,6·10⁻⁶ |
| F4 bazı kapı koşulları kodu değil beklenen sonucu sınıyor | büyük | **Kabul.** S-16'nın S-14 ve S-14R'den farkı, kopyanın S-14'e etkisi ve ham Δ bağlayıcı değil. Önerdiği dört özdeşlik eklendi; keşif kayıtlarında tutanı denetledim: S-14R 1.000 çiftin hepsinde iki sürümde aynı |
| F5 kapı yeterince belirli değil | büyük | **Kabul,** var olan koda göre: N7'de yazı-tura çift başına, karıştırma birimi de içerir; N6 sıraya göre ters çevirir; rapor sayısı n/(n+1). Kapı kalırsa tasarım dondurulmaz |
| F6 devralınan tanımlar bağlanmamış | büyük | **Kabul.** v0.7 şartnamesinin §§2–6'sı ve v0.8 tanımları yönetici metinlere eklendi; B'deki puan tanımı geri yazıldı. Ayrıntılı kayıt şeması ön kayda değil, koda ait |
| F7 ağırlık "olasılık" değil tahmin; cümleler | büyük | **Özü kabul, biçimi kısmen.** "Tahmin edilen olasılık" yazıldı; neyin baştan elverişli olduğu §1'de tek yerde. Hüküm cümlelerine kopyalamanın olasılıkla olduğu, çiftlerin sürdüğü ve yöntemin bu kopyalama için tasarlandığı girdi; hüküm yok cümlesi eklendi. G ve Δ harfleriyle konuşan uzun biçimi alınmadı: v0.7 ve v0.8'de onaylanan anlatım aynı ölçüyü anlatıyor. **Yazarın onayına** sunuldu |
| F8 öngörüler ve düzey için daha dar sözler | büyük | **Kabul.** İkinci öngörünün nasıl hesaplandığı yazıldı; %3,4'ün yalnız iki ölçü birden sınırdayken geçerli olduğu belirtildi |
| F9 "131 denetimin hepsi bozulursa" koşulu kanıtlanmamış | büyük | **Kabul, haklı.** Bozulan denetim üyelere 1 hata olasılığı vermez. Cümle çıktı, B ekine düzeltme yazıldı |
| F10 betimsel tanımlar | küçük | **Kısmen.** Kısa bir tanım paragrafı eklendi; gerisi v0.8'in dondurulmuş `tables.py`'sindeki gibi. Oranın alt sınırı kaldı: dondurulmuş kod onu testin tersinden, ispatıyla hesaplıyor |

## Kendi yanıtlarımla karşılaştırma
- P3'ün tartışılır olduğunu ve payın yalnız eşit kaynaklarda ölçüldüğünü önceden yazmıştım. F2'yi ve F9'u görmemiştim.

## Kapsam
İddia, eşik, düzey (0,04), kestirici, N ve hükmün koşulu değişmedi. Yazara sorulacak: hüküm cümleleri.
