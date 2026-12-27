# Tesaron v0.7 planı

**Durum:** plan olarak ONAYLANDI, yazar, 2026-12-22: "Dördüne de evet, v0.7 planını onaylıyorum". Taslak 2'nin metnidir (onaylanan sürümün SHA-256'sı f5eb7592e4a01959e56237395971ace4552b7b6de3741f5c58e7ac9d2b2ee45f); 2026-12-25'te yazarın onayladığı beş değişiklik işlendi ("v0.7 için beş öneriyi onaylıyorum; planı güncelle ve üretecin şartname taslağını yaz"; dayanak: `GOZDEN_GECIRME_H1.md`, liste: §11). Aynı gün yazar üretecin ikinci taslağını ve "en az yarısı" ölçütünü onayladı (§12); 2026-12-27'de değerlendirme tasarımını ve kodlanmasını onayladı (§13). Önceki metinler: `PLAN_v0.7_2026-12-22.md`, `PLAN_v0.7_2026-12-25.md`, `PLAN_v0.7_2026-12-27_onceki.md`. Koşu ve depo değişikliği için yetki yoktur.
**İnceleme:** taslak 1'i ana oturum ve Astra birbirini görmeden inceledi. Bulguların karşılığı: `INCELEME_KARSILIGI_1.md`.
**Başlama koşulu:** yazarın, H1 bulgusundan sonraki açık kararı (2026-12-25'te verildi). Eski koşul H1'in desteklenmesiydi; H1 yanlış derecelerle de geçtiği için bilgi taşımıyordu.

## 1. İddialar

**Ana iddia (yazar, 2026-12-22):** Sistemin, doğru cevaplar kendisine verilmeden bir dünyada öğrendiği kaynak dereceleri, aynı kaynakların bağımsız bir dünyadaki doğruluğunu öngörür ve oradaki ifadeleri daha iyi sıralar.

**Basılacak kesin biçim (yazar, 2026-12-27: "İkisini de onaylıyorum: v0.6 düzeltmeleri, etiketler ve v0.7 tasarımıyla kodlaması"):**
> Tanımlanan sentetik dünya çiftlerinin değerlendirmeye uygun olanlarında, sınıf prototipleri ve özellik gürültüsünün ölçeği verilmiş olarak, kaynak dereceleri birinci dünyada doğruluk etiketi ve gerçek güvenilirlik kullanılmadan öğrenildi. Bu dereceler, aynı kaynakların bağımsız üretilen ikinci dünyadaki doğruluk oranlarını sıralamada, gerçek güvenilirliklerin ortalama başarısının en az yarısını gösterdi. Dereceleri öğrenildikleri kaynaklara vermek, bileşen içi sıralama ölçütünü (doğrudan bildirilen ilişki ifadeleri ile aynı işaretle bildirilmemiş olanların AUC'lerinin eşit ağırlıklı ortalaması), aynı derecelerin bütün olası dağıtımlarının ortalamasına göre iyileştirdi; bu iyileşme, gerçek güvenilirliklerin kendi dağıtımlarına göre sağladığının ortalamada en az yarısıydı. Etkinin yönü bu dünyaların tasarımından bekleniyordu; sınanan, büyüklüğüdür.

**K geçerse basılacak cümle (aynı onay):**
> Bu kestiricide, öğrenme sırasında kuralların ve onlarla birlikte sınıf kanıtının devreye alınması, kaynakların ikinci dünyadaki doğruluk oranlarını sıralama başarısını ortalamada artırdı.

Önceki biçim (yazar, 2026-12-22 ve 2026-12-25; "sıfırdan büyük" ölçütüne göre) `PLAN_v0.7_2026-12-25.md` içinde; 2026-12-25'te onaylanan biçim `PLAN_v0.7_2026-12-27_onceki.md` içinde.

"Sınıf prototipleri verilmiş olarak": sistem, sınıfların gerçek prototiplerini ve gürültü ölçeğini başlangıçta alır. Bu doğruluk etiketi değildir, ama dünyadan gelen bilgidir; cümle bunu söyler (§11, 5).

Neden daha dar: bileşen içi ortalama iyileşirken bütün ifadelerin toplu sıralaması kötüleşebilir. Bunun sayısal örneği var.

**Ayrı iddia (K):** Bu kestiricide kuralları açmak, kaynakların doğruluğunu öngörmeyi iyileştirir. Kurallar açılınca sınıf kanıtı da devreye girer; K ikisinin toplam etkisini ölçer. "Kurallarla tutarlılık güvenilirliği gösterir" ilkesini tek başına kanıtlamaz.

**Değişen kararlar:** v0.5 karar 4 (yazarın onayıyla değişti). v0.6 planı §9'daki v0.7 tanımı, "sıralama bağımsız ve gerçek bilgi ortamlarına geneller mi", burada hükümsüz C1'e iner (§10 karar 2).

## 2. Düzen

**Birim, dünya çiftidir (A, B).**
- Her çift için sekiz güvenilirlik yeniden ve bağımsız çekilir; kaynak adlarına rastgele verilir. Dağılım ve yuvarlama şartnamede yazılır.
- A ile B yalnız bu güvenilirlikleri paylaşır.
- Dereceler A'nın tamamından öğrenilir, B katsız değerlendirilir. Sınanan şey aktarımdır, sistemin kendi dünyasındaki başarısı değil.

**Üreteç sözleşmesi**
1. Güvenilirlikler dışarıdan verilir.
2. **Rapor yapısının tamamı** (sayılar, konular, örtüşme, kaynak rolleri) güvenilirlik vektöründen bağımsızdır ve doğruluktan önce üretilir. Tek tek raporların bağımsız olması yetmez: Astra'nın örneğinde o koşul sağlanıyor, ama yalnız rapor sayısından E[G] = 0,086 çıkıyor.
3. Yapı B'de yeniden çekilir. Kaynaklar yapı bakımından değiş tokuş edilebilir.
4. Hatalar kaynaklar arasında bağımsızdır. Kopyalama bu sürümde yoktur.
5. Üretilen her kaynak A'da ve B'de en az bir rapor verir.
6. Bugünkü üretecin kodu görülmeden yazılır.
7. **Sıklık doğruluğu ele vermez:** bir atomu bildiren kaynak sayısı atomun doğruluğundan bağımsızdır. Üretecin testi bunu iki yoldan denetler: yapı tohumu sabitken doğruluk ve güvenilirlik değişince yapı bayt bayt aynı kalır; çok sayıda dünyada bildiren sayısı ile doğruluk arasında ilişki bulunmaz. Doğruluk etiketlerini burada yalnız üretecin testi okur. (v0.6'nın üretecinde doğru atom yanlıştan 25 kat sık bildiriliyordu.)

**Bilgi ölçüleri (etiketsiz, sonuç görülmeden sabitlenir):** atom başına bildiren sayısı; tek sağlayıcılı raporların oranı; doğrudan ve kurala bağlı çatışma sayısı; eşit dereceli kaynak çiftlerinin oranı; kuralın sıralamayı değiştirdiği çift sayısı. Üretecin ayarları bu ölçülere göre seçilir. Aksi hâlde bir testin kalması yalnız dünyanın bilgisiz olduğunu gösterebilir.

## 3. Testler

| Test | Çift başına değer | Sınanan |
|---|---|---|
| **C2 tanıma** | G(öğrenilen) − ½·G(gerçek) | ortalaması sıfırdan büyük mü |
| **C4 katkı** | Δ(öğrenilen) − ½·Δ(gerçek) | ortalaması sıfırdan büyük mü |
| **K kural** | G(kurallı) − G(kuralsız) | ortalaması sıfırdan büyük mü |

- G = 28 kaynak çiftinin ortalaması: işaret(d_i − d_j) × (a_i − a_j). Δ = M_B(dereceler) − ortalama M_B(rastgele dağıtılan aynı dereceler).
- **"Gerçek"**: aynı çiftte derece olarak kaynağın gerçek güvenilirliği (r_s) kullanılır; kod, B ve dizilişler aynıdır. Yalnız ölçüm için kullanılır, sistem onu görmez.
- **Neden yarısı (yazar, 2026-12-25):** kaynaklar şanstan iyi ve hatalar bağımsız olunca C2'nin yönü tasarımdan bekleniyor (`SARTNAME_denetimi_2.md`). "Sıfırdan büyük mü" az şey söyler; "ne kadarını yakalıyor" gerçekten kalabilir. "Sıfırdan büyük" sonuçları betimsel verilir (§5).

- d: A'da öğrenilen derece. a: kaynağın B'deki raporlarının doğruluk oranı. Eşit dereceler 0 katar.
- M_B: v0.6'nın eşiksiz skoruyla OR ve D bileşen AUC'lerinin eşit ağırlıklı ortalaması. OC ölçüte girmez, ayrı ve hükümsüz yazılır: v0.6'da derecelere tepki vermedi. İfade kümesi derecelere bağlı değildir, bütün kollarda aynıdır.
- Rastgele dağıtım: sekiz derecenin 8! dizilişi üzerinde tek tip, özdeşlik dahil. Örneklenmez: 40.320 dizilişin tamamının ortalaması alınır.
- Kuralsız kestirici: kurallar yalnız A'daki kestirimden çıkarılır; B aynıdır.
- **Nüfus:** üç test aynı uygun çiftlerde yapılır. Uygunluk, B'nin ölçüte giren iki bileşeninde (OR ve D) en az bir doğru ve bir yanlış ifade bulunmasıdır; OC'nin bulunması gerekmez. Uygun olmayan çift bütünüyle atılır, oranı bildirilir ve basılan cümle bu kısıtı söyler. C2 ile K bütün geçerli çiftlerde de betimsel verilir.
- Hepsi çift düzeyinde tek yönlü t-testidir. Sıfır varyansta test geçmez.

**Karar kuralı**
1. **Ana iddia:** C2 ve C4'ün ikisi de α = 0,04 düzeyinde geçmeli. İkisi birden istendiği için aralarında düzeltme gerekmez.
2. **K:** ana iddia geçerse α = 0,05, geçmezse α = 0,01.

Toplam yanlış hüküm olasılığı nominal olarak en çok 0,05'tir: paylaştırma kesindir, t-testinin kendi düzeyi bu dağılımlar için yaklaşıktır. **K'nin sonucu ana hükmü hiçbir durumda değiştirmez.** Önceki sırada (Holm) değiştirebiliyordu: C4'ün p değeri 0,040 iken ana hüküm, K'nin p değerine göre geçiyor ya da kalıyordu.

**Basılan cümlelere eklenecekler:** OR'un olumlu ve olumsuz ifadelerde ayrı AUC'si ile D'nin AUC'si, hükmün hemen yanında; her etkinin güven aralığı; aralık en küçük anlamlı etkinin altındaysa bu; K için iki kestiricinin ayrı ayrı G değeri. Kalan bir test "etki yok" diye yazılmaz.

**Hangi yanlış sistem hangi testi geçer?** Bu tablo ön kayda girer. "Kalır" tasarımdan çıkan beklentidir; işaretli satırları kapı sınar.

| Yanlış sistem | v0.6'nın H1'i | C2 | C4 | Kapıda |
|---|---|---|---|---|
| bütün kaynaklara eşit derece | geçti (0,636) | kalır: G = 0, yarının altında | kalır: Δ = 0 | cebirle kesin |
| dereceler kaynaklara rastgele dağıtılmış | geçti (0,656) | kalır | kalır | N2 |
| dereceler ters | geçti (0,623) | kalır, G < 0 | kalır, fark < 0 | N6 |
| derece yalnız rapor yapısından | denenmedi | kalır | kalır | N3, B1 |

## 4. Kapı: öğrenilecek bir şey yokken ne diyor?

**Geçerli tablo `TASARIM_degerlendirme.md` §6'dadır (2026-12-27).** Buradan farkları: N2 gerçek güvenilirliklerin rastgele dağıtılmışıyla kurulur; N4 elle yazılmış karar tablosudur; N5'te yalnız K basılır; T durumu ve kapıdan önce elle yapılmış tam örnek (§5) eklenir; T, B1, N6 ve P1 tek deneydir; durum başına 500 deney.

Bu kaba bir hata süzgecidir, ince ayar kanıtı değildir. Aday kodun tamamıyla ve hedef N ile koşulur.

| Durum | Beklenen |
|---|---|
| **N1** bütün kaynaklar eşit güvenilir, geçerli kurallar | C2, C4, K sıfır (gerçek güvenilirlikler de eşit, yani G(gerçek) = Δ(gerçek) = 0) |
| **N2** kaynaklar farklı, dereceler rastgele atanmış | ham G ve Δ sıfır; C2 ve C4 geçmez |
| **N3** kaynaklar farklı, derece yalnız rapor yapısından | ham G ve Δ sıfır; C2 ve C4 geçmez |
| **N4** C2'ye doğru dereceler, C4'e rastgele atanmış dereceler | C2 geçer; ham Δ sıfır, C4 geçmez |
| **N5** N1 ile, kuralların kestirimi etkilemediği farklı kaynaklı dünyaların karışımı | ham G olumlu, K sıfır |
| **N6** kaynaklar farklı, gerçek güvenilirlikler ters sırada atanmış | C2 ve C4 geçmez; ikisinin ortalaması da negatif |
| **N7** tam sınır: çiftlerin yarısında dereceler gerçek güvenilirlikler, öbür yarısında aynıları rastgele atanmış | C2 ve C4'ün ortalaması tam sıfır; yanlış geçme oranı burada ölçülür |
| **P1** üretecin birinci taslağındaki sade dünya | ham G olumlu; olumsuzsa kod bozuktur |
| **B1** bozuk üreteç: rapor sıklığı güvenilirlikle artıyor ve B'ye taşınıyor | yalnız sayıya bakan kestirici **geçmeli**; yakalanmazsa kapı kördür |

- N4 ve N6'da derece olarak **gerçek güvenilirlikler** kullanılır, öğrenilenler değil. Öğrenilen dereceleri ters çevirmek, eşit derece yoksa G'nin tam eksilisini verir ve karar 4'ün gizli tuttuğu gerçek etkiyi açık ederdi.
- N6 ve P1 sıfır durumu değildir; onlara Wilson sınırı uygulanmaz.
- N2, N3 ve N4'te yarı ölçütü zaten kolayca kalır; bu yüzden Wilson sınırı orada ham G ve Δ'nın "sıfırdan büyük" testine uygulanır. Yarı ölçütünün kendi yanlış geçme oranı N1 ve N7'de ölçülür.
- Her testin ham p değeri, ötekilerin sonucundan bağımsız kaydedilir. Yoksa C2'nin kalması, bozuk bir C4'ü gizler.
- Her sıfırda test başına yanlış geçme oranının tek yanlı %95 Wilson üst sınırı ≤ 0,10. Bütün hükmün yanlış geçme oranı ayrıca bildirilir.
- Benzetim sayısı, sağlam bir testi geçirme ve bozuk bir testi yakalama olasılığına göre seçilir.
- Kapı kalırsa: kodlama hatası kayıtla düzeltilir ve kapı baştan koşulur. Tasarım en çok bir kez değişir. Eşik gevşetilmez.

N1'de K'nin sıfır olmasının gerekçesi: kaynaklar değiş tokuş edilebilirse, A'dan gelen her sıralama için B'deki beklenen fark 0'dır.

## 5. Hükümsüz çözümlemeler
- Ham G ve Δ: sıfırdan büyük mü, güven aralığıyla; öğrenilenin gerçeğe oranı.
- D'nin zayıf puanlı ifadeleri (uzak sınıfın 1/129 derecesiyle türeyenler) ayrı sayılır: derecelere tepki vermezler, D'nin AUC'si tek başına okunursa yanıltır.
- Tam özel denetçi ayrı bir kol değildir: bu dünyada kestiricinin derecelerini aynen verir, ikinci hesap yolu olarak kullanılır.
- C1: öğrenilen derecelerle M_B, 0,50'ye göre.
- Eşit dereceli kol, yani hiç öğrenmemek. Okurun ilk soracağı fark budur.
- Yalnız rapor sayısına bakan kestirici.
- Basit uyuşma kestiricisi.
- Kurallı ama sınıf olgusuz kestirici: K'yi mantık ve sınıf kanıtı diye ayırmaya yardım eder.
- Gerçek güvenilirliklerle referans.
- OC, OR (olumlu ve olumsuz ifadeler ayrı), D ayrı ayrı; tek kaynağın bildirdiği OR ifadeleri ayrı; toplu AUC. Δ'nın OR ve D payları hükmün hemen yanında.

Hiçbiri kalan bir hükümlü testi kurtaramaz. Taslak 1'deki eski üreteç karşılaştırması, kopyalama kolu ve ad karıştırma kolu çıkarıldı.

## 6. Örneklem büyüklüğü

**N = 1.000 dünya çifti, sabit** (yazar, 2026-12-27: "İkisini de onaylıyorum: v0.6 düzeltmeleri, etiketler ve v0.7 tasarımıyla kodlaması"). Değişkenlik ölçümü ve onun gerektirdiği "gerçekte ne kadar bekliyoruz" varsayımı yoktur. Asıl koşu yaklaşık 2 saattir. İki ana testi birden %90 güçle geçmek için gereken pay, çift standart sapması gerçeğin ortalamasının 0,75, 1 ve 1,5 katıysa sırasıyla 0,58, 0,61 ve 0,66'dır. Bu tablo dondurmadan önce yapay derecelerle ölçülüp ön kayda yazılır; N'yi değiştirmez.

## 7. Önceden bilinenler ve dayanaklar

**Önceden bilinen:** v0.6'nın 30 dünyasında öğrenilen dereceler, aynı derecelerin rastgele dağıtılmış hâlinin 0,030 üstündeydi (üç bileşenli ölçütle; 25 dünyada olumlu; sonradan yapılan hesap). C4'e benzediği için ön kayda yazılır; N'nin ve en küçük anlamlı etkinin seçiminde kullanılmaz.

**Yarı ölçütü için de önceden bilinen (2026-12-25'te, ölçüt onaylandıktan sonra fark edildi):** v0.6'da makro-AUC öğrenilen derecelerle 0,686, rastgele dağıtılmışlarla 0,656, gerçek güvenilirliklerle 0,725. Kaba oran 0,030 / 0,069 ≈ 0,43, yani yarının biraz altı. Ölçüt, üreteç ve bölme farklı; gerçek güvenilirliklerin rastgele dağıtılmış hâli ölçülmedi. Ön kayda yazılır. Eşiği öneren oturum v0.6'nın sayılarını biliyordu, ama bu oranı öneriden önce hesaplamamıştı; yazar onaylarken orandan haberdar değildi. Yazar oranı öğrendikten sonra eşiği yarıda bıraktı.


| # | Varsayım | Yanlışsa |
|---|---|---|
| 1 | Güvenilirlik dünyadan dünyaya taşınır | Ana iddianın konusu yoktur |
| 2 | Yapının tamamı güvenilirlikten bağımsızdır | C2 ve C4 başka bir özelliği ölçer |
| 3 | Hatalar bağımsızdır | Uyuşma, kopyalamayı güvenilirlik sanır |
| 4 | Kurallar doğrudur | K, yanlış kuralların zararını ölçer |
| 5 | Dünyalar yeterince bilgi taşır | Kalan bir test sistemi değil dünyayı anlatır |
| 6 | Bileşen içi sıralama, istenen "daha iyi"dir | C4 yanlış şeyi ölçer |
| 7 | Üreteç gerçekten bağımsızdır | Genelleme v0.6'daki kadar sınırlı kalır |

## 8. Başarılı olsa bile söylenmeyecekler
- "Kurallarla tutarlılık güvenilirliği gösterir." K bile bunu tek başına göstermez.
- "Sistem genel mantıksal çıkarım yapıyor." Bu dünyada basit bir uyuşmazlık sayacı aynı dereceleri verir.
- "Sistem çelişkilerden öğreniyor." Tasarım nedeni ayırmaz.
- "Sistem basit yöntemlerden iyidir."
- "Bütün ifadeler daha iyi sıralandı."
- "Dereceler doğruluk olasılığıdır."
- Gerçek kaynaklar, doğal dil ya da finans hakkında herhangi bir şey.

## 9. İş sırası
1. Yazarın §10 kararları.
2. v0.6'nın bitmesi (2026-12-25).
3. Üreteç şartnamesi ve denetimi.
4. Üreteç ve bütün zincirin kodu, testleri.
5. Etiketsiz bilgi ölçüleri (2026-12-25, bitti); süre.
6. Yapay derecelerle duyarlılık tablosu (N'yi değiştirmez).
7. Kapı (§4), hedef N ile.
8. Ön kayıt, Claude dışı inceleme, mümkünse alandan bir insan.
9. Dondurma, tohum, tek koşu, bağımsız yeniden hesaplama.

3'ten sonraki her adım ayrı onay ister.

## 10. Yazarın kararları (2026-12-22: dördü de evet)

| # | Soru | Karar |
|---|---|---|
| 1 | Basılan cümle §1'deki dar biçim mi olsun? | Evet |
| 2 | Eski "başka ortamlara geneller mi" sorusu hükümsüz C1'e insin mi? | Evet; ayrı bir sürümde hükümlü sorulabilir |
| 3 | Üreteç şartnamesini Astra mı yazsın? | Evet. Opus arayüzü ve §2 sözleşmesini denetler, `kodlayici` kodlar |
| 4 | Geliştirme sırasında gerçek etki gizli mi kalsın? | Evet: yalnız değişkenlik görülür, ortalamalar yazdırılmaz |

En küçük anlamlı etki artık sorulmaz (§6, §13).

## 11. H1 bulgusundan sonraki değişiklikler (yazar, 2026-12-25: beşi de evet)

| # | Değişiklik | Yer |
|---|---|---|
| 1 | Başlama koşulu yazarın açık kararı | baş, "Başlama koşulu" |
| 2 | Kapıya N6, üretece sıklık testi, ön kayda "yanlış sistemler" tablosu | §2 madde 7, §3 sonu, §4 |
| 3 | C4'ün ölçütü OR ve D; OC hükümsüz | §3 |
| 4 | OR kutuplara ayrılarak basılır | §3, §5 |
| 5 | (b): prototipler verilir, cümle "sınıf prototipleri verilmiş olarak" der | §1 |

**Bunlardan çıkan ve yazara bildirilen üç sonuç:** (i) uygunluk koşulunda OC artık aranmaz; (ii) basılan cümlede ölçütün tarifi OR ve D'ye göre yazıldı; (iii) N4 ve N6 gerçek güvenilirliklerle kurulur, yoksa kapı gerçek etkiyi açık eder.

## 12. Üreteç taslak 2 ve yeni ölçüt (yazar, 2026-12-25)

Yazar: "Taslak 2'yi ve 'en az yarısı' ölçütünü onaylıyorum, düzeltmeyi Astra yazsın".

| # | Değişiklik | Yer |
|---|---|---|
| 1 | Üreteç: taslak 2'nin dünyası, B'deki puanlama Astra'nın düzeltmesiyle | `SARTNAME_uretec.md` |
| 2 | C2 ve C4: öğrenilen, gerçeğin en az yarısını sağlıyor mu | §3 |
| 3 | Kapıya N7 (tam sınır) ve P1 (sade dünya) | §4 |
| 4 | Ham "sıfırdan büyük" sonuçları betimsel | §5 |

**Yazar, 2026-12-25 (ikinci mesaj, v0.6'daki 0,43 oranını bilerek):** yeni basılacak cümle onaylı, eşik yarı kalıyor, üretecin kodlanması onaylı.

**Üretecin ayarı (2026-12-25, yazarın onayladığı etiketsiz koşu):** g = 2, J = 40; dünya başına 840 rapor, kaynak başına 91–119. Sekiz aday hedeflere uydu, önceden yazılı kural en küçüğünü seçti; (4, 40) M1'de aralığın altında kaldı. Kayıt: `v07_kod/ayar_secimi_2026-12-25/SONUC.md`. Bu ayar kilitlidir.

## 13. Değerlendirme tasarımı (2026-12-27)

Yazar, 2026-12-27: "İkisini de onaylıyorum: v0.6 düzeltmeleri, etiketler ve v0.7 tasarımıyla kodlaması". Astra'nın incelemesi: `INCELEME_KARSILIGI_2.md`. Tasarım: `TASARIM_degerlendirme.md`, taslak 2; planla çelişen her yerde tasarım geçerlidir. Değişikliklerin listesi oradaki §10'dur; yukarıya işlendi.

**Körlük kuralı (sözü 2026-12-27'de düzeltildi, yazar onaylı):** dondurmadan önce normal dünyalarda öğrenilen derecelerle doğruluktan hesaplanan hiçbir değer görülmez, basılmaz ya da kaydedilmez.
