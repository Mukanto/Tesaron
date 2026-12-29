# Tesaron v0.9 yol haritası (öneri, taslak 3, 2026-12-28)

**Durum:** öneri; hiçbir adım onaylı değil. Dayanak: `REPORT_v0.8.md`, bir oyuncak hesap (`oyuncak/`) ve Astra'nın iki görüşü: ilki yol haritası için (`isler/v09_yol`), ikincisi yeni sayılarla üç karar için (`isler/v09_kararlar`). İkisinde de hangi seçeneği önerdiğimi bilmiyordu. Değişenler §6'da.

## 1. Sorun

v0.8'de kaynaklar bağımsız yanılıyordu; bu yüzden uyuşmaları bilgi taşıyordu. Kopya ise hep uyuşur ama yeni bir şey söylemez. S-13 ve S-14 bu uyuşmayı iki kaynağın da lehine sayar.

Bugünkü dünyalarda bunu sınayacak yer yok: iki kaynak aynı ifadeyi yalnız 40 yerde birlikte bildiriyor. v0.9 yeni bir rapor düzeni ister.

## 2. Oyuncak hesap ne gösterdi?

Gerçek üreteci ve proje kodunu kullanmaz, yalnız G'yi hesaplar, Δ'yı hesaplamaz. Kopyasız temel düzende v0.8'in oranlarını yaklaşık tutturuyor (S-13 0,543, S-14 0,592; gerçek 0,548 ve 0,599).

**Düzen:** kaynak çiftleri 40'ar ortak ifade bildirir; çiftlerin yarısında biri ötekini kopyalar. Sayılar gerçek güvenilirliğe orandır (eşik 0,50; satır başına 1.000 dünya; standart hata ~0,01).

| Durum | S-14: uyuşma hep sayılır | Yalnız kural denetimleri | Ortak sınırla ayıklama | Kopya payını tahmin etme | Kopyacılar bilinseydi |
|---|---|---|---|---|---|
| Kopya yok (2 çift) | 0,587 | 0,504 | 0,564 | 0,566 | – |
| Yarısı kopya (2 çift) | 0,475 | 0,504 | 0,488 | **0,529** | 0,550 |
| Tam kopya (2 çift) | 0,287 | 0,501 | **0,537** | 0,491 | 0,548 |
| Yarısı kopya (4 çift) | 0,548 | 0,504 | 0,470 | **0,564** | 0,590 |
| Tam kopya (4 çift) | 0,226 | 0,496 | **0,551** | 0,515 | 0,584 |
| **Önerilen düzen:** 4 çift, kopya payı her çiftte %0–100 arasında (1.600 dünya) | 0,483 | 0,493 | 0,528 | **0,565** | 0,581 |

- *Ortak sınır:* çok sık uyuşan çiftin ortak ifadeleri bütünüyle atılır.
- *Kopya payı:* her çift için "ne kadarı kopya" tahmin edilir, uyuşma o ölçüde hafifletilir.

1. **v0.8'in en iyi kestiricisi kopyaya en dayanıksız olanı.** Tam kopyada 0,59'dan 0,23–0,29'a düşüyor.
2. **Kural denetimleri kopyaya dayanıklı,** ama tek başlarına ancak yarı dolayında kalıyor. Bu düzende kopyalar kural denetimlerine hiç girmiyor; girdikleri ilk düzende de kayıp küçüktü (0,49'dan 0,45'e).
3. **Uyuşmayı ölçülü saymak ikisinden de iyi olabilir,** ama hangi yöntemin kazandığı kopyanın miktarına bağlı. Karışık miktarlarda, yani önerilen düzende, kopya payını tahmin eden yöntem ötekilerin hepsini geçiyor (en küçük fark 0,036; 1.000 çiftte t ≈ 3,9).

**Sınırı:** kopya payı kuralını yalnız bir kez denedim, ayarlamadım. Bu sayılar yön gösterir, söz vermez.

## 3. Önerilen sorular

