# v0.9 keşif planı (koşudan önce yazıldı, 2026-12-29)

**Onay:** "v0.9'un kodunu ve temizse keşif koşusunu zincir olarak onaylıyorum" (2026-12-29).
**Tanımlar ve kurallar:** `SPEC_v0.9_estimators_taslak1.md` (§5 seçim kuralı), `WORLD_SUPPLEMENT_v0.9_taslak1_Astra.md`. Burada yalnız koşuya ait olanlar var.

1. **Çiftler:** 1.000 çift, tohum 0–999, ad alanı `diagnostic`, ön ek `v09-explore/`. Bir kez koşulur. Çift değiştirilmez, eklenmez.
2. **Kollar:** S-13, S-14, S-14R, S-15C, S-15, S-16, S-17 ve gerçek güvenilirlik. Her çiftte kopya açık ve kapalı.
3. **Seçim yalnız kopya açık çiftlerde yapılır.** Kopyasız eş ve kopya payına göre dökümler betimseldir, seçimi değiştirmez.
4. **"Temiz" ne demek:** iki kodlayıcının testleri geçti; iki üreteç bayt bayt aynı; kestiricilerin iki yolu uyuşuyor; benim bağımsız programım 0, 50, …, 950 numaralı 20 çiftte dereceleri (S-14 ailesinde 10⁻⁸ içinde), G ve Δ'yı aynı buluyor. Uyuşmazlık çıkarsa sonuç kullanılmaz, nedeni bulunur; kod değişirse bütün çiftler yeni kodla baştan koşulur ve bu yazılır.
5. **Sonuç ne olursa olsun yazılır,** aday seçimi §5'in dışına çıkmaz. Seçimden sonra tanımlar bu sonuçlara bakılarak değiştirilmez.
6. **Önceden bilinen:** oyuncak hesap, yalnız G'de (S-15 0,536; S-17 0,565; S-15C 0,528; S-14 0,483; S-14R 0,493). S-16 ve bütün Δ değerleri hiç görülmedi.
