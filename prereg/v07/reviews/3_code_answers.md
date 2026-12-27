# Astra'nın kod okuması: bulguların karşılığı (2026-12-27)

İş: `isler/v07_kod_okuma` (tek çağrı, yüksek efor, TEMİZ). Yeniden üretim: `denetim_betikleri/astra_bulgulari_2.py`, `suclanan_iki_yol.py`. Astra'nın son satırı: "not ready".

**Özü:** Astra C2, C4 ve K'nin hesabında, kritik karşılaştırmada, aralıklarda ve öğrenmeye sızmada hata bulmadı. Ciddi bulguları koşunun yönetimiyle ilgili. Kabul edilen düzeltmelerin hepsi kapının yüklemediği dosyalarda (`kosu.py`, `study.py`, `tables.py`, `texts.json`); kapı süreci bunları yüklemiyor (yüklenen modül listesiyle denetlendi), bu yüzden kapı sonucu geçerli kalır.

| Bulgu | Astra'nın önemi | Karşılık |
|---|---|---|
| F01 kayıttaki bir sayı elle değiştirilirse hüküm değişir | engelleyici | **Doğru, yeniden üretildi** (altı K değeri değişince K geçiyor). Kabul: birleştirmede her kaydın iç tutarlılığı denetlenir (C2, C4, K, Δ, M kendi parçalarından; uygunluk sayımlardan). Ayrıca kural: hüküm, `yinele` bütün koşuyu bayt bayt aynı bulmadan yayımlanmaz. Ayrı korunan özet defteri eklenmedi: `yinele` ve bağımsız yeniden hesap daha güçlü |
| F02 dondurulmuş deponun kullanılan dosyaları sabit değil; plan alanlarının bir kısmı denetlenmiyor; tuz plandan okunuyor | engelleyici | **Doğru; ilk kısmı biliyorduk.** Kabul: her süreç o dosyaların özetini ve gerçekten yüklenen konumu denetler; planın bütün sabitleri denetlenir. Tuz ve plan özeti koşudan önce herkese açık yazılır (ön kayıt) |
| F03 durma işareti birleştirme sırasında yeniden bakılmıyor; `yinele` karşılaştırmadan önce yazıyor; eksik kayıt durdurmuyor | engelleyici | İlk ikisi **kabul**. Üçüncüsü **ret**: hesap belirlenimlidir, aynı çift yeniden hesaplanınca aynı baytlar çıkar; eksik kaydı tamamlamak seçim yaratmaz. Tasarım §4'ün sözü değişmeli (aşağıda, 1) |
| F04 mühür, hesabı değil açmayı engelliyor | engelleyici | **Doğru, kod değişmiyor.** Hesap yolunun gerçek normal çiftte çalıştığını koşudan önce sınamak gerekiyor; testler 20 (tam pakette 100) tanı çiftinde bunu mühürlü olarak yapıyor ve hiçbir değer basmıyor. Kuralın sözü fazla geniş (aşağıda, 2) |
| F05 uygunluk yalnız hızlı yoldan | büyük | Kapıdaki 500.000 normal çiftten hiçbiri elenmedi, yani boşluk pratikte açılmıyor. Yine de ucuz: `study.py` elenen bir çiftin ifade kümesini genel yoldan da kurar ve karşılaştırır. **Kabul** |
| F06 ikinci hesapların bağımsızlığı | büyük | Çoğu **ret**, kanıtla: biçimler, dondurulmuş puanlayıcıyla 18 dünya × 3 rastgele derece vektöründe her ifadede aynı (Astra'nın örneğindeki hata burada görünür); AUC'nin ikinci yolu dondurulmuş `tie_aware_auc`, elle örnekte üçüncü bir program da aynı. Suçlanan rapor listeleri koşuda karşılaştırılmıyor, yalnız dereceler; listeler önceden 9 dünyada iki kolla karşılaştırıldı, 18'de 18 aynı; tasarım §7'nin sözü değişmeli (aşağıda, 3). `no_class` ilk 100 çiftte: bilerek seçilmişti, betimsel |
| F07 C4 geçerken Δ(L) negatif olabilir | büyük | Mantıkça **doğru**, bu dünyada olamaz: gerçek güvenilirliklerin ortalaması 500.000 çiftte G 0,150, Δ 0,120. Bu durumda C4 ancak Δ(L) yaklaşık 0,06'yı aşarsa geçer. Ortalamalar cümlenin yanında basılıyor. Kod değişmiyor, ön kayıt bu iki sayıyı yazar |
| F08 hüküm verilmeyen durumda p basılmıyor; sayım toplamı denetlenmiyor | büyük | Toplam denetimi (uygun + atılan = 1.000) **kabul**. p'nin basılması **ret**: 11 çiftin elenmesini gerektirir, 500.000'de 0 elendi |
| F09 oranın alt sınırı ±10'da kesiliyor, adımı yazılmıyor | küçük | Aralık kalır; metin adımı ve aşağı yuvarlamayı söyler. **Kabul (metin)** |
| F10 etiketler | küçük | Metin önerilerinin çoğu **kabul**, son söz yazarın (ön kayıtla birlikte). Yalnız rapor sayısının G'si tabloya girer. Aynı kaynağın aynı ifadeyi iki kez bildirmesi 504.000 ifadede 0. Sıfır varyanslı aralık metni **ret** (oluşamaz) |

## Onaylı tasarımda değişen üç söz (yazar onayladı, 2026-12-27: "Üç cümleyi onaylıyorum; sürücü temizse duyarlılık tablosu ve ön kayıt taslağına geç"; tasarıma işlendi)
1. **§4, madde 4:** "Bir çift kaydı eksik ya da yinelenmişse" yerine "Bir çift kaydı yinelenmiş ya da kendi içinde tutarsızsa. Eksik kayıtla birleştirme geri çevrilir; eksik çift aynı tohumla hesaplanır."
2. **§8:** "dondurmadan önce normal dünyalarda L ile doğruluk hiç bir araya gelmez" yerine "dondurmadan önce normal dünyalarda L ile doğruluktan hesaplanan hiçbir değer görülmez, basılmaz ya da kaydedilmez. Testler hesap yolunu tanı çiftlerinde (olağan pakette 20, tam pakette 100) mühürlü nesneyle dener ve yalnız iki yolun aynı olup olmadığını söyler."
3. **§7, ilk satır:** "suçlanan raporlar, dereceler" yerine "dereceler (suçlanan rapor listeleri önceden, tanı dünyalarında karşılaştırıldı)".

Ölçüt, eşik, N ve düzeyler değişmiyor.

## Durum
Kabul edilen düzeltmeler 2026-12-27 14.00'te kodlayıcıya verildi (yalnız `kosu.py`, `study.py`, `tables.py` ve testleri).
