# Şu ana kadarki bulgular

**Son güncelleme:** 26 Aralık 2026, 01.10. Bütün sayılar NExT-GQA `val` üzerinden, yani ara sonuç. Rapordaki ana sonuçlar `test` üzerinden olacak. Koşuların ayrıntısı: [deney-gunlugu.md](deney-gunlugu.md).

> **Özet:** Önce/sonra sorularında, hep aynı adımları izleyen basit yöntem kanıtı ajandan belirgin biçimde daha iyi buluyor. Ajanın baseline'ı geçtiğini henüz gösteremedik. Baseline'ın bu sorulardaki koşusu sürüyor: ilk 67 soruda ana ölçüde (Acc@GQA) sabit yöntemden geri değil, kanıtın tamamını kapsamada (IoU) ise belirgin geride. Kayıp, aramanın kendisinden çok küçük modelin karar verdiği adımlarda görünüyor: hangi aracı kullanacağı ve hangi kanıt aralığını seçeceği.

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

**6. Sabit adımlı arama kanıtı ajandan daha iyi buluyor.** Aynı 100 önce/sonra sorusu. Sabit yöntem (`no_planner`) planlayıcıya sormadan olayı bulur, yanına bakar ve doğrular.

| Ölçü | Ajan | Sabit adımlı | Ajanın farkı | %95 güven aralığı |
|---|---|---|---|---|
| Acc | 74,0 | 75,0 | −1,0 | −9,0 ile +7,0 |
| **Acc@GQA** | 20,0 | **32,0** | **−12,0** | −22,0 ile −2,0 |
| Acc@GQA (IoU) | 20,0 | **31,0** | −11,0 | −21,0 ile −1,0 |
| mIoP | 26,3 | **35,3** | −9,0 | −17,0 ile −1,2 |
| mIoU | 16,1 | **25,1** | −9,0 | −15,1 ile −3,1 |
| Süre/soru | 26,1 sn | 21,3 sn | | |

Doğruluk aynı, fark kanıtın yerinde. Kanıt ölçülerinin güven aralıkları sıfırı içermiyor ama geniş, `test` üzerinde doğrulanmalı.

Fark nereden geliyor? Acc@GQA:

| Ajan `follow` aracını | Soru | Ajan | Sabit adımlı |
|---|---|---|---|
| kullandı | 44 | 22,7 | 31,8 |
| kullanmadı | 56 | 17,9 | 32,1 |

En büyük fark aracın kullanılmadığı sorularda. Kullanıldığı sorularda da sabit yöntem önde görünüyor, yani tek neden aracın atlanması olmayabilir. Gruplar küçük, bu ayrım yalnızca bir ipucu.

**7. `follow` aracını ajana seçenek olarak vermek ölçülebilir bir fark yaratmadı.** Aynı 100 soruda aracı olmayan genel ajanla karşılaştırma:

| Yöntem | Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU |
|---|---|---|---|---|---|
| Genel ajan (araç yok) | 72,0 | 20,0 | 16,0 | 26,3 | 15,3 |
| Yeni ajan (aracı kendisi seçiyor) | 74,0 | 20,0 | 20,0 | 26,3 | 16,1 |
| Sabit adımlı (araç her zaman) | 75,0 | **32,0** | **31,0** | **35,3** | **25,1** |

Acc@GQA farkları: yeni ajan − genel ajan 0,0 (−8,0 ile +8,0), sabit adımlı − genel ajan +12,0 (+2,0 ile +22,0). Sabit yöntemde planlayıcı da olmadığı için farkın ne kadarının araçtan, ne kadarının planlayıcının yokluğundan geldiği ayrılamıyor.

## Umut veren ama kanıtlanmamış

