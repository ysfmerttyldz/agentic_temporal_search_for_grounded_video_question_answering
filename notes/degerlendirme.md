# Değerlendirme: geçen yıldan dersler

Kaynak: aynı dersin geçen yılki proje notları. Konu farklıydı (XAI), bu yüzden bu yılki puanlama aynen böyle olmayabilir. Burada yalnızca genel dersler var, kişisel not bilgisi yok.

## Geçen yılki puan dağılımı

| Bölüm | Puan |
|---|---|
| Giriş | 5 |
| Temel yöntemin anlatımı | 10 |
| İki yöntemin anlatımı | 5 + 5 |
| Deney ayarları | 5 |
| Deney sonuçları (2 veri seti × 2 yöntem, her biri 10) | 40 |
| Karşılaştırmalar | 10 |
| Tartışma | 20 |
| **Toplam** | **100** |
| Sunum | ayrıca 100 üzerinden |

## Puan kırılan yerler ve bizim önlemimiz

| Hocanın eleştirisi | Önlemimiz | Durum |
|---|---|---|
| Tek veri seti kullanılmış | Ana deney NExT-GQA, ikinci deney EgoSchema | Kod hazır, koşu yapılmadı |
| Örnek sayısı çok az | Testte en az 300 soru, güven aralığıyla | Yapılacak |
| Temel yöntem anlatılmamış | Baseline'ı ajan kadar ayrıntılı anlatmak: prompt, kareler, çıktı biçimi | Raporda |
| Veri boyutları ve ayarlar yazılmamış | Ayar tablosu: soru ve video sayısı, model, kare sayısı, eşikler, donanım | Raporda |
| İki veri setinin sonuçları karşılaştırılamıyor | İkisinde de aynı yöntemler, aynı model, ortak ölçü olarak doğruluk | Tasarımda var |
| Görsel sonuç az | En az 2 başarılı ve 2 başarısız örnek, kareler ve zaman çizelgesiyle | Yapılacak |
| Tartışma sınırlı | Neden işe yarıyor, nerede bozuluyor, ablation'lar ne gösteriyor, sınırlar, maliyet | Raporda |
| Ayrı sunum yok | 2 dakikalık video. Slayt da gerekiyor mu, **hocaya sorulacak** | Açık |
