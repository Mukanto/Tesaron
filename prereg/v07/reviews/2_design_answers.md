# Astra'nın değerlendirme tasarımı incelemesi: karşılıklar (2026-12-27)

İş: `isler/v07_degerlendirme` (yüksek efor, durum TEMİZ). Kendi yanıtlarım önceden yazıldı (`KARSILASTIRMA_KURALI.md`). Yeniden üretimler: `denetim_betikleri/astra_bulgulari.py`.

| Bulgu | Önem | Sınama | Karşılık |
|---|---|---|---|
| F01 değişkenlik ölçümü "hiç hesaplanmayacak" sözünü bozuyor | engelleyici | söz benim görev metnimdeki fazla geniş cümleydi; yazarın 4. kararı değişkenliğe izin veriyordu | yine de haklı yön: ölçüm tümüyle kalktı (§8) |
| F02 0,05 kesin değil, nominal | engelleyici | örnek doğru: ortalaması 0 olan dağılımda geçme olasılığı 0,134 | "nominal" yazıldı; sıfır varyansta test geçmez. Sınırlı ortalama testi alınmadı: güç kaybı ve okura yabancı |
| F03 öğrenilen derecelerin taşınması sınanmıyor | büyük | iki ad yer değişince G'nin %71'i kalıyor, P1 geçer | §5 (kendi bulgum olan sızıntı denetimiyle birlikte) |
| F04 ölçekler doğru, sözler belirsiz | büyük | kendi yanıtımla aynı | sözler düzeltildi |
| F05 oranın alt sınırı her zaman sınır değil | büyük | doğru; payda anlamlıyken 732 denemenin hiçbirinde bozulmadı, ispatı da var | koşul eklendi, sınır kaldı |
| F06 kapıdan geçen sekiz hata | büyük | mantıkla doğrulandı | bozuk kod 19–26, mutlak değerler |
| F07 özdeşlik, beklenti ve güç hedefi karışık | büyük | kendi N7 yanıtımla aynı; N6'da C4'ün eksilisi özdeşlik değil | tabloya "Türü" sütunu |
| F08 standart sapmalar bilgi sızdırır | büyük | örnekler doğru | F01 ile birlikte kalktı |
| F09 zayıf puanlar, kesin eşitsizlik | büyük | **gerçek hata: 4 dünyanın 3'ünde AUC_D farklı** (yazı-tura etiketlerle) | §2 düzeltildi; koşu bu hâliyle ilk çiftte dururdu |
| F10 N yalnız X'ten bulunamaz; öneri X = 0,75, N = 250 | büyük | formül doğru | N = 1.000 sabit; süre ölçüldü, sınır 250 değil |
| F11 kapı gereğinden ağır | küçük | doğru | 1.000 yerine 500 deney; N4 kalktı; T, B1, N6, P1 tek deney |

**Alınmayanlar:** F02'nin ikinci yolu; F05'te silme (koşulla kesinleşiyor ve okurun asıl sorusunu yanıtlıyor); toplu AUC'nin silinmesi (planın dürüstlük denetimi: bileşen içi iyileşirken toplu sıralama kötüleşebilir); C1'in silinmesi (yazarın 2. kararı).
