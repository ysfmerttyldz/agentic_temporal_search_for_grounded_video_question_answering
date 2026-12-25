# Şu ana kadarki bulgular

**Son güncelleme:** 26 Aralık 2026, 00.00. Bütün sayılar NExT-GQA `val` üzerinden, yani ara sonuç. Rapordaki ana sonuçlar `test` üzerinden olacak. Koşuların ayrıntısı: [deney-gunlugu.md](deney-gunlugu.md).

> **Özet:** Ajanın baseline'ı geçtiğini henüz gösteremedik. Kayıp, aramanın kendisinden çok küçük modelin karar verdiği adımlarda görünüyor: hangi aracı kullanacağı ve hangi kanıt aralığını seçeceği.

## Oldukça sağlam olanlar

**1. Genel ajan baseline'dan ayırt edilemiyor.** 100 soruda doğruluk 67'ye 66, Acc@GQA 25'e 24. Acc@GQA farkının %95 güven aralığı −9 ile +11. Ajan 3,4 kat yavaş.

**2. Model doğru cevabı sık sık yanlış kanıtla veriyor.** Baseline soruların %66'sını doğru biliyor, ama yalnızca %24'ünde hem cevap hem kanıt doğru.

**3. Bazı sorular videoya bakmadan biliniyor.** Videoyu görmeyen kontrol %42 doğru yapıyor, rastgele seçim %20 yapardı. Yalnızca doğruluğa bakmak bu yüzden yanıltıcı.

**4. Doğrulayıcı cevabı belirgin biçimde düzeltiyor.** Planlayıcının son cevabı ile ajanın son cevabı karşılaştırıldı:

| Koşu | Planlayıcı doğru | Yanlışken düzeltilen | Doğruyken bozulan |
|---|---|---|---|
| Genel ajan, 100 soru | 54 | 17 | 4 |
| Yeni ajan, 99 soru | 54 | 24 | 4 |

Beklenen bir sonuç: planlayıcı yalnızca notları okuyor, doğrulayıcı karelere bakıyor. Etkiyi doğrudan `no_verify` ablation'ı ölçecek.

**5. Olayı arayıp yanına bakma fikri tek başına işe yarıyor.** 443 önce/sonra sorusunda kanıtı tek tahminle yakalama oranı (IoP ≥ 0,5) rastgele anda %16, olay ve konum ipucuyla aramada %29.

## Umut veren ama kanıtlanmamış

**6. Zamansal sorularda ajan önde görünüyor.** 43 soruda Acc@GQA (IoU) 18,6'ya karşı 4,7. Soru az, ayrıca birden çok alt gruba baktığımız için şans payı var. Önce/sonra koşusu bunu sınıyor.

## Ajanın kaybettiği yerler

Yeni ajan, 100 önce/sonra sorusu:

**7. Yeni aracı az kullanıyor.** `follow` 100 sorunun yalnızca 44'ünde çalıştı. Planlayıcı ilk adımda 65 kez genel aramayı, 35 kez `follow`'u seçti.

**8. Olayı doğru karede bulma adımı fena değil.** `follow` kullanılan 44 soruda, olayın yanındaki 5 saniyenin kanıtla örtüşme oranı (IoU ≥ 0,3):

| Üç adaydan hangisi? | Oran |
|---|---|
| Rastgele biri | %33 |
| Modelin seçtiği | %43 |
| En iyisi (üst sınır) | %73 |

**9. Son aralık seçimi en zayıf halka.** Soruların %59'unda iyi bir aday vardı (IoU ≥ 0,3), ajan %25'inde onu seçti. En büyük iyileşme payı burada.

8 ve 9 farklı soru gruplarından geldiği için %43 ile %25 doğrudan karşılaştırılamaz.

## Yeni ajanın sayıları

| Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Kare | Çağrı | Süre/soru |
|---|---|---|---|---|---|---|---|
| 74,0 | 20,0 | 20,0 | 26,3 | 16,1 | 16,7 | 13,0 | 26,1 sn |

Aynı 100 önce/sonra sorusunda baseline ve diğer yöntemler henüz bitmedi, bu yüzden **iyi mi kötü mü olduğu belli değil**. Genel ajanın yukarıdaki 100 soruluk koşusu başka sorulardan oluşuyor, onunla kıyaslanmamalı.

## Denenecek düzeltmeler

Karşılaştırma bittikten sonra, yalnızca `val` üzerinde:

1. Önce/sonra sorularında `follow` aracını her zaman ilk adım yapmak. `no_planner` koşusu bu fikri büyük ölçüde sınıyor.
2. Son aralık seçiminde olayın yanındaki pencereye öncelik vermek veya adayları tek soruda karşılaştırmak.

## Raporda nasıl kullanırız?

Ajan sonunda baseline'ı geçmese de anlatılacak bir sonuç var: ajan nerede işe yarıyor, nerede ve neden kaybediyor? 2, 4, 7 ve 9 numaralı bulgular tartışma bölümünün temeli olabilir.
