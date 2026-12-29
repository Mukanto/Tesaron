# Astra'nın taslak 3 okuması: bulguların karşılığı (2026-12-29)

İş: `isler/v09_taslak3` (tek çağrı, yüksek efor, TEMİZ). Son satırı: "Ready for coding after the named repairs". Düzeltilmiş metinler: `PREREG_v0.9_taslak4.md`, `TASARIM_v0.9.md` (taslak 4); önceki taslaklar duruyor. Kendi yanıtlarım yanıt açılmadan yazılmıştı.

| Bulgu | Önemi | Karşılık |
|---|---|---|
| R1 kapıda dört belirsizlik (N7'de sınır hangi sayıma, standart hatanın paydası, uygunsuz çiftte Δ, eşit ρ'ların ters çevrilmesi) | engelleyici | **Kabul.** Hepsi metne yazıldı. Sınırlar her istatistiğe ayrı uygulanır; eşit ρ'lar eşit kalır |
| R2 denetimlerin sırası yazmıyor; yuvarlama farkında G hangi derecelerle hesaplanır | engelleyici | **Kabul.** Sıra `v08/counting/checks.py`'deki gibi yazıldı (12 çiftte ters sıra en çok 1,1·10⁻¹⁶ değiştirdi). Karşılaştırmadan sonra G dahil her şey kayıtlı derecelerle. Bağımsız ajana v0.8 tanımları da verilir |
| R3 kapı, ağırlıkları yok sayan bir programı kaçırabilir | büyük | **Kabul, en değerli bulgu.** Örneği bağlayıcı koşul oldu. Var olan kodda denedim: iki yol da değerleri tam verdi; ağırlıkları yok sayan sürüm 0,739 yerine 0,783 veriyor (`v09_kod/denetim/r3_ornek.py`) |
| R4 "en az yarısı" ile sınanan "yarısını aşar" aynı değil; C4 cümlesi olumlu bir referans varsayıyor | büyük | **Kabul.** İddia ve hüküm cümleleri "yarısını aştığı" oldu. Cümleleri onun önerilerinden kısaltarak yazdım; iki ölçü tek cümleyle tanımlanıyor. **Yazarın onayına** |
| R5 S-16F − S-14RF yalnız uyuşmaların değil, ortak ifadelerdeki bütün denetimlerin payı; Δ_P'den fazla sonuç çıkarılmış | büyük | **Kabul.** İki fark da hükmün yanında basılacak; Δ_P cümlesi daraltıldı |
| R6 geliştirme öyküsü olduğundan temiz görünüyor | büyük | **Kabul.** §2'nin başında: üçüncü iyileştirme, 1.000 + 500 + 1.000 çift, kayıtlar birkaç kez okundu, sayısı tutulmadı |
| R7 benzetim sonucu "gerçek düzey" gibi yazılmış; %4,5 ayrıca denetlenmeli | büyük | **Kabul.** Sözler daraltıldı. %4,5'i denetledim: çarpıklık −1,41 ve −1,31; bilinen birinci dereceden formül %4,46 ve %4,42 veriyor. İkinci öngörü metinden çıktı |
| R8 başlangıç ölçümü ve h = 0 durumu tam tanımlı değil | küçük | **Kabul.** Yapılan ölçümdeki düzen yazıldı (dokuz parametrenin hepsi, çapa ve son yineleme; rastgelelerde dokuz bağımsız değer) |

## Soruların yanıtları
- **Tek iddia kalsın mı?** Astra: evet, eşik ve N ile birlikte. En güçlü itirazı benimkiyle aynı: başlık en az bilgi veren sonuç olabilir. Ben önceden, ana iddiadan sonra sınanan ikinci bir iddia (S-16F − S-14RF) eklemeyi yazmıştım. **Vazgeçtim:** yazar tek iddiaya karar verdi, Astra da eklemeyi önermiyor; iki farkın hükmün yanında basılması aynı bilgiyi verir.
- **Silinebilecekler:** ağırlığın türetilişi ve ikinci öngörü kısaldı. S-14, S-14R ve S-15C farkları kaldı ama yalnız tablolarda; yazara basılacakları söylenmişti.
- **Almadığım:** §1'in ilk cümlelerini teknikleştirmek ("raporlama hataları" eklendi, gerisi sade kaldı); "hüküm yok" cümlesinin yalnız biçimce değişen hâli.

## Kapsam
İddianın testi, eşik, düzey (0,04), kestirici, N ve hükmün koşulu değişmedi. Yazara sorulacak: hüküm cümleleri.
