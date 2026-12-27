# v0.7 üretecinin kodu: denetim (ana oturum, 2026-12-25)

**Sonuç:** kod şartnameye uyuyor; engelleyici ya da düzeltilecek kusur bulmadım. G, AUC, K ve derece-güvenilirlik ilişkisi hiçbir dünyada hesaplanmadı (kodda da yok).

| Denetim | Sonuç |
|---|---|
| `worldgen` paketinin tamamı okundu (1.650 satır), şartnameyle satır satır karşılaştırıldı | uyuyor |
| Şartnameden bağımsız ikinci uygulama (`v07_plan/denetim_betikleri/bagimsiz_uretec.py`): 9 ayar, normal, N1, N5'in iki kolu, B1 ve P1 | 4.064 tablonun hepsi bayt bayt aynı |
| Aynı karşılaştırma ve 33 test Linux'ta (WSL, Python 3.14.2) | aynı baytlar, testler geçti |
| Normal test takımı | 133 test, 124 geçti, 9 büyük test atlandı |
| Büyük testler, son dosyalarla (133 testin hepsi, üç parça) | hepsi geçti |
| Bilerek bozulmuş 14 üreteç | hepsi adı yazılı testle yakalanıyor; test yamasız geçiyor |
| Yeni üreteç eskisinden kopyalanmamış | eskisinden yalnız iki veri türü (`FeatureRow`, `ReportRow`) alınıyor |
| Dondurulmuş depo | değişmedi |

## Kodlayıcının soruları (teknik; ana oturum karar verdi)
1. **Ayar seçiminde ölçüler hızlı yerel hesapla bulunur.** Eşitliği şartname §4.4'te gösteriliyor, 18 dünyada rapor rapor sınandı. Ayrıca ızgaranın her noktasında iki dünya genel kestiriciyle de hesaplanır; tek fark bile koşuyu durdurur.
2. **§5.5'in eşitlik bozucuları hiç devreye girmiyor**, çünkü dokuz adayın rapor toplamı hep farklı. Kural fiilen "hedeflere uyan en küçük dünya". Zararsız; metin değişmedi, ön kayıtta böyle anlatılacak.
3. **Yardımcı tabloların sütunları ve kip adları kabul.** Dünyanın içeriğini etkilemiyorlar.

## Sonraki parçalara kalanlar
- §8'in sıralama, AUC ve dağıtım örnekleri: ölçüt kodunun testleri.
- §9.4'ün mantık örnekleri (alternatif ispat, döngü, iki çelişki): kestirici ve puanlayıcının testleri.
- Kabul denetimi rapor içeriğini yeniden üretmiyor, yalnız yapıyı ve güvenilirlikleri. Bağımsız uygulama bunu da yapabiliyor; asıl koşuda ikinci denetim olarak kullanılması öneriliyor.
