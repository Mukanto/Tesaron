# Değerlendirme zincirinin kod denetimi (ana oturum)

## Parça 1: dereceler, puanlar, sıralama (2026-12-27): GEÇTİ
| Denetim | Sonuç |
|---|---|
| Beş modülün tamamı okundu | kusur yok; doğruluk ve güvenilirlik hiçbir işlevin girdisi değil |
| Kodlayıcının görmediği `v07_plan/ORNEK_AB.json` (`denetim_betikleri/parca1_denetim.py`) | üç kolun dereceleri, AUC'ler, diziliş ortalamaları (tablo ve sayım), M, Δ, G, C2, C4, K: hepsi tam kesir olarak aynı |
| Üretilmiş bir dünyada, uydurma derece ve yazı-tura etiketle: 120 rastgele dağıtım dondurulmuş puanlayıcıdan | ortalama tabloyla uyumlu, z = 1,09 |
| Kodlayıcının testleri | 43 yeni test; bütün paket 188 geçti, 9 atlandı; 15 bozuk biçimin hepsi yakalandı |

**Yanıtlanan sorular:** Δ'nın OR ve D payı bileşen farkıdır, Δ ikisinin ortalamasıdır. Asıl koşuda `tie_aware_auc` ayrıca çağrılır (parça 2). N5'in ikinci kuramı ve P1 için üçüncü, genel bir derece yolu (`topicwise`) aynı kodlayıcıya ek iş olarak verildi.
**Süre:** genel yol `rules` 12,7 s, `no_class` 8,4 s. Bu yüzden asıl koşuda `no_class` (yalnız betimsel) genel yoldan ilk 100 çiftte hesaplanacak; `rules` ve `no_rules` her çiftte iki yoldan.

## Parça 3: testler ve hüküm (2026-12-27): GEÇTİ
- Kodlayıcı iki yerde durdu, ikisinde de haklıydı. (1) Görevdeki 1e-12 sınırı donmuş `t_cdf`'nin kendi hatasından (en çok 1,83e-12) sıkıydı; 1e-11 yapıldı. Sonuç görüldükten sonra değişti, hükmü etkilemez: hüküm yalnız sabitleri kullanır. (2) Oranın alt sınırında sıfır varyans kuralı tek noktalık bir delik açıyordu; iki koşul eklendi, tasarım §3 düzeltildi.
- **44 kritik değerin hepsi üçüncü bir yolla doğrulandı** (`denetim_betikleri/kritik_deger.py`: sonlu trigonometrik toplam, 60 basamak): hepsi en yakın binary64.
- `verdict.py` ve `texts.json` baştan sona okundu. 60 rastgele kararda ve 41 oran sınırında kendi kapalı formülümle tek ayrılık yok (`denetim_betikleri/parca3_denetim.py`).
- Kodlayıcının 69 testi geçti, 12 bozuk biçim yakalandı. Sınırda 20.000 deneylik benzetim: yanlış ana iddia 0,0017, yanlış K 0,010, herhangi biri 0,012 (iki ana test bağımsızken; sınırlar 0,04 / 0,05 / 0,05).
- Plan §3'teki AUC'ler (OR olumlu, OR olumsuz, D) hükmün yanına eklendi.
- **Yazarın dondurmadan önce onaylayacağı metinler:** `texts.json` içindeki `"draft"` girişler (kalan testlerin cümleleri ve satır etiketleri).

## Parça 1'e ek: `topicwise` (2026-12-27): GEÇTİ
Kod okundu; S-12'nin tanımını bağlı parçalarda, normal kurama özgü varsayım olmadan uyguluyor. `general` ile 12 üretilmiş dünyada, S2 §9.4'ün yedi örneğinde ve 200 rastgele küçük kuramda aynı; `local` ile 30 dünyada aynı. Dünya başına 7–18 ms.

## Parça 2: çift değerleri ve mühür (2026-12-27): GEÇTİ
- Beş modül baştan sona okundu. `ORNEK_AB.json`: C2, C4, K ve dokuz AUC parçasının hepsi iki yoldan, bağımsız ifade listesinden hesapladıklarımla aynı (`denetim_betikleri/parca2_denetim.py`). Üretilmiş normal çift mühürlü dönüyor; pickle, izinsiz açma ve öğrenilen derecelerle açık hesap reddediliyor.
- **Okurken bulduğum açık:** N5'te sonuç açık dönüyordu ve kuralsız derecelerin G'sini de taşıyordu; bu G normal dünyalarla aynı dağılımda. Artık yalnız K dönecek. Kimse bu değerlere bakmadı, yazdırılmadı.
- Öbür değişiklikler: `no_class` için genel yolu kapatan parametre, kapı için dar hesap, eşit derecelerde sayımsız Δ = 0, tek çiftte çok vektör, hız.
- Mühür kazaya karşı korur, kasta karşı değil; ön kayda böyle yazılacak.
- **Beş değişiklik geldi ve denetimi yeniden geçti.** N5 yalnız uygunluk, sayımlar ve K döndürüyor. Üretim dahil çift başına N1 31 ms, N5 29 ms, normal dört vektörle 29 ms. Eşitlikli bir vektör 0,15 s ister; bu yüzden N2'de eşitlik 64 çiftten birinde yapılır.

