# v0.7 üreteç şartnamesi, taslak 2: denetim (ana oturum, 2026-12-25)

**Metin:** `SARTNAME_uretec_taslak2_Astra.md` (Astra, yüksek efor; SHA-256 `90e9febc…`). Ölçütler yanıttan önce yazıldı (`isler/v07_uretec3/KARSILASTIRMA_KURALI.md`). Betikler: `denetim_betikleri/`. G, C4 farkı ve K hiçbir üretilmiş dünyada hesaplanmadı.
**Sonuç:** dünya sağlam ve taslak 1'den belirgin biçimde iyi. Bir düzeltme gerekiyor (B'deki puanlama). "Test gerçekten kalabilsin" isteğim ise karşılanmadı; nedeni taslak değil, isteğin kendisi.

## Ne sınandı

| Konu | Sonuç |
|---|---|
| Yapı: 9 ayarda 18 dünya, sayılar, yinelenen kaynak yok | tuttu |
| §4.4 suçlama kuralı, gerçek kestiriciyle (`estimate_support`) karşılaştırma | 18 dünyada fark yok |
| Sınıf merkezleri, gerçek `pcm_fit` ile | kare üyelik güncellemesi doğru; merkezler sınırda, çökme yok |
| Beklenen sayılar (OR, çelişki, suçlanan rapor, üçlü moment) | tam kesirlerle yeniden hesaplandı, tuttu |
| §8.1–8.3 örneklerinin dereceleri, §8.2'nin AUC'leri, §8.4'ün eşitsizlikleri | gerçek kodla tuttu |
| Kuralların geçerliliği, yapının bağımsızlığı, uygunluk ispatı | okundu, doğru (aşağıdaki düzeltmeyle) |
| Beklenen etki yazma yasağı | uyulmuş |

Dört ek koşul: (1) sekiz kuralın sekizi iki öncüllü, dördü yanılabilen sınıf kanıtını kullanıyor: **uyuyor.** (2) Rapor sayıları 107–135 arası, güvenilirlikten bağımsız: **uyuyor.** (3) Doğru rapor suçlanabiliyor: uyuyor; testlerin kalabilmesi: **yalnız çok nadir hata dizilişleriyle gösterilmiş** (aşağıda). (4) İspatlar yeniden yazılmış: **uyuyor.**

## Düzeltme 1: B'deki puanlama (benim görev metnimdeki eksik)

Astra, B'de de 0,7 eşiği varsaydı ve teyit istedi. Gerçek puanlayıcı (`audit/v06/scores.py`, `initial_facts`) eşik uygulamıyor: sıfırdan büyük her sınıf derecesi bir olgu. Uzak sınıfın derecesi 0,00775, yani o da giriyor.
- Her C düzeninde iki sınıfın kuralları da çalışıyor; D'de başın karşıt işareti her zaman var. D'nin beklenen büyüklüğü 143 değil 239 (62,6 doğru, 176,4 yanlış). İki dünyada ölçülen: 233 ve 236.
- Bunların yaklaşık 96'sı hep 0,00775 puan alıyor ve derecelere tepki vermiyor. C4 bir fark olduğu için geçerliliği bozulmuyor, ama D'nin AUC'si tek başına okunursa yanıltır (H1'deki OC gibi). Raporda ayrıca yazılmalı.
- Uygunluk ispatı ayakta: D'nin doğru/yanlış ifadeleri yine yalnız B'nin çekirdek hatalarına bağlı, artık sınıf kaymasına bile bağlı değil.
- Yeniden yazılacak yerler: §2.5, §2.8, §4.3, §7.9, §8.4'ün D bölümü, §2.6'daki eşik cümlesi. A tarafı (0,7 eşiği) doğru.
- Eşiği B'ye eklemek sistemi değiştirir; önermiyorum.

## Asıl nokta: C2'nin yönü yine tasarımdan geliyor

Bir rapor, düzenindeki öteki hataların sayısı çift ise yanlışken, tek ise doğruyken suçlanıyor. Bütün hata oranları ve sınıf kayması ½'nin altında olduğu için tek sayıda hata her zaman daha az olası. Demek ki **yanlış rapor doğru rapordan her zaman daha çok suçlanıyor.** Açık yazılışı: C'de beklenen suç 14g·½(1 − (1−2p_f)·a_i·ort(a_j)), R'de 63·½(1 − a_i·ort(a_j a_k)), a = 2r − 1; ikisi de r_i büyüdükçe düşüyor. 9.000 güvenilirlik/ayar bileşiminde de sayısal olarak doğrulandı. E[G]'nin işareti ayrıca ispatlanmadı, ama beklenen yön açık.

