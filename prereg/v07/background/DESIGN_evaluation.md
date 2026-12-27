# v0.7 değerlendirme zinciri: tasarım, taslak 2

**Durum:** 2026-12-27. Taslak 1'i Astra inceledi ("adı geçen onarımlardan sonra kodlanabilir"); bulguların karşılığı `INCELEME_KARSILIGI_2.md`, eski metin `TASARIM_degerlendirme_taslak1.md`. ONAYLANDI, kodlamasıyla birlikte (yazar, 2026-12-27: "İkisini de onaylıyorum: v0.6 düzeltmeleri, etiketler ve v0.7 tasarımıyla kodlaması").
**Dayanak:** `PLAN_v0.7.md` §1–§6 ve §12, `SARTNAME_uretec.md` (S2), kilitli ayar g = 2, J = 40.
**Kapsam:** bir dünya çiftinden basılan cümleye kadar olan yol. Ön kayıt, tohum, dondurma ve bağımsız yeniden hesap ayrı metinlerdir.

## 1. Akış

| Adım | Girdi | Çıktı | Doğruluğu görür mü? |
|---|---|---|---|
| 1. Öğrenme | A'nın sistem girdisi | dereceler d(L), kuralsız d(0) | hayır |
| 2. Puanlama | B'nin sistem girdisi, sekiz derece | her ifadenin puanı | hayır |
| 3. Etiketleme | B'nin doğru atomları, raporları | ifade doğru mu; kaynağın B'deki doğruluk oranı a | evet |
| 4. Çift değerleri | 1–3 ve gerçek güvenilirlikler r | C2, C4, K'nin çift değerleri | evet |
| 5. Testler | N çiftin değerleri | hüküm | – |

1. ve 2. adımın işlevleri doğruluk ve güvenilirlik verisini parametre olarak bile almaz. 3. ve 4. adım ayrı bir modüldedir. Dereceler ve doğruluk oranları **kaynak adıyla** eşlenir, sırayla değil.

## 2. Tanımlar

- **a(s)** = s kaynağının B'deki doğru raporlarının sayısı / B'deki bütün raporlarının sayısı.
- **G(d)** = 28 kaynak çiftinin ortalaması: işaret(d_i − d_j) · (a_i − a_j). Eşit derece 0 katar.
- **M(d)** = ½ · (AUC_OR + AUC_D). AUC eşitliklere yarım puan verir (`audit/v06/auc.py`).
- **Δ(d)** = M(d) − ort(M(d∘π)); ortalama, **d'nin kendi** sekiz değerinin 8! = 40.320 dizilişinin tamamı üzerinden, özdeşlik dahil.
- **Dereceler:** L = kurallı kestirici, 0 = kuralsız kestirici, r = gerçek güvenilirlik.

| Test | Çift değeri |
|---|---|
| C2 | G(L) − ½·G(r) |
| C4 | Δ(L) − ½·Δ(r) |
| K | G(L) − G(0) |

**Sayı türleri.** Sınıf üyelikleri ve puan karşılaştırmaları sistemin kendi kayan noktalı sayılarıyla (binary64) yapılır. Sayımlar, a, G, AUC, diziliş ortalamaları, çift değerleri ve testin toplamları tam kesirdir. Yuvarlama yalnız basarken yapılır.

