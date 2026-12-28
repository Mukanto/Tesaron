# Tesaron v0.8 yol haritası (öneri, taslak 2, 2026-12-28)

**Durum:** öneri; hiçbir adım onaylı değil. Dayanak: `REPORT_v0.7.md`, yayımlanmış kayıtlardan yapılan keşif (`kesif/`, yeni dünya üretilmedi) ve Astra'nın bağımsız görüşü (`isler/v08_yol`; hangi seçeneği önerdiğimi bilmiyordu). Taslak 1 Astra'dan önce yazılmıştı; değişenler §6'da.

## 1. v0.7 neden yarıda kaldı? (keşif, hüküm değil)

**Bulunan kusur:** S-12, hiçbir denetime girmemiş raporu "temiz" sayıyor. v0.7'nin dünyalarında bu hep aynı biçimde oluyor: her dünyada iki kaynağın 16'şar raporunu denetleyecek başka rapor yok. Bu iki kaynak ortalama 0,058 haksız puan alıyor; bu, derecelerdeki gürültüden büyük.

| Düzeltilmiş derece (denetlenmemiş rapor sayılmaz) | S-12 | Düzeltilmiş | Dayanak |
|---|---|---|---|
| G oranı (gerçek güvenilirlik = 1; eşik 0,50) | 0,481 | **0,540** | 1.000 çift |
| Δ oranı | 0,45 | 0,61 | yalnız 20 çift, güvenilmez |

- G'de kazanç 0,0089 (standart hata 0,0011).
- Aynı 20 çift G için de 0,61 gösteriyordu; 1.000 çift 0,54 dedi. **20 çiftlik sayılar yön gösterir, büyüklük göstermez.**
- v0.7'nin hükmü değişmez: S-12 dondurulmuştu ve sınanan oydu.

**Kalan eksik:** bir denetim bozulunca içindeki bütün raporlar suçlanıyor. Suçlanan raporların %62'si doğru. (Suçlama yine de bilgi taşıyor: yanlış raporların payı genelde %23, suçlananlarda %38.)