Astra'nın §8'i kalmanın mümkün olduğunu yüzlerce raporun hatasını elle seçerek gösteriyor; bu, ortalama hakkında bir şey söylemiyor. Metin bunu saklamıyor ("neither construction establishes the average behavior"), ama yönün belli olduğunu da açıkça yazmıyor.

**Üçüncü taslak bunu çözmez.** Başka bir kural türünü (VE kuralı, r4 = r2 ∧ r3) elle denedim: suç farkı yine yanlış raporun aleyhine, ½·s·(2t − 1) > 0. Genel ispatım yok, ama neden ortak: kaynaklar şanstan iyi, hataları bağımsız ve yapı güvenilirliği ele vermiyor. Bunlar sözleşmenin kendisi. Kurallı bir kestirici bu koşullarda iyi kaynağı ortalamada kayırır. Testin kalabilmesini dünyadan istemem yanlış yerdi; **bunu ölçüt sağlamalı.**

## Öneri

1. Taslak 2'nin dünyası kabul edilir; düzeltme 1'i Astra yazar (kendi sorusunun yanıtı).
2. C2 ve C4'ün ölçütü "sıfırdan büyük" yerine **"gerçek güvenilirliklerin verdiğinin en az yarısı"** olur:
   - C2: ortalama[G(öğrenilen) − ½·G(gerçek)] > 0
   - C4: ortalama[fark(öğrenilen) − ½·fark(gerçek)] > 0

   Gerçek güvenilirlikler sentetik dünyada biliniyor; aynı dünyada aynı kod onlarla da koşar. Test böylece "yön doğru mu" yerine "ne kadarını yakalıyor" diye sorar ve gerçekten kalabilir. "Sıfırdan büyük" sonucu betimsel verilir. K'nin ölçütü değişmez.
3. Ön kayıt, C2'nin yönünün tasarımdan beklendiğini açıkça yazar.

**Üç satır (temel karar)**
- **Varsayım:** ana iddianın değeri etkinin varlığından değil, büyüklüğünden gelir.
- **Yanlışsa ne çöker:** yeni ölçüte gerek kalmaz; "sıfırdan büyük" yeter, ama H1'deki gibi az şey söyler.
- **En güçlü itiraz:** "yarısı" bir seçimdir; veriden türemez. Karşılığı: hiçbir etki değeri görülmeden şimdi yazılıyor ve sayıyı yazar seçiyor. Not: yalnız kabaca sinyal/gürültü düşündüm; sonuç iki yöne de açık göründü, G hesaplanmadı.

## Küçük notlar
- Her çelişki tek düzenin içinde kaldığı için "çıkarınca ne değişir" hesabı, uyuşmazlığa katılanı saymakla aynı sonucu veriyor. Basit bir özel program aynı dereceleri bulur (Astra §10.2 ve §9.2'de yazıyor). Basılan cümle "genel mantıksal çıkarım" diyemez; iki basit karşılaştırıcı hükümsüz koşulur.
- §5.4'ün M5, M6 aralıkları sınanmamış tasarım yargısı; hiçbir ayar uymazsa kural "dur ve yayımla".
- Gerçek kestirici bu dünyada dünya başına yaklaşık 10–15 saniye sürdü (düşük öncelik, tek süreç). Kapının çok sayıda benzetimi için §4.4'ün hızlı hesabı gerekir; ikisinin eşitliği sınanır.

## Ek: düzeltme geldi (2026-12-25, 03.44)
- Astra'nın düzeltmesi `SARTNAME_duzeltme_Astra.md`; betikle taslağa işlendi: **`SARTNAME_uretec.md`** (SHA-256 `2cb9edd1…`). Yalnız eski varsayıma dayanan 11 yer, bir tablo satırı ve üç durum notu değişti.
- Beklenen sayılar yanıttan önce yazdığım sayılarla aynı: D 62,622 doğru, 176,442 yanlış, 96,390 zayıf puanlı. İki dünyada ölçülen 233 ve 236 ile uyumlu (beklenen 239).
- Uygunluk ispatı okundu: artık yalnız C başlarının ve R raporlarının hatalarına bağlı, sınıf kaymasına değil. §7.9'un sınama tablosu elle doğrulandı. Merkezlerin yakınsama sınırı yeniden hesaplandı (0,112 < 0,12).
- Karar gereken kusur kalmadı. Kodlayıcıya giderken "taslak 1'deki gibi" denen 11 parça ek olarak verilir.
