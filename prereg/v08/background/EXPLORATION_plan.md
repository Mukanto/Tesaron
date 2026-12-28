# v0.8, 0. adım: keşif planı (hiçbir sonuç görülmeden yazıldı, 2026-12-28)

**Onay:** "Üç kararda da önerilerini onaylıyorum, keşif adımına geç" (2026-12-28).
**Amaç:** iki kestiricinin gerçek büyüklüğünü görmek ve v0.8'in iddialarını seçmek. Hüküm değildir; sayıları v0.8'in ön kaydında açıklanır.

## Dünyalar
v0.7'nin dondurulmuş üreteci (g = 2, J = 40), 1.000 yeni çift, tohumlar 0–999, kendi ad alanı ve öneki. v0.7'nin çiftleri, kapı ve ayar dünyaları kullanılmaz. Bu çiftler v0.8'in asıl koşusuna giremez.

## Kestiriciler (A'dan, etiketsiz)
**Denetim:** (i) aynı ifade hakkında iki rapor; (ii) bir dışlayıcı-veya kuralının bağladığı üç ifade için birer rapor; sınıf ifadesinin yerini A'da kabul edilen sınıf olgusu (üyelik ≥ 0,7) tutabilir. Bütün uygun seçimler ayrı denetimdir. Denetim, ifadeler birlikte doğru olabiliyorsa *tutar*.

- **S-12:** v0.7'deki gibi, karşılaştırma için.
- **S-13, basit sayım:** d = (H + 1) / (T + 2). T, kaynağın girdiği denetimlerin sayısı; H, bunlardan tutanlar. Bir denetim bir kaynağa bir kez sayılır.
- **S-14, tartan:** her kaynağın ve sınıf olgularının (dokuzuncu "kaynak") bir q değeri var, hepsi 3/4'ten başlar. Bir denetimdeki ifadeler birbirinden bağımsız yanılıyor sayılır; tutan denetimde yanlış sayısı çift, bozulanda tektir. Her adımda:
  1. her denetimdeki her ifadenin yanlış olma olasılığı, öteki ifadelerin q değerlerinden Bayes kuralıyla hesaplanır;
  2. q = (doğru olma olasılıklarının toplamı + 1) / (T + 2).
  En büyük değişim 10⁻¹²'nin altına inince durur (en çok 10.000 adım). Toplamlar `math.fsum` ile; derece 10⁻⁹'a yuvarlanmış kesir.
- **r:** gerçek güvenilirlikler.

## Ölçüler
v0.7'nin G, Δ, C2 ve C4'ü. Her kestirici için ortalama, standart hata, oran; S-13 − S-12 ve S-14 − S-13 farkları aynı çiftlerde.

## Karar kuralı
1. **Ana iddia (S-13 en az yarı):** C2 ve C4'ün ikisinde de t ≥ 3 ise ön kayda girer. İkisi de 1,75'i geçiyor ama biri 3'ün altındaysa sayılarla yazara sorulur. Biri 1,75'in altındaysa ön kayıt yazılmaz.
2. **İkinci iddia (S-14, S-13'ten iyi):** fark G'de ve Δ'da t ≥ 3 ise girer; değilse yazılmaz.
3. t ≥ 3, aynı büyüklükte yeni bir koşuda her testin yaklaşık %90 olasılıkla geçmesi demektir.

## Sınırlar
Tek koşu, ayar yok. Kod hatası bulunursa onarılır, aynı tohumlarla yinelenir ve yazılır. Tanımlar sonuçtan sonra değişmez; yeni bir fikir çıkarsa ayrı bir keşif olur ve onay ister.

## Denetim
S-12'nin oranı v0.7'nin 0,481'ine yakın çıkmalı (üç standart hata içinde). 20 çift ayrıca kendi yazdığım, sürücünün kodunu kullanmayan programla hesaplanır; dereceler tam, G ve Δ kesir olarak aynı olmalı (S-14'te 10⁻⁹).

## Ek (2026-12-28 00.55, hiçbir G, Δ, C2, C4 değeri görülmeden)
İlk koşu 720 kayıttan sonra durdu: S-14, 387 numaralı çiftte 10.000 adımda yakınsamadı. O çiftin yalnız yakınsamasına bakıldı; 12.153 adımda duruyor. Üst sınır sayısal bir korumaydı, tanımın parçası değil; **200.000 adıma** çıkarıldı. Durma koşulu (10⁻¹²), başlangıç ve formüller aynı. Bütün 1.000 çift aynı tohumlarla baştan hesaplanır; yarım kalan ilk klasör saklanır ve hiçbir değerine bakılmaz.
Not: bu çiftte bazı q değerleri 0,5'in altında kaldı ve yakınsama çok yavaştı. S-14'ün bilgi az olduğunda kararsızlaşabileceğinin işareti; sonuçla birlikte değerlendirilecek.