**Diziliş ortalaması** örneklenmez. Bir ifadenin puanı 233 biçimden biridir: tek derece; iki derecenin büyüğü; iki derecenin küçüğü; max(baş, min(iki girdi)); zayıf sınıf puanı. Sekiz derece birbirinden farklıysa ortalama 233 × 233'lük tam sayı tablosundan okunur, eşitlik varsa bütün dizilişler sayılır.
- **Zayıf puanlar kendi aralarında eşit sayılmaz.** Varlıktan varlığa çok az değişirler; zayıf–zayıf karşılaştırmalar gerçek değerlerle ayrıca sayılır. (Taslak 1 bunu atlıyordu; denemede 4 dünyanın 3'ünde AUC_D farklı çıktı. Δ etkilenmez, M etkilenir.)
- Kısa yol ancak her derece bütün zayıf puanlardan **kesin büyük** ve güçlü sınıf puanlarından **kesin küçükse** kullanılır. Değilse o çift doğrudan puanlanır ve bütün dizilişler sayılır.

## 3. Testler ve hüküm

- Tek yönlü, çift düzeyinde t-testi. Ortalama, varyans ve karşılaştırma tam kesirle yapılır; hüküm p'ye değil, ondalığı sabitlenmiş kritik değere bakar (v0.6'nın `h1.py` düzeni). t kritik değere eşitse reddedilir.
- Kritik değerler α = 0,04, 0,05 ve 0,01 için, serbestlik derecesi N − 1'den N − 11'e kadar dondurmadan önce iki ayrı yolla hesaplanır ve sabit olarak yazılır. Uygun çift sayısı bunun altına düşerse hüküm verilmez.
- **Sıfır varyansta test geçmez.** (v0.6'da ortalama sıfırdan büyükse geçiyordu. Bu kadar çiftte sıfır varyans başarı değil, hata belirtisidir.)
- **Ana iddia:** C2 ve C4'ün ikisi de α = 0,04'te geçmeli. **K:** ana iddia geçerse 0,05, geçmezse 0,01. K, ana hükmü hiçbir durumda değiştirmez. Üç ham p değeri her zaman yazılır.
- **Toplam 0,05 nominaldir.** Paylaştırma dört durumda da 0,05'i aşmaz, ama t-testinin kendi düzeyi bu dağılımlar için yaklaşıktır. Kapı bunu N1 ve N7'de ölçer; ön kayıt ve rapor "nominal" der.

**Oranın alt sınırı (betimsel).** ½ yerine θ konunca testin geçtiği en büyük θ basılır. İki koşul ister: gerçek güvenilirliklerin ortalaması aynı düzeyde sıfırdan **kesin** anlamlı biçimde büyük olmalı ve hiçbir θ için çift farkları bütün çiftlerde aynı sayı olmamalı (sıfır varyans kuralı orada tek noktalık bir delik açardı; kodlayıcı buldu, gerçek veride beklenmez). Bu koşullarda geçen değerler tek bir aralıktır ve "ana test geçti" ile "sınır en az ½" aynı şeydir. Koşullardan biri sağlanmazsa sınır basılmaz, nedeni yazılır.

**Uygunluk:** B'de hem OR'da hem D'de en az bir doğru ve bir yanlış ifade. Uygun olmayan çift yerine yenisi konmadan atılır; sayısı basılır.

## 4. Durdurma kuralları

Koşu durur, hiçbir hüküm basılmaz ve nedeni kaydedilir:
1. A'da ya da B'de sınıf uydurması kullanılamaz çıkarsa.
2. İki hesap yolu (§6) tek bir yerde bile ayrışırsa.
3. Kabul denetimi (`verify.py`) bir çifti geri çevirirse.
4. Bir çift kaydı yinelenmiş ya da kendi içinde tutarsızsa. Eksik kayıtla birleştirme geri çevrilir; eksik çift aynı tohumla hesaplanır.

## 5. Elle yapılmış tam örnek (kapıdan önce)

Kapı istatistiği sınar, verinin doğru taşındığını sınamaz. İki kaynağın adı öğrenme ile değerlendirme arasında yer değiştirse G'nin ortalama %71'i kalır ve kapının hiçbir durumu bunu güvenle yakalamaz. Bu yüzden sekiz kaynaklı, bakışımsız, elle etiketlenmiş bir A/B örneği **asıl koşunun giriş noktasından** geçirilir. Dereceler, doğruluk oranları, ifadelerin kimliği ve etiketi, puanlar, iki AUC, diziliş ortalamaları, G, Δ, C2, C4 ve K elle yazılmış mutlak değerlerle karşılaştırılır.

**Örnek hazır (2026-12-27):** `ORNEK_AB.json` (A'da 27, B'de 20 rapor; içinde doğrudan çelişki, kurala bağlı çelişki, yanlış gözlenen bir sınıf ve zayıf puanlı ifadeler var). Ana oturum onu projeden hiçbir şey almayan ayrı bir programla hesapladı (`denetim_betikleri/elle_ornek.py`). Dereceler, 33 ifadenin puanı ve etiketi ile AUC'ler dondurulmuş işlevlerle aynı çıktı (`elle_ornek_karsilastir.py`); G(r) kâğıtta da hesaplandı (19/56). Beklenen: C2 = 25/336, C4 = 6017/40320, K = 1/56; yalnız A'nın adları değişince −9/112, 5897/40320, 25/168.

| Değişiklik | Beklenen |
|---|---|
| A ile B'nin kaynak adları birlikte değişir | bütün sonuçlar aynı |
| yalnız A'nın adları değişir | elle yazılmış başka değerler |
| A aynı kalır, B değişir | dereceler bayt bayt aynı |
| raporlar aynı kalır, doğruluk ve güvenilirlikler değişir | dereceler ve puanlar bayt bayt aynı |

Son satır doğruluğun öğrenmeye sızmasını yakalar; bunu kapının hiçbir durumu göremez. Aynı iki değişmezlik asıl koşuda da ayrı süreçte, yalnız A'nın sistem girdisi verilerek denetlenir. A ve B'nin güvenilirliklerinin adıyla aynı olduğunu üretecin denetimi doğrular.

## 6. Kapı

| Durum | Dünyalar | Dereceler | Beklenen | Türü | Nasıl denetlenir |
|---|---|---|---|---|---|
| **N1** | eşit güvenilir | L, 0 | C2, C4, K'nin ortalaması sıfır | beklenti, ispatlı | 500 deney, Wilson |
| **N2** | normal | r'nin rastgele dağıtılmışı, bir kısmında eşitlik yapılarak | ham G ve Δ'nın ortalaması sıfır | beklenti, ispatlı | 500 deney, Wilson |
| **N3** | normal | n/(n + 1), yalnız yapıdan | ham G ve Δ'nın ortalaması sıfır | beklenti, ispatlı | 500 deney, Wilson |
| **N5** | S2 §6.3 karışımı | L, 0; kod yalnız K'yi döndürür | K'nin ortalaması sıfır; kural kolunda çift çift 0 | beklenti ve özdeşlik | 500 deney, Wilson; tam eşitlik |
| **N7** | normal | her çiftte bağımsız yazı-tura: r ya da rastgele dağıtılmışı | C2 ve C4'ün ortalaması sıfır (tam sınır) | beklenti, ispatlı | 500 deney, Wilson |
| **T** | normal | r | C2 = ½G(r), C4 = ½Δ(r) | özdeşlik | çift çift; bir deney geçer |
| **B1** | bozuk üreteç | n/(n + 1) | kendi dünyasında r ile aynı değerler | özdeşlik | çift çift; bir deney geçer |
| **N6** | normal | r'nin tersi | C2 = −(3/2)·G(r); C4'ün ortalaması negatif | özdeşlik; beklenen yön | çift çift; bir deney |
| **P1** | taslak 1'in dünyası | L, 0 | ham G ve K geçer | beklenen yön | bir deney |

- N2 ve N3'te yarı ölçütü zaten uzaktan kalır; bu yüzden orada ham değerler sınanır. Planın N4'ü (C2 geçer, C4 kalır) benzetim istemez: karar kuralı elle yazılmış t değerlerinden oluşan bir tabloyla, bütün birleşimlerde sınanır.
- **Deney:** N çift. Sınır 500 deneyde en çok 38 yanlış geçme (Wilson üst sınırı ≤ 0,10). Gerçek oran 0,05 ise kapı %99,5, 0,04 ise neredeyse kesin geçer; 0,10 ise %4, 0,12 ise binde bir.
- **Yan yatma denetimi:** ortalaması sıfır beklenen her değerin bütün çiftler üzerindeki ortalaması, kendi standart hatasının 4 katını aşmamalı.
- Hükmün bütünü de sayılır: N1'de "ana iddia ya da K geçti", N7'de "ana iddia geçti".
- Kapı kalırsa planın kuralı geçerli: kod hatası kayıtla düzeltilir, kapı baştan koşulur; tasarım en çok bir kez değişir; eşik gevşetilmez.
- Rastgele dağıtımlar ve yazı-turalar üretecin dışındaki ayrı bir akıştan çekilir (etiket `TESARON-V07-EVAL`).

Kapı kaba bir hata süzgecidir; ne 0,05'i kanıtlar ne de kestiricinin anlamca doğru olduğunu. İkincisi §5'in ve §11'in işidir.

## 7. İki ayrı hesap yolu

| Büyüklük | Asıl yol | İkinci yol |
|---|---|---|
| dereceler (suçlanan rapor listeleri önceden, tanı dünyalarında karşılaştırıldı) | dondurulmuş `estimate_support` | S2 §4.4'ün yerel hesabı |
| puanlar | dondurulmuş `claim_scores` | 233 biçim |
| AUC | `tie_aware_auc` | puan sıralarının ve zayıf–zayıf karşılaştırmaların sayımı |
| diziliş ortalaması | 233 × 233 tablo | 40.320 dizilişin doğrudan sayımı (ilk 50 çift ve kısa yolun kullanılamadığı her çift) |
| t, p, kritik değer | v0.6'nın `ttest.py` işlevleri | yoğunluğun sayısal tümlevi |
| rapor tabloları | `worldgen` | `bagimsiz_uretec.py` |

Asıl koşuda her çift iki yoldan hesaplanır. Kapıda hızlı yol kullanılır; her durumun ilk iki çifti asıl yolla da denetlenir. İki yolun ortak kullandığı her parça (etiketleme, birleştirme, G) §5'in mutlak değerlerine bağlıdır.

## 8. Körlük (yazarın 4. kararı) ve N

**Kural: dondurmadan önce normal dünyalarda L ile doğruluktan hesaplanan hiçbir değer görülmez, basılmaz ya da kaydedilmez.** Testler hesap yolunu tanı çiftlerinde (olağan pakette 20, tam pakette 100) mühürlü nesneyle dener ve yalnız iki yolun aynı olup olmadığını söyler. Taslak 1'deki değişkenlik ölçümü kalktı; L'nin etkisini hesaplayıp yalnız standart sapmasını basacaktı ve bu bile bilgi taşırdı. N5'in farklı güvenilirlikli dalında kuralsız derecelerin G'si normal dünyalarla aynı dağılımdadır; bu yüzden kod orada yalnız K'yi verir. Asıl koşunun çift değerleri mühürlü nesnededir; mühür yalnız dondurma manifesti doğrulanınca, `study` ad alanında açılır.

**N = 1.000 çift, sabit.** Çift sayısını sınırlayan tek şey makine süresiydi ve o da küçük. N büyük seçilince ne bir ön ölçüm ne de "gerçekte ne kadar bekliyoruz" varsayımı gerekir.

| N | iki ana testi birden %90 güçle geçmek için gereken pay (çift standart sapması / gerçeğin ortalaması = 0,75; 1; 1,5) |
|---|---|
| 250 | 0,66; 0,72; 0,82 |
| 500 | 0,61; 0,65; 0,73 |
| **1.000** | **0,58; 0,61; 0,66** |

Dondurmadan önce bu tablo, L yerine **yapay derecelerle** (payı bilinen karışım: olasılık X ile r, yoksa rastgele dağıtılmışı) normal dünyalarda ölçülüp ön kayda yazılır. N'yi değiştirmez; okur kalan bir testin ne kadar bilgi verdiğini görür.

## 9. Betimsel çözümlemeler (hüküm değiştirmez)

1. Ham G ve Δ, L ve r için, güven aralığıyla; ortalamaların oranı ve alt sınırı (§3).
2. C1: M(L), 0,50'ye göre.
3. Eşit dereceli kol: M(L) − M(eşit).
4. Yalnız rapor sayısı: n/(n + 1).
5. Kuralsız kestirici (bu dünyada doğrudan uyuşmazlık sayacının aynısı).
6. Sınıf olgusuz kestirici: K'nin mantık ve sınıf payları.
7. OR (olumlu ve olumsuz ayrı; tek kaynağın bildirdiği ifadeler ayrı); D (güçlü ve zayıf puanlı ayrı); OC; toplu AUC. C4'ün iki parçası (Δ'nın OR ve D payı) hükmün hemen yanında basılır: C4 yalnız OR sayesinde de geçebilir ve okur bunu görmelidir.