1. **Ana iddia:** kimin kopyaladığı söylenmeden öğrenilen dereceler, kopyalama olan dünyalarda da iki ölçüde gerçek güvenilirliklerin sağladığının en az yarısını veriyor mu?
2. **İkinci iddia (Astra'nın önerdiği iddia, aynen):** uyuşmayı ölçülü saymak üç rakibin üçünden de iki ölçüde iyi mi? Rakipler: hep saymak (S-14), hiç saymamak (yalnız kurallar), basit ortak sınır.

Oyuncak G'de ikisine de "olabilir" diyor; Δ hiç bilinmiyor. "Hayır" da işe yarar: ikinci iddia tutmazsa altı karşılaştırmanın hangisinde kanıtın yetmediği görünür ve Tesaron daha basit yöntemde kalabilir.

**Betimsel kalanlar:** S-13'ün kopyalı dünyalardaki kaybı; eşli kopyasız dünyada yeni yöntemin bedeli; ikinci iddianın altı karşılaştırması tek tek.

**Düzen (Astra'nın önerisinden):**
- Bütün çiftler eşit sayıda ortak ifade bildirir; kimin kopyaladığı düzenden anlaşılmaz.
- Kopyalanan ifadeler kural denetimlerinin dışında durur.
- Kopyalama alışkanlığı ikinci dünyada sürer.
- Benim değişikliğim: dört çift, 40'ar ortak ifade; her kopyacı çiftin kopya payı ayrı çekilir. Tek bir pay seçmek kazananı baştan belirlerdi. Astra ikinci görüşünde bu düzeni benimsedi.
- Kopya payı %0 ile %100 arasında, her değer eşit olasılıkla. Bu Astra'nın önerisi: aradaki bir sınırı sonuca bakıp seçmiş olmuyoruz.

## 4. Adımlar

| # | Adım | Ne çıkar | v0.8'de ölçülen makine süresi |
|---|---|---|---|
| 1 | Dünya eki: yeni rapor düzeni. Astra yazar, ben denetlerim (v0.7'deki gibi: dünyayı kestiriciyi yazan yazmaz) | şartname eki, elle örnek | – |
| 2 | En çok üç aday kestirici ve seçim kuralı, keşiften önce yazılır | birer sayfa | – |
| 3 | Kod ve keşif: 1.000 geliştirme çifti | tek aday, G ve Δ'da gerçek büyüklükler | – |
| 4 | Kapı, ön kayıt, Astra'nın bir okuması, dondurma | herkese açık commit | kapı ~4,5 sa, GitHub ~70–80 dk |
| 5 | Salt, koşu, tekrar, kör yeniden hesap | hüküm | koşu ve tekrar 14'er dk |
| 6 | Rapor, Astra'nın bir okuması, yayın | `REPORT_v0.9.md` | GitHub ~70 dk |

**2. adımın üç adayı (Astra'nın önerisi), basitten karmaşığa:**
1. Kurallardan tahmin edilen güvenilirliklerle süzmek, ya hep ya hiç.
2. Aynı tahminlerle her çiftin kopya payını bulup uyuşmayı hafifletmek. Henüz hiç denenmedi.
3. Kopya payını ve dereceleri birlikte tahmin etmek (oyuncaktaki).

**3. adımın kuralları (şimdiden):**
- Daha karmaşık aday yalnız belirgin biçimde iyiyse seçilir: farkın tek yanlı %95 alt sınırı iki ölçüde de, gerçek güvenilirliklerin sağladığının %1'ini aşmalı.
- Seçilen aday üç rakibi iki ölçüde geçmiyorsa ikinci iddia yazılmaz.
- Hiçbir aday iki ölçüde yarıyı geçmiyorsa ön kayıt yazılmaz; bulgu betimsel rapor olarak yayımlanır.

## 5. Yazarın kararları

**Karar 1. İki kaynağın aynı şeyi söylemesi kanıt mı?** (kuram)
- (a) Evet, ama kopyayla açıklanabilen kısmı sayılmaz. **(Önerilen; Astra ile aynı)** Bu kısmın nasıl tahmin edileceği keşifte belirlenir.
- (b) Evet, her zaman (v0.8'deki gibi).
- (c) Hayır, yalnız kural denetimleri kanıttır.
- *Varsayım:* kopya, bağımsız uyuşmadan yeterince ayırt edilebilir. *Yanlışsa:* şişmiş dereceler, sorgulanması gereken uyuşmayı haklı çıkarır. *En güçlü itiraz:* iki iyi kaynak da çok uyuşur; onları kopyacı sanabiliriz.

**Karar 2. Kopyalayan kaynağın "gerçek güvenilirliği" nedir?** (kuram)
- (a) Bütün raporlarının doğruluk payı, kopyalar dahil. **(Önerilen; Astra ile aynı)**
- (b) Yalnız kendi raporlarının doğruluk payı.
- *Varsayım:* derece, kaynağın söylediğine ne kadar güvenileceğini anlatır. *Yanlışsa:* bilgisini değil çıktısını ölçmüş oluruz. *En güçlü itiraz:* iyi kaynağı kopyalayan kötü kaynak yüksek derece alır.

**Karar 3. Ne iddia edilsin?**
- (a) Yarı eşiği ve "yalnız kurallardan iyi" (taslak 2'deki önerim; geri çektim).
- (b) Astra'nın önerisi: üç rakibi iki ölçüde birden geçen tek iddia; yarı eşiği yalnız betimsel.
- (c) İkisi birden, ayrı hükümlerle: ana iddia yarı eşiği, ikinci iddia Astra'nınki aynen. **(Önerilen)**
- *Varsayım:* iki soru da ayrı bir hükme değer: yöntem yeterince iyi mi, basit yöntemlerden iyi mi? *Yanlışsa:* gereksiz bir hüküm daha taşırız. *En güçlü itiraz:* iki iddia, hata payını bölüşmek zorunda; ana iddia tutmazsa ikincisi v0.8'deki gibi daha sıkı düzeyde (0,01) sınanır.
- *Neden (b) değil:* Astra'nın kendi itirazı şu: kazanan yöntem mutlak olarak zayıf kalabilir. (c) bunu ayrı bir hükümle yakalar, onun iddiasından da bir şey eksiltmez.

**Kapsam (Astra ile aynı):** yalnız kopyalama. Kopyasız ortak yanılma, kopya zincirleri, kopyanın yönünü bulma ve gerçek veri dışarıda.

## 6. Astra ile ayrıştığımız ve düzelttiği yerler

| Konu | Astra | Sonuç |
|---|---|---|
| Oyuncağımda kopyaların yeri | Hep kural denetimindeki ifadelerdeydi; bu işi kolaylaştırıyor | **Haklı.** Yeni düzende yeniden hesapladım; §2 o sayılardır |
| "Ayıklamanın kopyasız dünyada bedeli yok" (taslak 1) | Bağımsız çiftler de ayıklanıyor | **Haklı.** Çift başına 40 ortak ifadede bedel 0,02–0,04 |
| "İkinci dünyadaki puanlama kopyadan şişmez" (taslak 1) | Derecesi daha yüksek bir kopya puanı yükseltebilir | **Haklı,** cümle çıkarıldı |
| Taslak 1'deki süzgeci olduğu gibi dondurmak | İlk görüşünde önerdi, yeni sayılarla **geri çekti** | Üç adaydan biri oldu; aday keşifte seçilir |
| 40 ortak ifade, yarı kopya | İlk görüşünde en küçük düzen olarak önerdi | **Yetersizdi:** kopyacılar bilinse bile oran 0,50'den ancak 0,54'e çıkıyor. Miktarı artırdım; Astra yeni düzeni benimsedi |
| "Astra'nın tek iddiasının tutması baştan çok zor" (taslak 2) | – | **Yanlıştım:** karışık kopya miktarında bir aday G'de üç rakibi de geçiyor |
| Kopya payının aralığı | %0–100; benim %25 sınırım sonuçlardan sonra seçilmişti | **Kabul** |
| Uyuşmanın ölçüsü yalnız kurallardan mı gelsin? (karar 1) | İlkeyi şimdi, tahmin yöntemini keşifte belirleyin | **Kabul,** karar 1'in sözü değişti |
| İddiaların yapısı | Tek ortak iddia, yarı eşiği betimsel | Karar 3: iddiası aynen alındı, yarı eşiği de hükümlü kaldı |

## 7. v0.9'dan sonrası

Gerçek veri. Koşullar v0.8 yol haritasındaki gibi: kaynakları belli, doğruluğu dışarıdan bilinen, yeterince denetim içeren, kuralları cevaplara bakmadan yazılabilen küçük bir alan.
