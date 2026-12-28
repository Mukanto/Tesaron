# Astra'nın v0.8 raporunu okuması ve yanıtlarım (2026-12-28)

İş: `isler/v08_rapor`, tek çağrı, GPT-6.3 Astra, yüksek efor, 20.28–20.31. Yargısı: "Ready after the named repairs." Hesap hatası bulmadı; iki hükmü de sonuçların desteklediğini yazdı. Kayıtlar, testler, eşik, hüküm ve basılan cümleler değişmedi.

| Bulgu | Önem | Yanıt |
|---|---|---|
| F01 "yarısı" sözü iki belirli ortalamaya ait, genel bir "fayda" değil | büyük | Kabul. §1, README, LIMITATIONS ve About yeniden yazıldı: ölçüler, düzeyler ve verilen bilgiler adıyla |
| F02 seçim yeterince açık değil (S-13 v0.7'den, iddialar keşiften seçildi) | büyük | Kabul. §1 ve README'ye seçim maddesi; %92'lik tahmin rapordan çıktı (PREREG §2'de duruyor); iki 0,540 ayrıldı |
| F03 yeniden hesabın kapsamı eksik anlatılmış | büyük | Kabul. AUC'ler yalnız M ve Δ üzerinden karşılaştırıldı; ajanın ikinci hesabındaki 10⁻⁹ fark; ortak parçaları denetleyen üç örnek |
| F04 dosya sayımı bir kural ihlaliydi; ajanın iki küçük olayı yazılmamış | büyük | Kabul. Üçü de §8'de. v0.7'deki iki salt hatasının yinelenmediği cümlesi kaldı, çünkü arama kaydı var |
| F05 "etki yok" fazla; v0.7 karşılaştırması ve derece aralığı kaynaklarda yok | büyük | Kabul. Aralıklar olduğu gibi yazıldı, karşılaştırma silindi. En düşük iki derece (0,340 ve 0,084) kestiricilerin zayıf yanını gösterdiği için §4'te, kaynağı belirtilerek kaldı |
| F06 bağımsızlık koşullu; S-14'ün durma kuralı yanlış özetlenmiş | küçük | Kabul |
| F07 alt sınırlar yukarı yuvarlanmış; "tek çiftler" sözü yanlış nesneyi anlatıyor | küçük | Kabul. t sütunu kaldı: değerler `RESULT.json`'da ve yeniden hesapta aynı |
| F08 "gerçek kaynaklara taşınmaz" da sınanmadı; başka platformda kayıtlar farklı olabilir | küçük | Kabul |
| F09 işletim bilgileri Astra'ya verilen metinlerde yok | küçük | Kısmen. Başlığa "ekibin kendi anlatımı" cümlesi kondu. Bilgiler silinmedi: hepsinin kaydı var, çoğu paketle yayımlanacak. README'nin eski sürümlerle ilgili maddeleri daha önce yayımlanmış kayıtlara dayanıyor |

Silme önerilerinden tekrar eden alt sınırlar, tahmin ve v0.7 karşılaştırması silindi, "Not claimed" kısaltıldı. Süre bilgisi, yineleyecek kişiye yararlı olduğu için kaldı.
