# Tesaron v0.9: tasarım, taslak 4 (2026-12-29)

**Dayanak:** yazarın kararları (2026-12-28 ve 29), dünya eki (`WORLD_SUPPLEMENT_v0.9_taslak1_Astra.md`), tanımlar (`SPEC_v0.9_estimators_taslak1.md`, `SPEC_v0.9_S16F.md`), keşif (`v09_kod/kesif_kosusu/SONUC.md`), seçim koşusu (`v09_kod/secim_kosusu/SONUC.md`). Burada yalnız v0.8'den ayrılan maddeler var; yazılmayan her şey v0.8'deki gibidir. Ayrıntıda ön kayıt taslağı esastır.

**Taslak 2'den fark:** S-16'nın yerini S-16F aldı; öngörü, güç tablosu ve kapı ona göre yeniden yazıldı; S-14RF ve S-14F karşılaştırma kolu oldu. **Taslak 3'ten fark:** Astra'nın okuması işlendi (`INCELEME_KARSILIGI_9.md`). İddia, eşik, düzey, N ve dünyalar aynı.

## 1. Soru ve tek iddia

Kaynakların bir bölümü ötekini kopyalarken, bu söylenmeden öğrenilen dereceler hâlâ yarıdan fazlasını veriyor mu?

| Test | Çift değeri | Tek yönlü düzey |
|---|---|---|
| **C2** | G(S-16F) − ½·G(ρ) | 0,04 |
| **C4** | Δ(S-16F) − ½·Δ(ρ) | 0,04 |

İddia yalnız ikisi de geçerse tutar. N = 1.000 çift, sabit. ρ, kaynağın kopyalar dahil bütün raporlarının beklenen doğruluk payıdır (karar 2).

- **Yarı eşiği** v0.7'den beri aynı. **Düzey** v0.7 ve v0.8'deki gibi 0,04.
- **Düzey benzetimi:** seçim kayıtlarının ortalaması yarı sınırına taşınarak yapılan 200.000 yeniden örneklemede C2 %4,5, C4 %4,4, ikisi birlikte %3,3 oranında geçti. Fazlalık çift değerlerinin çarpıklığından geliyor. Bu, benzetimin sonucudur; testin her durumdaki gerçek düzeyini belirlemez.
- **İkinci iddia yok.** Karar S-16 için, onun keşfine bakılarak verilmişti ve S-16F ile de sürüyor.

## 2. S-16F nedir?

S-16'nın iki parçası var: çapa (yalnız kural denetimlerinden öğrenilen dereceler) ve uyuşmaya verilen ağırlık. S-16F ikisini de korur, bir yaklaşıklığı kaldırır: **bir sınıf olgusu, içinde geçtiği 14 denetimin hepsinde birden doğru ya da yanlıştır.** Eski yöntemler her geçişi ayrı bir olgu gibi sayıyordu.

## 3. Beklediğimiz sonuç

| | Çift | G / Δ oranı | Yarıya göre t |
|---|---|---|---|
| İlk keşif (S-16F bu veride bulundu) | 1.000 | 0,634 / 0,633 | – |
| Ortak sınav | 500 | 0,629 / 0,628 | 10,0 / 9,8 |
| **Seçim koşusu** | 1.000 | **0,633 / 0,635** | **13,8 / 13,6** |

Seçim kayıtlarından türetilen 200.000 denemenin hepsinde iddia geçti. **Asıl koşudan geçmesini bekliyoruz;** bu koşu bir şey keşfetmez, donmuş bir yöntemi önceden taahhüt edilmiş dünyalarda denetler. Öngörü aynı üretece ve bu kayıtlara koşulludur.

## 4. Bu iddia neyi göstermez?

**Yalnız kuralları kullanan S-14RF de yarıyı rahat geçiyor** (0,603 / 0,603). Yani iddianın tutması, uyuşmayı kopyaya göre hafifletmenin işe yaradığını tek başına göstermez. O parça, ilk iki satır hükmün hemen yanında olmak üzere, aralığıyla ve hükümsüz basılır:

| Fark (seçim koşusu, kopya var) | G | Δ | t |
|---|---|---|---|
| S-16F − S-14RF: ortak ifadelerdeki denetimleri eklemenin payı (uyuşmalar hafif, uyuşmazlıklar tam) | referansın %3,1'i | %3,2'si | 6,8 / 6,8 |
| S-16F − S-14F: uyuşmaların ağırlığını azaltmanın payı | %8,8 | %9,7 | 8,4 / 9,4 |
| S-14RF − S-14R: olgu düzeltmesinin payı | %9,0 | %9,3 | 8,9 / 8,9 |