Oranlar yalnız ortalamaların oranıdır; çift çift oran hesaplanmaz. "Tam özel denetçi" ayrı bir kol değildir: §7'nin ikinci yoludur ve kestiriciyle aynı dereceleri verir. Rapor bunu açıkça söyler.

## 10. Planda değişenler (onaylandı, 2026-12-27)

| # | Plan | Tasarım | Neden |
|---|---|---|---|
| 1 | Basılacak cümle | üç ek: uygun çiftler, gürültü ölçeği, "kendi dağıtımlarının ortalamasına göre" (aşağıda) | plan kısıtın cümlede olmasını zaten istiyordu; öbür ikisi eksikti |
| 2 | N 100–250; değişkenlik ölçümü; en küçük anlamlı etki | N = 1.000 sabit; ölçüm yok | gerçek etki tam gizli kalır, bir karar ve bir aşama eksilir |
| 3 | Dizilişler örneklenir | 40.320'nin tamamı | örnekleme gürültüsü yok |
| 4 | Toplam yanlış hüküm "en çok 0,05" | "nominal 0,05" | t-testi yaklaşıktır |
| 5 | Sıfır varyans v0.6'daki gibi | sıfır varyansta test geçmez | yanlış geçmeyi önler |
| 6 | N5'te ham G olumlu | N5'te yalnız K | gereksiz bilgi basılmaz |
| 7 | N2: öğrenilen derecelerin karışığı | gerçek güvenilirliklerin karışığı | §8'in kuralı |
| 8 | N4 benzetimi | elle yazılmış karar tablosu | aynı şeyi kesin sınar |
| 9 | – | T durumu; elle yapılmış tam örnek (§5) | kapının göremediği hatalar |
| 10 | Betimsellerde en yüksek dereceli ifadelerin doğruluğu, sınıfa göre düzeltilmiş çift sayacı | çıkarıldı | ayrı kod ister, soruya katkısı az |

