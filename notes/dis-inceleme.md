# Dış inceleme: neyi aldık, neyi almadık

**Tarih:** 25 Aralık 2026. İnceleme `main` dalındaki 22 Kasım sürümüne bakıyordu. "Yok" dediği veri yükleyiciler, model, ajan döngüsü, ölçümler ve testler `project-pipeline` dalında zaten vardı.

## En önemli soru

> SigLIP ile ilgili kareleri bulup doğrudan modele verseydiniz benzer sonuç alamaz mıydınız? Ajanın katkısı ne?

Bu soruya cevabımız yoktu. Aşağıdaki karşılaştırmalar bunun için eklendi.

| Yöntem | Ne gösterir? |
|---|---|
| `siglip_16` | Ajan olmadan yalnızca arama ne kadar iyi? |
| `no_planner` | Kazanç ajanın kararlarından mı, sabit adımlardan mı geliyor? |
| `uniform_16` | Ajanın gerçekten baktığı kare sayısına yakın adil kıyas |
| `oracle_16` | Kanıt kusursuz bulunsa doğruluk en fazla ne olur? (üst sınır, rakip değil) |

**Neden 32 değil 16 kare?** Önce/sonra sorularının videolarının %43'ü 32 saniyeden kısa (300 soruluk val örneği, 237 video). Saniyede bir kareyle "en ilgili 32 kare" bu videolarda bütün videodur, yani hiçbir şey seçmez.

Sabit adımlı yöntem ajanı geçerse bunu raporda açıkça yazacağız.

## Eklenen diğer şeyler

- `no_notes` ablation'ı: doğrulayıcı önceki açıklamaları görmeden karar verir.
- Yeni ölçümler: tahmin edilen aralığın uzunluğu, cevap doğruyken ve yanlışken kanıt başarısı, modele tekrarlar dahil gönderilen kare sayısı.
- İndirme betiği arşivde bulunamayan videoda artık hata veriyor.

## Zaten vardı

Yakın kareleri eleme, doğrulama adımı ve ablation'ı, yeni kanıt olmadan cevap vermeme, bozuk JSON'a dayanıklılık, resmî NExT-GQA koduyla ölçüm karşılaştırması, doğru/yanlış cevap ve kanıt tablosu.

## Yapmadıklarımız

| Öneri | Neden? |
|---|---|
| Streamlit arayüzü | 2 dakikalık video için notebook'taki iz ve zaman çizelgesi yeterli |
| Klasörleri bölmek, Pydantic | Sonuca katkısı yok, kod şu an küçük ve testli |
| Ayrıntılı kanıt hafızası (JSON) | Küçük modelin bunu güvenilir üretmesi şüpheli, denemedik |
| AWQ model | Kullandığımız 4-bit model zaten 12 GB'a sığıyor |
| Rastgele 32 kare | Kısa videolarda eşit aralıklı kareden farkı az |
