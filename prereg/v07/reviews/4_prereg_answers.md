# Astra'nın ön kayıt okuması: bulguların karşılığı (2026-12-27)

İş: `isler/v07_onkayit` (tek çağrı, yüksek efor, TEMİZ). Yazarın onayı: "taslağı Astra okusun". Astra'nın son satırı: "Ready after the named repairs". Düzeltilmiş metin: `PREREG_v0.7_taslak2.md` (taslak 1 değişmeden duruyor).

| Bulgu | Önemi | Karşılık |
|---|---|---|
| F01 sonuç görüldükten sonra onarım bir seçim yoluna dönüşebilir | engelleyici | **Kabul.** §9: "görülmüş" tanımlandı (bir kişi ya da ajan bir çift değerini, özeti ya da geçti/kaldıyı görmüşse). Ondan sonra kaydı, testi ya da kararı değiştiren düzeltme gerekirse doğrulayıcı hüküm yok. Yeniden hesap programının kendi hatası düzeltilebilir |
| F02 karar aritmetiği yönetici metinde eksik | engelleyici | **Kabul.** §4: geçme koşulu tam formülle; atılan çiftte kullanılacak kritik değerler dondurulan `critical.py`'de (serbestlik derecesi 989–999). Kodla karşılaştırıldı: aynı kural |
| F03 salt'ın ve takvimin kodlaması belirsiz | engelleyici | **Kabul.** §8: bayt biçimleri, iki geliştirme tohumu, koşudan önce salt ve `PLAN.json` özetlerinin yayımlanması. Kodla karşılaştırıldı |
| F04 tekrar, yeniden hesap ve yayın | büyük | **Kabul.** İki koşu da saklanır; ayrılık koşuyu durdurur; yeniden hesap yayından öncedir; 7 gün ilk hesaplanan çiftten sayılır; yarım kalan koşu da yayımlanır |
| F05 bir çifti yeniden hesaplamak için gereken tanımlar dağınık | büyük | **Kabul** (§4'e bir paragraf). Sınıf uyumunun merkez güncellemesi, yayılımı ve çökme eşiği şartnamenin §2.6'sında var; Astra o bölümü görmemişti |
| F06 "iyileştirdi" sözü C4'ten tek başına çıkmaz; K satırında olmayan bir "yarı" ölçütü | büyük | K satırı **kabul**. Ana cümle **olduğu gibi kaldı** (aşağıda) |
| F07 betimsel sonuçların tanımı dondurulmuyor; alt sınırın aralığı yazılmıyor | büyük | **Kabul.** Tanımlar `tables.py` ve `texts.json` ile dondurulur, hepsi yayımlanır. Ek A'nın üç satırına ortalamanın türü, aralık (−10…10) ve adım (0,0001) eklendi; adım kodla aynı |
| F08 kapının anlatımı fazla geniş | büyük | **Kabul.** Hızlı yolun kullanıldığı, tek deneylik satırlar ve oranlar yazıldı. Tek yönlü %95 Wilson sınırı yeniden hesaplandı: 38'de 0,0979, 39'da 0,1001 |
| F09 duyarlılık tablosu yalnız bir karışımı anlatır | büyük | **Kabul.** "0,60 ve üstünü dışlar" cümlem silindi; tam yarının sıfır hipotezine ait olduğu açık yazıldı |
| F10 bağımsızlık ve körlük sözleri | küçük | **Kabul**, kısaltılarak |
| Dışarıdan doğrulanamayanlar | — | **Kabul.** §8'e bir paragraf: tek çekiliş, önceden bakılmadığı, atlanan deneme olmadığı ve oturumların ayrılığı bizim beyanımızdır |

## Kabul edilmeyen: ana cümlenin yeniden yazılması (F06)
Astra, C4 geçerken Δ(L)'nin negatif olabileceğini söylüyor; bu ancak Δ(r)'nin ortalaması negatifse olur. Bu dünyalarda o ortalama 1.000.000 çiftte 0,120, 1.000 çiftlik bir koşuda standart hatası yaklaşık 0,0007. Koşuda da ölçülüp cümlenin yanında basılacak. Önerdiği cümle kısadır, ama "G" ve "Δ" harfleriyle konuşur; onaylı cümle ne ölçüldüğünü sözle anlatır. Koşul §5'e yazıldı.

## Kapsam
Ölçüt, eşik, N, düzeyler ve kod değişmedi; kapı sonucu geçerli.
