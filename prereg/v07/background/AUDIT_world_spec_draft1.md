# v0.7 üreteç şartnamesi, taslak 1: denetim (ana oturum, 2026-12-25)

**Metin:** `SARTNAME_uretec_taslak1_Astra.md` (Astra, yüksek efor; SHA-256 `5eca136f…`). Ölçütler yanıttan önce yazıldı (`isler/v07_uretec2/KARSILASTIRMA_KURALI.md`).
**Sonuç:** sözleşmeye uyuyor, ama ana testin sonucunu baştan belirliyor. Bu hâliyle kodlanmasını önermiyorum.

## Sözleşme

| Madde | Sonuç |
|---|---|
| Yapı doğruluktan ve güvenilirlikten bağımsız; yeniden çekme yok | uyuyor (yapı kendi rastgele akışından, önce kurulur) |
| Kaynaklar değiş tokuş edilebilir; A ile B yalnız güvenilirlikleri paylaşır | uyuyor |
| Hatalar bağımsız; bildirme sıklığı doğruluğu ele vermez | uyuyor; belirlenimci ve istatistiksel sınama yazılmış |
| Kurallar üretilen dünyada geçerli | uyuyor |
| Kapı durumları N1, N3, N5, B1 | kurulabiliyor; B1 normal yoldan ayrılmış |
| Ayar seçimi etiketsiz | uyuyor; 9 noktalı ızgara ve hedefler önceden yazılmış |
| Verilen sayılar | yeniden hesapladım, hepsi tuttu |

Engelleyici sözleşme ihlali yok. Astra'nın iki açıklaması (bağımsızlığın tam anlamı; uygunluk koşulunun bağımsızlığı bozmaması) doğru ve alınmalı.

## Asıl sorun: sonuç baştan belli

Dünya şöyle: üç ilişki aynı gerçeğin üç adı; kurallar yalnız adı çeviriyor (`r0 → r2`, `r1 → r2`). Her konuda tam iki kaynak konuşuyor, her kaynak eşit sayıda rapor veriyor.

1. **C2 bir teorem.** Bu dünyada kestirici, "kaç kez uyuşmadım" sayacına iner (kısa kaba kuvvetle doğruladım). Bütün güvenilirlikler 0,5'in üstünde olduğu için daha iyi kaynağın uyuşmazlığı her karşılaştırmada daha az olasıdır; rapor sayıları eşit olunca E[G] > 0 kâğıt üstünde çıkar. Test, sistemi değil kodun doğruluğunu sınar.
2. **K neredeyse kesin.** Kurallar karşılaştırma sayısını 3'ten 12'ye çıkarıyor ve yanlış yönlendiremiyor. "Kural" burada eş anlamlı sözcük listesi.
3. **D, OR'un kopyası.** Türetilen her ifade tek raporun çevirisi; iki öncülden çıkarım yok.
4. **Sınıf kanıtı hiçbir ölçüte dokunmuyor.** Basılan cümledeki "sınıf prototipleri verilmiş olarak" sözü boşa düşer.
5. Astra da iki ifadeyi eşleştirip uyuşmazlık sayan basit bir programın üç testi de geçeceğini yazıyor.

Bu, v0.6'da H1'de yaşadığımızın benzeri: kalması neredeyse olanaksız bir test. Yanlış derecelere karşı koruma var, ama doğru sistem için risk yok.

**Kaynağı benim görev metnim:** "sözleşmeyi sağlayan en basit dünya" istedim; testin gerçekten kalabilmesini istemedim.

## Seçenekler

- **(a)** Olduğu gibi kabul. En sade ve en denetlenebilir yol; ama başarı "kod doğru" demekten öteye geçmez.
- **(b)** İkinci taslak, dört ek koşulla (öneri). İskelet kalır: tohum akışları, yapının önce kurulması, sınamalar.
  1. Kuralların en az yarısı iki öncüllü olsun; bir bölümü yanlış olabilen sınıf kanıtını kullansın.
  2. Kaynak başına rapor sayısı, güvenilirlikten bağımsız olarak değişsin.
  3. Bir çelişkide suç, doğru raporlara da düşebilsin; kuralları açmak G'yi düşürebilsin. Şartname C2, C4 ve K'nin her biri için hedeflenen sistemin nasıl kalabileceğini göstersin.
  4. Bütün ispatlar (yapı bağımsızlığı, kural geçerliliği) korunsun.
  Taslak 1'in dünyası atılmaz: kapıda **olumlu denetim** olur (P1: sistem burada geçmek zorunda; kalırsa kod bozuktur).
- **(c)** Taslak 1'i ana dünya yapıp zor dünyayı hükümsüz ikinci dünya olarak eklemek.

## Üç satır (temel karar)

- **Varsayım:** ana iddianın değeri, sistemin kalabileceği bir dünyada sınanmasından gelir.
- **Yanlışsa ne çöker:** (b)'nin gerekçesi; o zaman sade dünya yeter ve v0.7 daha kısa sürer.
- **(b)'ye en güçlü itiraz:** daha karmaşık dünya elle denetlenemez ve "sistemimizin zorlandığı dünyayı aramak" da bir seçimdir. Karşılığı: ek koşullar hiçbir sonuç görülmeden, şimdi yazıldı; C2, C4 ve K'nin değeri hesaplanmadı.