## Parça 4: kapı (2026-12-27): GEÇTİ, henüz koşulmadı
- `gate.py` ve `kapi.py` baştan sona okundu. Normal havuz öğrenicileri hiç çağırmıyor; kayıtlarda izin verilenlerin dışında değer yok.
- 12 normal çiftte T, N2, N3, N6 ve N7'nin G ve C2'si kendi formülümle tam aynı (yalnız gerçek güvenilirlikler ve rapor sayısıyla). Yazı-tura, eşitlik oranı ve diziliş dağılımı beklenen gibi. Yapay veride sıfır geçiyor, 0,012 standart sapmalık kayma kalıyor (`denetim_betikleri/parca4_denetim.py`).
- Kodlayıcının 62 testi geçti; yedi kusurun yedisini kapı yakaladı.
- **Doğru kodun yanlışlıkla kalma olasılığı** (12 sayım ve 12 yan yatma satırı): yaklaşık %1.
- **Kabul edilen seçimler:** uygun çift sayısı kritik değer tablosunun altına düşen deney, satırını bırakır (en sıkı yorum); N2'nin eşitliği akıştan çekilen iki kaynakla yapılır; r, çiftin kendi vektöründen kurulur ve her çağrıda A, B ve çift arasında denetlenir.
- **Süre:** ölçülen çift süreleriyle üç süreçte 7–9 saat; tasarımdaki 4–5 saat iyimserdi.

## Parça 5: asıl koşunun sürücüsü (2026-12-27): GEÇTİ
- `study.py`, `tables.py`, `second/generator.py` ve `kosu.py` baştan sona okundu. İkinci üreteç, benim `bagimsiz_uretec.py`'mdeki mantıkla satır satır aynı.
- Kendi betiğim (`denetim_betikleri/parca5_denetim.py`): 1.000 tohumluk takvim ve core elle hesapla aynı; ikinci üreteç 12 normal tanı çiftinde `worldgen` ile bayt bayt aynı; altı N1 kaydında C2, C4, K, Δ ve M kendi parçalarından aynı çıkıyor; uydurma 1.000 kayıtta ortalamalar, oranlar ve hüküm girdileri tam, aralıklar yaklaşık hesabımla uyumlu; tanımsız parça sıfır sayılmıyor.
- Kodlayıcının bildirdiği: 76 test, 1.000 N1 çiftlik prova (492 s), sekiz bozuk biçim yakalandı.
- **İki ek iş yapıldı ve okundu (kapının okumadığı dosyalarda):** eksik kayıtla erken `birlestir` artık koşuyu durdurmuyor, yalnız geri çevriliyor; yinelenen kayıt yine durduruyor. İki geliştirme tohumuyla gerçek `study` çiftinin üretimi, kabulü ve sekiz tablosu testte denendi, iki üreteç aynı (hiçbir değer hesaplanmadan). 79 `ev5` testi ve `test_public.py` geçti. Kapının sabitlediği 27 dosya, ilk kapı kaydındaki özetlerle aynı.
- **Ön kayda girecek:** core'un tanımı, tohum takvimi metni, dondurulmuş depodan kullanılan dosyaların (`audit/v05`, `audit/v06`, `tesaron`) da sabitlenmesi. İzin manifesti bugün yalnız `v07_kod` içindeki dosyaları kapsıyor.

## Kapı koşusu (2026-12-27): GEÇTİ
- 09.17–13.47, üç düşük öncelikli süreç; kesilme yok. 1.502 deney, 1.502.000 çift, elenen çift yok. Sonuç: `kapi_kosusu/KAPI.md`, `KAPI.json`.
- Bütün satırlar geçti. Yanlış geçme sayıları 500 deneyde 6–27 (sınır 38), yan yatmalar -1,14 ile +1,15 arasında (sınır 4). Özdeşliklerin hiçbiri bozulmadı.
- Doğru dereceler (T) iki ana testi de geçti, ters dereceler (N6) ikisinde de kaldı.
- **Bağımsız sayım** (`v07_plan/denetim_betikleri/kapi_yeniden_sayim.py`, kapının kodunu kullanmaz): kararların hepsi deneylerin toplam ve kare toplamından yeniden verildi, ayrılık 0. Bütün kayıtlar aynı kodla yazılmış, diskteki kod da o kod.
- Koşu bilgisi: son 22 n1 ve 16 normal deneyi, boşalan süreçte koştu; tohumlar ve hesap aynı.
- Kapı, testlerin etki yokken nadiren geçtiğini ve etki varken geçebildiğini gösterir. Öğrenilen derecelerin iki ana testi geçip geçmeyeceğini söylemez; o hesaplanmadı.