Basılan hüküm cümlesi de bunu söylüyor.

## 5. Kollar

| Kol | Neden |
|---|---|
| **S-16F**, ρ | hüküm |
| S-14RF, S-14F | uyuşmayı hiç saymayan ve hep sayan, olgu düzeltmeli karşılıkları |
| S-13, S-14, S-14R, S-15C, S-15, S-16, S-17 | önceki yöntemler |
| rapor sayısı, eşit dereceler | kontrol |
| kişisel güvenilirlikler (kopyalar sayılmadan) | ρ ile farkını görmek için |

Hepsi hem kopyalı dünyada hem onun eşli kopyasız sürümünde. Kopya miktarına göre döküm üç sabit dilimde (iki kopya payının toplamı 2/3'ten az, 2/3–4/3, 4/3'ten çok). Yalnız S-16F ve ρ'nun kopyalı değerleri hükme girer.

Seçim koşusunda G oranı bu üç dilimde: S-14 0,67 → 0,48 → 0,35; S-14RF 0,64 → 0,59 → 0,60; **S-16F 0,68 → 0,62 → 0,62.**

## 6. Kapı

500 deney × 1.000 çift; yanlış geçme sınırı 500'de 38 ve ortalama sıfırdan en çok 4 standart hata, v0.8'deki gibi.

| Bağlayıcı koşul | Sınanan | Neden sıfır |
|---|---|---|
| **N1** eşit kaynaklar (0,775), kopya açık | S-16F'nin ham G'si, bütün çiftler | güvenilirlik farkı yok |
| **N3** dereceler yalnız rapor sayısından | ham G, bütün çiftler | rapor sayısı verildiğinde kaynakların beklenen doğruluk payları eşit |
| **N7** her çiftte yazı-tura: ρ ya da karıştırılmış ρ | C2 ve C4 | tam yarı |

| Bağlayıcı, bir deney | Gereken |
|---|---|
| **T, N6** | ρ geçer; değerlerinin sırası ters çevrilmiş ρ kalır (eşit ρ'lar eşit kalır) ve G'si her çiftte tam −G(ρ) olur |
| **Özdeşlikler,** her çiftte | eşit derecelerde G = Δ = 0; aynı derecelerle D iki sürümde aynı; S-14RF iki sürümde aynı; bütün ağırlıklar 1 olunca S-16F = S-14F |
| **Elle kurulan örnekler** | her olgu tek denetimde geçiyorsa S-14F = S-14; **ağırlıklar gerçekten çalışıyor:** iki olgulu denetim, altı uyuşma ve bir uyuşmazlıkla ilk adım 207/280, 177/245, 13/21, 53/84 vermeli |

- **Sınırlar her istatistiğe ayrı uygulanır,** N7'de C2'ye ve C4'e ayrı. Standart hata, 500 deneyin bütün çift değerlerinden hesaplanır. 990'dan az uygun çifti olan N7 deneyi koşulu düşürür; hiçbir deney değiştirilmez.
- **Son örnek yeni ve gerekli:** ağırlıkları yok sayan bir program öteki koşulların hepsini geçebilirdi. Örneği var olan kodla denedim: iki yol da tam değerleri verdi; ağırlıkları yok sayan sürüm 0,739 yerine 0,783 veriyor

- **Bağlayıcı olmayan, basılan:** N1 ve N3'te ham Δ (0,0012'yi aşarsa dondurmadan önce yazara getirilir); S-16F'nin S-14RF ve S-14F'den farkı; adım sınırına varan çiftler; **başlangıca duyarlılık** (aşağıda).
- **Kapı kalırsa** bu tasarım dondurulmaz. Tohum, sınır ya da örneklem değişmez.
- **Üretecin büyük sınamaları** (ek §10.3) kapının parçasıdır. **v0.7'den devralınanlar:** N2, N5, B1, P1.

### Başlangıca duyarlılık
S-16F'nin dereceleri, aynı veriyle bile başlangıç değerlerine bağlı olabiliyor. Tanım 3/4'ten başlamayı sabitliyor; sonuç bu yüzden yinelenebilir, ama tek olduğu söylenemez. 160 seçim çiftinde ölçtüm:

| Başlangıç | Başka derecelere varan çift | G'deki ortalama değişim (G = 0,085) |
|---|---|---|
| 0,55 | 49 | −0,0035 |
| 0,95 | 1 | −0,0007 |
| 0,55–0,95 arasında dokuz bağımsız değer, iki deneme | 7 ve 5 | −0,00004 ve −0,0009 |

