# Tesaron v0.8: tasarım, taslak 1 (2026-12-28)

**Dayanak:** yol haritası ve yazarın üç kararı (2026-12-28), keşif (`KESIF_PLANI.md`, sonuç aşağıda), tanımlar (`SPEC_v0.8_estimators.md`). Burada yalnız v0.7 tasarımından ayrılan maddeler var; yazılmayan her şey v0.7'deki gibidir (`prereg/v07/background/DESIGN_evaluation.md`, `PREREG_v0.7.md`).

## 1. Keşfin sonucu (1.000 geliştirme çifti; hüküm değil)

| | G oranı | Δ oranı | C2'nin t'si | C4'ün t'si |
|---|---|---|---|---|
| S-12 (v0.7) | 0,482 | 0,476 | −1,73 | −2,22 |
| **S-13, basit sayım** | **0,542** | **0,540** | 4,21 | 3,83 |
| **S-14, tartan** | **0,593** | **0,592** | 9,33 | 8,97 |

S-14 − S-13 farkının t'si G'de 5,01, Δ'da 5,07. Önceden yazılan kurala göre iki iddia da ön kayda giriyor. Bağımsız program 20 çiftte 240 değerin hepsini aynı buldu.

**Dürüst okunuşu:** asıl koşunun geçmesini bekliyoruz (normal yaklaşımla ana iddia yaklaşık %98, ikinci iddia %99'un üstünde). Koşu, bilinmeyen bir şeyi keşfetmekten çok, düzeltmenin yeni ve önceden taahhüt edilmiş dünyalarda da tuttuğunu denetler. Ön kayıt bu sayıları açıkça yazar.

## 2. İddialar ve testler

| İddia | Çift değeri | Tek yönlü düzey |
|---|---|---|
| **Ana iddia:** S-13 iki ölçüde de en az yarı | C2 = G(S-13) − ½G(r) ve C4 = Δ(S-13) − ½Δ(r); ikisi de geçmeli | 0,04 |
| **İkinci iddia:** S-14, S-13'ten iyi | D2 = G(S-14) − G(S-13) ve D4 = Δ(S-14) − Δ(S-13); ikisi de geçmeli | ana iddia geçerse 0,05, geçmezse 0,01 |

- Düzeyler v0.7'nin düzeninin aynısı; toplam nominal hata 0,05. İkinci iddia ana hükmü değiştirmez.
- K yok. S-14'ün yarıya göre durumu betimseldir, iddia değildir.
- Test, karar formülü ve kritik değerler v0.7'nin dondurulmuş koduyla aynı.

## 3. Dünyalar ve kollar

- Üreteç, ayar (g = 2, J = 40), uygunluk ve N = 1.000 aynı. Tohum satırı `TESARON-V08-STUDY|{çekirdek}|{salt}|pair|{i}`.
- Dışarıda bırakılan tohumlar: v0.7'nin iki geliştirme tohumu ve v0.7 takviminin 1.000 tohumu.
- Kollar: S-13, S-14, r; betimsel olarak S-12, rapor sayısı ve eşit dereceler. "Kuralsız" ve "sınıf olgusuz" kollar yok.

## 4. İki ayrı hesap yolu

| Ne | Birinci yol (kayda geçen) | İkinci yol | Uyuşma |
|---|---|---|---|
| Denetimler | kurallardan doğruluk tablosuyla | ifadeler üzerinden doğrudan tarama | aynı liste |
| S-13 | sayım, kesir | S-12'nin suçladığı raporlar ve denetlenen rapor sayısı | tam aynı |
| S-14 | formül, `fsum` | hata örüntülerini sayan ya da dizili hesap | her derece 10⁻⁸ içinde; G ve Δ tam aynı |
| G, Δ | v0.7'nin iki yolu | | tam aynı |

S-13'ün ikinci yolu yalnız şu üç koşulda geçerlidir: denetlenen her rapor tek denetimdedir; bir denetimin raporları ayrı kaynaklardandır; S-12'nin suçladığı her rapor bir denetimdedir. Bu dünyalarda üçü de kuruluştan tutar; kod her çiftte denetler, tutmazsa durur. (İkinci ve üçüncü koşul kodlayıcının uyarısıyla eklendi, 2026-12-28.)

**S-14'ün durma kuralı** (2026-12-28, kapıdan önce, kodlayıcının bulgusuyla): değişim 10⁻¹²'nin altına inince, en geç 50.000 adımda durur; o adımın q'ları kullanılır. Çok ender dünyalarda ilk koşul hiç sağlanmıyor; eski kuralda (200.000 adımda hata) böyle tek bir çift asıl koşuyu durdururdu. Keşifte en yavaş çift 12.153 adımda durduğu için hiçbir keşif sayısı değişmez. Sınıra takılan çiftlerin sayısı raporda yazılır.

İki yolun G ve Δ'da tam aynı olması koşulu denendi: 1.000 keşif çiftinin hepsinde iki yol S-14 için aynı kesirleri verdi, bir çiftin iki derecesi arasındaki en küçük aralık 7,8·10⁻⁶ idi. Yuvarlamanın koşuyu durdurma olasılığı önemsiz.

## 5. Kapı

v0.8 değerlendirmesi v0.7'nin dondurulmuş `worldgen/` ve `evaluation/` kodunu değiştirmeden çağırır; özetleri denetlenir. Bu yüzden v0.7 kapısının o kod için bulduğu sonuçlar geçerli kalır (N2, N3, N7, B1, P1). Yeni kapı yalnız yeni olanı sınar:

| Koşul | Beklenen | Sınır (500 deney × 1.000 çift) |
|---|---|---|
| **N1** eşit güvenilir kaynaklar: S-13 ve S-14'ün ham G ve Δ'sı | sıfır | her biri en çok 38 yanlış geçme |
| **N1** ikinci iddianın birlikte testi | sıfır | en çok 38 |
| **N8** ikiz dünya: aynı kaynaklar için bağımsız iki A; S-14(A₁) − S-14(A₂), S-13 için de | ortalama tam sıfır, sıfırdan farklı oynama | her biri en çok 38 |
| **T** ve **N6** gerçek ve ters çevrilmiş dereceler S-13'ün yerinde | geçer / kalır | birer deney |
| **P2** S-13 − S-12, normal dünyalar | geçer | bir deney |

**İkizlerin kuruluşu:** güvenilirlikler bir kez çekilir; A₁ ve B olağan çift gibi, A₂ aynı güvenilirliklerle ayrı akışlardan üretilir. Güvenilirlikler ve B verildiğinde A₁ ile A₂ bağımsız ve aynı dağılımlıdır, bu yüzden farkın ortalaması tam sıfırdır.

**Düzeyler:** N1'de ham G ve Δ 0,04'te, D2 ve D4 0,05'te; N8'de farklar 0,05'te. Doğru bir testin 0,05 düzeyinde 38'i aşma olasılığı satır başına %0,5, 0,04 düzeyinde on binde birin altındadır; kapının yalnız rastlantıyla kalma olasılığı bu yüzden en çok birkaç yüzdedir. Kalırsa tohum ya da sınır değiştirilmez, yazara gelinir.

N8 ikinci iddianın asıl sınavıdır: iki kol gerçek bilgi taşır, ama aralarında hiçbir fark yoktur. Yan yatma denetimi v0.7'deki gibi (500.000 çiftte |z| ≤ 4).

## 6. Körlük

Büyüklükler keşiften biliniyor ve açıklanıyor; saklanacak bir şey yok. Kalan yasak: dondurmadan önce `study` ad alanında dünya üretilmez, asıl koşu ve tekrarı bitene kadar değer gösterilmez.

## 7. v0.7'den dersler (koda ve işleme giren)

1. Salt hiçbir programa argüman olarak verilmez; sürücü dosyadan okur, kopya araması da dosyadan okuyan bir araçla yapılır.
2. Plan dosyası yerel klasör yolu taşımaz; başka bir klonda aynı plan aynı özeti verir.
3. Yineleme yönergesi dondurmadan önce başka bir klonda, Windows ve Linux'ta denenir.
4. Özet yazan program salt'ı ve planı hiçbir zaman ekrana basmaz.
5. Yeniden hesap ajanının şablonlarında örnek karar bulunmaz.
6. Toplama sırası ya yazılır ya da `fsum` ile önemsizleştirilir.

## 8. Kod sırası (her parça yeni bir kodlayıcı, her parçadan sonra denetim)

1. Kestiriciler, iki yoldan, elle örnekle.
2. Çift değerleri, testler, hüküm, basılan metinler.
3. Kapı (yalnız kod; koşusu ayrı onaylı).
4. Sürücü, dondurma aracı.

## 9. En zayıf noktalar

- **Sonuç bekleniyor.** Değeri, düzeltmenin önceden taahhütle doğrulanmasında; şaşırtıcılığında değil.
- **S-13, v0.7'nin sonucuna bakılarak bulundu.** Bu yüzden hüküm yalnız yeni dünyalardan çıkar.
- **S-14 az bilgiyle kararsız:** elle örnekte 1/2'ye çöküyor, keşifte 402 çiftte en az bir kaynağı 1/2'nin altına koydu. Rapor bunu, adım sınırına takılan çiftlerle birlikte sayıyla verir.
- **İkisi de bağımsız yanılma varsayımına dayanır.** Kopyalayan kaynaklar v0.9'un sorusudur.
