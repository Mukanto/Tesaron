# Astra'nın v0.9 raporu okuması: bulgular ve yanıtlar (2026-12-30)

Tek çağrı, yüksek efor (`isler/v09_rapor`). Son söz: "Ready after the named repairs." Hükümde, donmuş Türkçe cümlede, çevirisinde ve ana tahminlerde uyuşmazlık bulmadı. On bulgunun onu kabul edildi (ikisi küçük değişiklikle). Değişiklikler yalnız metindedir: kayıt, sınama, eşik ve hüküm aynı.

| # | Ağırlık | Bulgu | Yapılan |
|---|---|---|---|
| F1 | büyük | §1 ve About, S-16F'nin bu kopyalama için tasarlandığını ve kopyaların kurallara girmediğini söylemiyor | §1, README ve About yeniden yazıldı; "claim is supported" sözü kaldı, çünkü hüküm budur |
| F2 | büyük | S-14RF'nin t değerleri ikinci bir hüküm gibi okunuyor; "largest single step" karşılaştırmaya bağlı; S-14F'nin de yarıyı aştığı gizli kalıyor | t değerleri ve "largest" silindi; S-14F §1'e, README'ye ve LIMITATIONS'a eklendi |
| F3 | büyük | Δ_P ve kapı sonucu "çift bilgisi önemsiz" izlenimi veriyor | iki sayının bunu ölçmediği yazıldı |
| F4 | büyük | "copies inside the rule checks are not tested" yanlış: geliştirmede denendi | "explored during development", doğrulayıcı sınaması yok |
| F5 | büyük | sonuçtan sonra yazılan ölçütün ağırlığı ve ajanın notundaki uyumsuzluk açık değil | §8/1 ve §8/3 yeniden yazıldı |
| F6 | büyük | %47, kopyasız dünyaların değil kopyalı dünyalardaki kopyacısız çiftlerin sayısı | düzeltildi (benim hatam: cümle yanlış yerdeydi, sayı doğru) |
| F7 | küçük | "below chance", "tells nothing", D'nin payı fazla iddialı; 0,057 basılan çıktıda yok | düzeltildi, 0,057 silindi |
| F8 | küçük | "confirm that performance" eşiğe göre olmalı; düzey nominal | düzeltildi, %4,5 ve %4,4 yazıldı |
| F9 | küçük | A ile B'nin ortak yanları eksik; kopyalama payı bir olasılık; iki yolun ortak yanları | düzeltildi |
| F10 | küçük | çalışma tarihçesi ekibin beyanı; AVX-512 sözü desteksiz | açılış ve §9-10 düzeltildi; işlemci sözü v0.8 raporuna gönderiyor, dondurma öncesi yedi çiftlik deneme yazıldı |

**Alınmayan küçük öneri:** §4'teki "Not claimed" listesini tek cümleye indirmek. Raporu tek başına okuyan için liste kaldı.