Kapı aynı ölçümü 1.000 çiftte basar. Başlangıç değişmez.

### Δ'nın ödüllendirdiği başka bir şey var mı?
Kaynak çiftleri iki dünyada da aynı; çift yapısını tanıyan dereceler, güvenilirlik farkı olmasa da kazanabilir. Δ_P, çiftleri bozmayan 384 dağıtıma göre hesaplanır. Seçim çiftlerinde S-16F'nin oranı 0,635 yerine 0,636, yarıya göre t'si 13,6 yerine 13,7 oldu. Oran ve test değeri çok az değişti; bu karşılaştırma, olağan Δ'nın ne kadarının çift yapısından geldiğini tek başına belirlemez. (S-14'te 0,489 → 0,505.)

## 7. İki hesap yolu

| Ne | Birinci yol (kayda geçen) | İkinci yol | Uyuşma |
|---|---|---|---|
| Üreteç | `v09/worlds` | benim metinlerden yazdığım ikinci üreteç | bütün tablolar bayt bayt |
| Denetimler ve uyuşma sayıları | doğruluk tablosu | raporlardan doğrudan tarama | tam |
| Ağırlıklar | oranların oranı, kesir | önce kopya payı, sonra ağırlık | tam |
| Çapa ve dereceler | formül, çarpımlar | hata örüntüleri, logaritmayla toplanan kanıt | 10⁻⁸ |
| Puanlar, G, Δ | v0.7'nin iki yolu | | tam |

İkinci yol çapayı ve dereceleri kendisi de hesaplar; hata payı yalnız bu karşılaştırma içindir. Sonraki adım birinci yolun kayıtlı değerleriyle sürer; bağımsız yeniden hesapta da G ve puanlar yayımlanan derecelerle hesaplanır. Seçim çiftlerinde S-16F'nin iki derecesi arasındaki en küçük fark 7,0·10⁻⁶ idi.

## 8. v0.8'den dersler

1. Hiçbir test M'yi, bileşenlerini ve sınıf uyumunu işlemciler arasında son basamağına kadar karşılaştırmaz. Asıl koşu ile tekrarı aynı makinede bayt bayt aynı olmalıdır.
2. Yeniden hesap görevi, sonuçların bulunduğu klasörlerin adını ve listesini içermez.
3. Salt'tan ve koşudan önce bilgisayar saati ölçülür.
4. "Onarım" kuralı v0.8'deki sıkı biçimiyle kalır.

## 9. Kod sırası (her parça yeni bir kodlayıcı, her parçadan sonra denetim)

1. Δ_P, çift değerleri, testler, hüküm, basılan metinler ve tablolar; elle örnek (aynı işaretle iki rapor, bir uyuşmazlık, iki denetimde geçen bir sınıf olgusu, eşit iki derece, bir çıkarım).
2. Kapı ve üretecin büyük sınamaları (koşusu ayrı onaylı).
3. Sürücü, plan, dondurma aracı; ikinci üretecim koda girer.

`v07/` ve `v08/` dondurulmuş kalır, `v09/` onları değiştirmeden çağırır. Son kod 1.000 seçim çiftini yeniden aynı vermelidir. Kapının süresi kodlamadan sonra ölçülür; v0.8'de yaklaşık 4,5 saatti.

## 10. En zayıf noktalar

- **Sonuç neredeyse kesin bekleniyor** ve iddia uyuşmayı hafifletmenin payını sınamıyor (§4).
- **Üçüncü iyileştirme:** S-16F sonuçlara bakılarak bulundu. Yeni çiftler seçimi korur, sürprizi geri getirmez.
- **Kopyalar hiçbir kural denetimine girmiyor.** Başarı, "kurallar temizken" dayanıklılık demektir. 500 çiftte denenen dönüştürülmüş dünyalarda yöntemler daha iyi çalıştı, ama kopyanın zararı da büyüdü; v0.10'un ana sorusu bu.
- **Yöntem bu tür kopya için kuruldu.** Zincir, grup ve kopyasız ortak yanılma gerçek üreteçte sınanmıyor.
- **Dört varlığın sınıf olgusu birlikte yanılıyor,** S-16F bunu bilmiyor; bu bilgi sisteme bilerek verilmiyor.
- **Dereceler başlangıca bağlı olabiliyor** (§6).
- **Kopya yokken S-14F daha iyi.** S-16F bağımsız çiftlerin %45'ini de hafifletiyor.
- **ρ, D için en iyi referans olmayabilir.** Yarı, seçilen referansın yarısıdır; ulaşılabilecek en iyinin yarısı değildir.