## Parça 5'in sağlamlaştırılması (Astra'nın kod okumasından sonra, 2026-12-27): GEÇTİ
- Değişen dosyalar: `araclar/kosu.py`, `evaluation/study.py`, `evaluation/tables.py` ve testleri. Kapının yüklediği dosyalar aynı; kapı sonucu geçerli.
- Kod okundu. Yeni olanlar: dondurulmuş paketin 246 dosyası planda ve manifestte sabit, yüklenen modüllerin yeri denetleniyor; plan bütün olarak karşılaştırılıyor; her kaydın içi denetleniyor; durma işaretine yazmadan önce ve sonra bakılıyor; `yinele` karşılaştırmadan önce yazmıyor; elenen çift genel yoldan da kuruluyor.
- **Kendi sınamam** (`denetim_betikleri/parca5_kayit_bozma.py`): iki N1 kaydının 300 değeri tek tek bozuldu. Hükme giren değerlerin hepsi yakalandı. Yakalanmayanlar iki tür: başlık alanları (onları `belongs` denetliyor) ve kayıtta karşılığı olmayan betimsel sayılar (onları `yinele` yakalar). `core` elle hesapla aynı; `parca5_denetim.py` yeniden temiz.
- Kodlayıcının bildirdiği: 111 test geçti, 15 bozuk biçim yakalandı; 1.000 çiftlik prova 488 s, ardından `yinele` 490 s, bayt bayt aynı.
- **Ön kayda girecek işletim kuralları:** hüküm yalnız `yinele` temizse ve `DURDU.json` yoksa geçerlidir; koşudan önce iki kod klasöründe `__pycache__` bulunmaz; `core` dondurulmuş dosyaları da kapsar.

## Duyarlılık tablosunun kodu (`araclar/duyarlilik.py`, 2026-12-27): GEÇTİ
- Baştan sona okundu; öğrenici çağrılmıyor. Kendi betiğimle (`denetim_betikleri/duyarlilik_denetim.py`) 60 çiftte G(r), Δ(r), dağıtılmış G ve sekiz X değerindeki karışım tam aynı; çekilişler tek tip. Kodlayıcının 26 testi geçti, dört bozuk biçim yakalandı.
- Koşu 14.35'te başladı: `duyarlilik_kosusu`, 500 deney, üç düşük öncelikli süreç, yaklaşık 1 sa 40 dk. Bitene kadar `worldgen/`, `evaluation/` ve `duyarlilik.py` değiştirilmez.

## Duyarlılık koşusu (2026-12-27, 14.33–15.43)

- 500 deney × 1.000 çift, elenen 0; üç parça da çıkış kodu 0. Tablo: `duyarlilik_kosusu/DUYARLILIK.md`.
- `duyarlilik_yeniden_sayim.py` (projeden hiçbir şey almaz) bütün kararları ham kayıtlardan yeniden verdi: ayrılık 0. Kritik değere en yakın t 0,0014 uzakta, yani dört basamaklı kritik değer hiçbir kararı etkilemiyor.
- İkisi de geçen: X = 0,50'de %3,2; 0,55'te %82,2; 0,60 ve üstünde %100. Ortalamalar X − 0,5'ten en çok 0,0011 sapıyor.
- Kapının yüklediği dosyalar değişmedi (değişen yalnız `study.py`, `tables.py`).

## Depoya alma (2026-12-27)

- Kod `v07/` altına bayt bayt alındı; kapının yüklediği dosyalar aynı. `texts.json` onaylı Ek A metinleriyle değişti (kapı okumuyor).
- `araclar/dondur.py` okundu: `kosu.py`'nin işlevlerini kullanıyor, yedi bozuk biçimi yakalanıyor.
- Kodlayıcının bulgusu: modül denetimi, `audit` ve `tesaron` modüllerini deponun herhangi bir yerinden kabul ediyordu. Karar: dondurmadan önce iki klasöre daraltıldı (`kosu.py`, kapı yüklemiyor).
- Deponun kendi testinin bulgusu: `tests/ornek_ab.json` CRLF satır sonluydu ve bir test bu baytların özetini sabitliyordu; GitHub'da kırmızı olurdu. LF'ye çevrildi.