**Önerilen cümle:**
> Tanımlanan sentetik dünya çiftlerinin değerlendirmeye uygun olanlarında, sınıf prototipleri ve özellik gürültüsünün ölçeği verilmiş olarak, kaynak dereceleri birinci dünyada doğruluk etiketi ve gerçek güvenilirlik kullanılmadan öğrenildi. Bu dereceler, aynı kaynakların bağımsız üretilen ikinci dünyadaki doğruluk oranlarını sıralamada, gerçek güvenilirliklerin ortalama başarısının en az yarısını gösterdi. Dereceleri öğrenildikleri kaynaklara vermek, bileşen içi sıralama ölçütünü (doğrudan bildirilen ilişki ifadeleri ile aynı işaretle bildirilmemiş olanların AUC'lerinin eşit ağırlıklı ortalaması), aynı derecelerin bütün olası dağıtımlarının ortalamasına göre iyileştirdi; bu iyileşme, gerçek güvenilirliklerin kendi dağıtımlarına göre sağladığının ortalamada en az yarısıydı. Etkinin yönü bu dünyaların tasarımından bekleniyordu; sınanan, büyüklüğüdür.

**K için basılacak cümle:**
> Bu kestiricide, öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınması, kaynakların ikinci dünyadaki doğruluk oranlarını sıralama başarısını ortalamada artırdı.

## 11. Testlerin yakalaması gereken bozuk kodlar

1. Dereceler A yerine B'den öğreniliyor. 2. a, A'daki doğruluktan alınıyor. 3. r, L'nin yerine geçiyor. 4. ½ yanlış terime uygulanıyor ya da unutuluyor. 5. Doğru ile yanlış yer değiştiriyor. 6. Eşitlik tam puan alıyor. 7. OR ve D ortak havuzda birleştiriliyor. 8. Zayıf puanlı ifadeler atlanıyor. 9. Güçlü ve zayıf sınıf yer değiştiriyor. 10. Özdeşlik dizilişi dışarıda bırakılıyor. 11. Kuralsız kol B'de de kuralsız. 12. K'nin eşiği ters seçiliyor. 13. K ana hükme karışıyor. 14. Uygun olmayan çiftin yerine yenisi konuyor. 15. t-testi iki yönlü ya da serbestlik derecesi N. 16. max–min yerine çarpım. 17. Kaynak adları A ile B arasında kayıyor. 18. Mühür geliştirmede açılıyor.
**Astra'nın incelemesinden:** 19. G 28 yerine 56'ya bölünüyor. 20. AUC farkı bir katsayıyla çarpılıyor. 21. K'nin işareti ters. 22. Kestirici R'yi, C'yi ya da E'yi görmüyor. 23. Derecelerin sırası doğru, değerleri değişmiş. 24. Olumsuz ifadeler yanlış etiketleniyor. 25. Zayıf puanlar birbirine eşit sayılıyor. 26. Doğruluk ya da B, öğrenmeye genel bir durumdan ya da önbellekten sızıyor.

Her biri önce temiz kodda geçen, bozuk kodda doğrulamayla kalan, adı yazılı bir teste bağlanır; 19–26 için beklenen sayı elle yazılır. S2 §8'in elle yapılmış örnekleri ve §9.4'ün mantık örnekleri de bu parçada sınanır.

## 12. Süre

| İş | Süre |
|---|---|
| Asıl koşu, 1.000 çift, iki yoldan | yaklaşık 2 saat, üç süreçle. İlk tahmin 1,5 saatti ve yalnız `rules` kestiricisini sayıyordu (çift başına 14 s). Yalnız betimsel olan `no_class` kolu genel yoldan ilk 100 çiftte hesaplanır (çift başına 10 s daha); sonrasında yerel yoldan |
| Kapı, üç büyük havuz (500 × 1.000 çift) | çift başına yaklaşık 30 ms (boş makinede) ile 50 ms (üç süreç birden); üç süreçle 7–9 saat |

## 13. Kod sırası

1. `dereceler` ve `puanlar`: iki yol, tablo. 2. `cift`: çift değerleri, mühür, §5'in tam örneği. 3. `testler`: t-testi, hüküm, oranın sınırı, basılan cümle. 4. `kapi`. 5. `kosu`: asıl koşunun sürücüsü ve kayıtları. Her parça yeni bir kodlayıcıya verilir ve ana oturumca denetlenir.

## 14. Yazara

§10'un tamamı tek onaydır. Tasarıma en güçlü itiraz: C4 iki bileşenin ortalamasını sınar, bu yüzden türetilen ifadelerde (D) kazanç olmadan da geçebilir. D'ye ayrı bir hüküm koymak üçüncü bir ana test demektir; önerilen, payların hükmün yanında basılması ve cümlenin "ortalaması" demesidir. Ayrıca bilmesi gereken: Astra'nın önerdiği N = 250 ve %75 varsayımı, süre sınırı 250 sanıldığı içindi; burada o sınır kalktı.

**Kod okumasından sonra değişen üç söz (§4 madde 4, §7 ilk satır, §8 kural):** onaylandı (yazar, 2026-12-27: "Üç cümleyi onaylıyorum; sürücü temizse duyarlılık tablosu ve ön kayıt taslağına geç"). Gerekçe: `INCELEME_KARSILIGI_3.md`.