**Baseline karşılaştırması (kısmi, 100 sorunun ilk 67'si).** Son sayılar değişebilir.

| Yöntem | Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Aralık uzunluğu (ortanca) |
|---|---|---|---|---|---|---|
| Baseline (32 kare) | 71,6 | **29,9** | 7,5 | **34,1** | 10,7 | 1,2 sn |
| Sabit adımlı | 73,1 | 25,4 | **22,4** | 31,1 | **21,5** | 4,2 sn |
| Yeni ajan | **74,6** | 14,9 | 14,9 | 23,3 | 13,9 | 4,5 sn |

Gerçek kanıtın ortanca uzunluğu 3,9 saniye. Baseline aralıklarının %80'i 2 saniye veya daha kısa. IoP yalnızca "tahminin ne kadarı kanıtın içinde" diye sorduğu için kısa aralıkları kayırıyor: baseline'ın IoP'den geçen 25 aralığının yalnızca 5'i IoU ≥ 0,3'ü de geçiyor, sabit yöntemde 24'ün 22'si. **İki ölçü birlikte raporlanmalı**, yalnızca bizim lehimize olanı seçmek yanlış olur.


**8. Zamansal sorularda ajan önde görünüyor.** 43 soruda Acc@GQA (IoU) 18,6'ya karşı 4,7. Soru az, ayrıca birden çok alt gruba baktığımız için şans payı var. Önce/sonra koşusu bunu sınıyor.

## Ajanın kaybettiği yerler

Yeni ajan, 100 önce/sonra sorusu:

**9. Yeni aracı az kullanıyor.** `follow` 100 sorunun yalnızca 44'ünde çalıştı. Planlayıcı ilk adımda 65 kez genel aramayı, 35 kez `follow`'u seçti.

**10. Olayı doğru karede bulma adımı fena değil.** `follow` kullanılan 44 soruda, olayın yanındaki 5 saniyenin kanıtla örtüşme oranı (IoU ≥ 0,3):

| Üç adaydan hangisi? | Oran |
|---|---|
| Rastgele biri | %33 |
| Modelin seçtiği | %43 |
| En iyisi (üst sınır) | %73 |

**11. Son aralık seçimi en zayıf halka.** Soruların %59'unda iyi bir aday vardı (IoU ≥ 0,3), ajan %25'inde onu seçti. En büyük iyileşme payı burada.

10 ve 11 farklı soru gruplarından geldiği için %43 ile %25 doğrudan karşılaştırılamaz.

## Yeni ajanın sayıları

| Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Kare | Çağrı | Süre/soru |
|---|---|---|---|---|---|---|---|
| 74,0 | 20,0 | 20,0 | 26,3 | 16,1 | 16,7 | 13,0 | 26,1 sn |

Aynı sorularda baseline ve diğer yöntemler henüz bitmedi, bu yüzden **baseline'dan iyi olup olmadığı belli değil**. Genel ajanın yukarıdaki 100 soruluk koşusu başka sorulardan oluşuyor, onunla kıyaslanmamalı.

## Denenecek düzeltmeler

Karşılaştırma bittikten sonra, yalnızca `val` üzerinde:

1. **İkisini birleştirmek (öncelikli).** Önce her zaman olayı bul ve yanına bak. Doğrulayıcı emin değilse ajan devreye girsin: başka bir ana baksın, arasın veya yakınlaşsın. Emin olunca dursun. Sabit yöntem tek başına dersin istediği "gördüğüne göre sonraki adımı seçen ajan" şartını karşılamıyor, bu tasarım karşılıyor. Daha iyi olacağını henüz bilmiyoruz.
2. Son aralık seçiminde olayın yanındaki pencereye öncelik vermek veya adayları tek soruda karşılaştırmak.

## Raporda nasıl kullanırız?

Ajan sonunda baseline'ı geçmese de anlatılacak bir sonuç var: ajan nerede işe yarıyor, nerede ve neden kaybediyor? 2, 4, 6, 7, 9 ve 11 numaralı bulgular tartışma bölümünün temeli olabilir.
