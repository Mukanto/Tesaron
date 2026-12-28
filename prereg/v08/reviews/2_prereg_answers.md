# Astra'nın v0.8 ön kayıt okuması: bulguların karşılığı (2026-12-28)

İş: `isler/v08_onkayit` (tek çağrı, yüksek efor, TEMİZ). Astra'nın son satırı: "Ready after the named repairs". Düzeltilmiş metinler: `PREREG_v0.8_taslak2.md`, `SPEC_v0.8_estimators.md` (taslak 1'ler duruyor).

| Bulgu | Önemi | Karşılık |
|---|---|---|
| F1 salt çekildikten sonra onarım izni, "dur" kuralıyla çelişiyor | engelleyici | **Kabul.** Çekilişten sonra dondurulmuş hesap ve takvim değişmez; değişmesi gerekirse bu sürümden doğrulayıcı hüküm çıkmaz. v0.7'de yazarın onayladığı kuraldan daha sıkı olduğu için **yazarın onayına** sunuldu |
| F2 S-14'ün sayısal tarifi eksik | engelleyici | **Kabul**, koddaki gerçek işlemle: her üyelik ayrı sayılır; `(fsum(1 − w) + 1) / (n + 2)`; durma dokuz q'nun hepsine bakar; derece, `q · 10⁹` çarpımının (binary64) en yakın tam sayısıdır. Astra'nın yuvarlama önerisi koddan farklıydı, kod esas alındı |
| F3 devralınan tanımların sınırı | büyük | **Kabul.** B'deki puan tanımı (dayanakların en büyüğü, öncüllerin en küçüğü), uyuşma kuralının tek ayrığı, uygun olmayan çiftte neyin karşılaştırıldığı ve kabul denetiminin yeri yazıldı |
| F4 "beklenen fark" için daha güçlü gerekçe var | büyük | **Kabul.** Her derece 1/121 ile 120/121 arasında; düşük üyelikler 0,0078'in altında, yüksekler 0,9992'nin üstünde. Kendi hesabımla doğrulandı: 1/121 = 0,00826, sınır 0,00779. Keşifte en küçük derece 0,077 |
| F5 ana iddia ve basılan cümle | büyük | **Özü kabul, biçimi değil.** Cümle artık Δ'nın ne olduğunu söylüyor; bunun için yazarın v0.7'de onayladığı anlatım kullanıldı, çünkü ölçü aynı. Astra'nın "G" ve "Δ" harfleriyle konuşan ortak girişi alınmadı. "Yumuşatılmış pay" eklendi. **Yazarın onayına** sunuldu |
| F6 ikinci iddia gerçek güvenilirlikleri biliyormuş gibi | büyük | **Kabul.** Cümle "kendi tahmin ettiği güvenilirliklerle" diyor ve yarı eşiğinin bu kestirici için sınanmadığını ekliyor. **Yazarın onayına** sunuldu |
| F7 N8 iki farklı kestiricinin eşitliğini sınamaz | büyük | **Kabul.** Okumadan önce kendi yanıtlarıma da yazmıştım. N1'de ortalamanın neden tam sıfır olduğu şartnameden (§6.1, §7.3) gösterildi |
| F8 v0.7'nin açıklaması ve varsayımlar fazla kesin | büyük | **Kabul.** "S-13, S-12'den iyidir" betimseldir, bu koşu onu sınamaz |
| F9 %98 ve %92'nin niteliği, §7'nin okunuşu | büyük | **Kabul.** Kaydırmanın sabit eklemeyle yapıldığı ve çiftlerin birlikte çekildiği hesap programından doğrulandı |
| F10 yakınsama cümleleri, "yalnız elle örnek" | küçük | **Kabul.** Kapının yüklediği `weighted.py`'nin açıklama satırında eski söz duruyor; dosya değişirse kapı yeniden gerekir, o satır hiçbir hesaba girmez |

## Kendiliğimden eklenen
Keşfin ilk başlatılışının 720 çiftten sonra durduğu taslak 1'de yazmıyordu. Eklendi; o 720 çiftin değerleri ikinci koşununkilerle birebir aynı (2026-12-28'de karşılaştırıldı).

## Kapsam
İddia, eşik, düzeyler, kestiriciler, N ve kapının yüklediği 14 dosya değişmedi; kapı sonucu geçerli.