**Daha fazlası var mı?** Denetimi kimin bozduğunu ortakların güvenilirliğine göre tartan bir istatistik modeli 20 çiftte düzeltilmiş dereceden biraz iyiydi (0,66'ya karşı 0,61). Bu fark 20 çiftle gösterilemez.

## 2. Önerilen sorular

1. **Ana iddia, v0.7'nin sorusu, düzeltilmiş kestiriciyle:** denetlenmemiş rapor kanıt sayılmazsa, etiketsiz öğrenilen dereceler iki ölçüde de gerçek güvenilirliklerin sağladığının en az yarısını veriyor mu?
2. **İkinci iddia:** ortakların güvenilirliğini tartmak, bu basit sayımdan iki ölçüde de daha iyi mi?

İlki geçerse bile sürpriz değil; keşif bunu bekletiyor. Asıl bilinmeyen ikincisi: Tesaron kanıtı basitçe saymalı mı, yoksa kimin söylediğine göre tartmalı mı? "Hayır" cevabı da değerli, çünkü basit yöntemde kalmanın gerekçesi olur.

**Aynı kalanlar:** dünyalar, ölçüler, eşik, N = 1.000, koşu düzeni. **Dışarıda kalanlar:** K'nin tekrarı, kopyalayan kaynaklar, daha büyük dünyalar.

## 3. Adımlar

| # | Adım | Ne çıkar | v0.7'de ölçülen makine süresi |
|---|---|---|---|
| 0 | Keşif: 1.000 yeni geliştirme çifti, ayrı ad alanında | iki kestiricinin gerçek büyüklükleri, G ve Δ'da | – |
| 1 | S-13'ün (basit sayım) ve tartan kestiricinin tanımı, elle örnek | birer sayfa; toplama sırası da yazılı | – |
| 2 | v0.7 tasarımından ayrılan maddeler, kod, denetim | iki ayrı yoldan hesap | – |
| 3 | Kapı | yanlış sistemler yine kalmalı | 13 çekirdek saati |
| 4 | Ön kayıt, Astra'nın bir okuması, dondurma | herkese açık commit | testler 40 dk, GitHub 70 dk |
| 5 | Salt, koşu, tekrar, kör yeniden hesap | hüküm | 2 sa + 2 sa 15 dk |
| 6 | Rapor, Astra'nın bir okuması, yayın | `REPORT_v0.8.md` | testler 40 dk, GitHub 70 dk |

**0. adımdan sonra durma kuralı (keşiften önce yazılır):**
- Tartan kestirici basit sayımı geçmiyorsa ikinci iddia yazılmaz; v0.8 yalnız ana iddiayla yürür.
- Basit sayım da iki ölçüde yarıyı geçmiyorsa ön kayıt yazılmaz; bulgu betimsel rapor olarak yayımlanır, v0.4'teki gibi.

**v0.7'den dersler:** salt hiçbir komuta argüman olmaz; plan dosyasında yerel klasör yolu durmaz; ajan şablonlarında örnek sonuç bulunmaz; toplama sırası şartnamede yazar; yineleme yönergesi baştan başka bir klonda denenir; **20 çiftlik keşiften büyüklük çıkarılmaz.**

## 4. Yazarın kararları

**Karar 1. Hiç denetlenmemiş rapor kaynağın lehine sayılsın mı?** (kuram)
- (a) Hayır; yalnız denetlenen raporlar sayılır. **(Önerilen; Astra ile aynı)**
- (b) Evet, S-12'deki gibi; o zaman rapor sayısı artırılır.
- *Varsayım:* denetlenmemiş olmak bir şey söylemez. *Yanlışsa:* az denetlenen kaynaklar gereksiz yere 0,50'ye yaklaşır. *En güçlü itiraz:* düzeltme sonuç görüldükten sonra bulundu; bu yüzden yeni dünyalarda sınanmalı.

**Karar 2. Eşik**
- (a) Yarı kalsın. **(Önerilen; Astra ile aynı)**
- (b) 0,60.
- *Varsayım:* yanıtsız soru hâlâ aynı. *Yanlışsa:* geçmesi beklenen bir testi geçmiş oluruz. *En güçlü itiraz:* 0,54 bilindikten sonra yarı kolay görünür. Eşiği sonuca bakıp yükseltmek de aynı hatanın tersi olurdu; sayı ön kayıtta açıklanır.

**Karar 3. Kopyalayan kaynaklar**
- (a) Bütünüyle v0.9'a. **(Önerilen; Astra'nın görüşü, benimki değişti)**
- (b) v0.8'de betimsel kol.
- *Varsayım:* önce bağımsız kaynaklarda kanıtın nasıl sayılacağı kesinleşmeli. *Yanlışsa:* kazanan kestirici ilk gerçekçi koşulda bozulur ve bunu bir sürüm geç öğreniriz. *En güçlü itiraz:* asıl zor soru erteleniyor.

## 5. v0.8'den sonrası ve gerçek veri

- **v0.9:** birbirinden kopyalayan ve birlikte yanılan kaynaklar, hükümlü.
- **Gerçek veri, v0.9'dan sonra.** Koşulları: kaynakları belli, doğruluğu dışarıdan bilinen, yeterince denetim içeren, kuralları cevaplara bakmadan yazılabilen küçük bir alan. Derecenin ne zaman kullanılmaması gerektiği de önceden yazılmış olmalı.

## 6. Astra ile ayrıştığımız yerler

| Konu | Astra | Sonuç |
|---|---|---|
| "Uyumu ödüllendirmek" | Tutan denetim payı, 1 eksi ihlal oranına eşittir; yenilik uyum değil, payda olabilir | **Haklı.** Sınandı: kazancın tamamı paydadan. Karar 1 buna göre yeniden yazıldı |
| Ana karşılaştırma | Rapor başına eşit ağırlık, basit sayımı geçmeli | **Bu dünyalarda anlamsız:** denetlenen her rapor tam bir denetime giriyor, iki kestirici aynı dereceyi veriyor. Astra bu olasılığı risk olarak yazmıştı. Yerine tartan kestirici kondu |
| İddiaların yapısı | Yarıya ulaşmak ve basit sayımı geçmek tek ortak iddia | **Ayrı tuttum:** ortak iddia kalırsa hangisinin kaldığı ilk bakışta görünmez, v0.7'nin sorusu yine yanıtsız kalır |
| K'nin tekrarı, kopyalama | Dışarıda | **Kabul** |
