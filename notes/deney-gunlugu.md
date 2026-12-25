# Deney günlüğü

Bütün sayılar NExT-GQA `val` üzerinden ve yüzde olarak. Model: Qwen2.5-VL-7B (4-bit), RTX 3060 12 GB.

- **Kontrol:** model videoyu görmez, yalnızca soruyu ve seçenekleri okur.
- **Baseline:** 32 kare, tek çağrı.
- **Acc@GQA:** cevap doğru **ve** kanıt aralığının en az yarısı gerçek kanıtın içinde (IoP ≥ 0,5).
- **Acc@GQA (IoU):** aynı ölçü, IoU ≥ 0,3 ile. IoP çok kısa aralıkları ödüllendirdiği için buna da bakıyoruz.

## 1. Pilot: 10 soru, bütün soru türleri

| Yöntem | Acc | Acc@GQA | mIoP | mIoU | Kare | Süre/soru |
|---|---|---|---|---|---|---|
| Kontrol | 50,0 | 0,0 | 10,0 | 1,1 | 0 | 0,2 sn |
| Baseline | 80,0 | 10,0 | 12,2 | 3,2 | 32 | 7,9 sn |
| Ajan (ilk hali) | 80,0 | 20,0 | 15,6 | 13,9 | 8 | 11,7 sn |

**Bu ajanın sayıları kullanılamaz:** 10 sorunun hiçbirinde arama veya yakınlaştırma yapmadı.

## 2. Düzeltilmiş ajan: 30 soru, bütün soru türleri

| Yöntem | Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Kare | Süre/soru |
|---|---|---|---|---|---|---|---|
| Kontrol | 50,0 | 3,3 | 0,0 | 22,3 | 2,2 | 0 | 0,2 sn |
| Baseline | 73,3 | 20,0 | 10,0 | 26,3 | 11,9 | 32 | 7,6 sn |
| Ajan | 70,0 | 26,7 | 16,7 | 32,2 | 18,3 | 12,3 | 19,2 sn |

- Acc@GQA farkı yalnızca 2 soru, yani kesin bir sonuç değil.
- Ajan doğrulukta öne geçmiyor. Beklentimiz de bu yönde: kazanç cevapta değil, kanıtın yerini bulmakta.
- Ajan daha az kareye bakıyor ama soru başına yaklaşık 10 çağrı yapıyor: 2,5 kat yavaş, %43 daha fazla girdi token'ı.
- Kontrolün %50 doğruluğu, soruların bir bölümünün videoya bakmadan bilinebildiğini gösteriyor.
- **En zayıf halka aralık seçimi:** aralık puanlanan 26 sorunun 19'unda doğru aralık adaylar arasındaydı, ajan 9'unu seçti.

## 3. Olayı bulma ölçümü: 443 önce/sonra sorusu, 190 video

VLM kullanmadan, yalnızca SigLIP2 ile: olay aranıyor, bulunan anın yanındaki 6 saniye kanıt sayılıyor. Tablo IoP ≥ 0,5 olan soruların oranı.

| Anı seçme yolu | Tek tahmin | Üç adaydan en iyisi |
|---|---|---|
| Rastgele | 16 | 33 |
| Olay metniyle arama | 23 | 43 |
| Olay + konum ipucu ("başta", "sonda") | **29** | **49** |

- Konum ipucu belirgin yardım ediyor.
- "Üç adaydan en iyisi" bir üst sınır. Ona ancak doğru aday her seferinde seçilirse ulaşılır.
- Üç adaydan en iyisinde pencere 3 saniyeden 10 saniyeye uzadıkça IoP ≥ 0,5 oranı %58'den %37'ye düşüyor, IoU ≥ 0,3 oranı ise %48'den yaklaşık %55'e çıkıyor. 5 saniyeyi ara değer olarak seçtik, 5 saniyenin kendisini ayrıca ölçmedik.

## 4. Genel ajan: 100 soru, bütün soru türleri

Önce/sonra aracı olmayan ajan.

| Yöntem | Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Kare | Süre/soru |
|---|---|---|---|---|---|---|---|
| Kontrol | 42,0 | 10,0 | 1,0 | 31,6 | 4,7 | 0 | 0,1 sn |
| Baseline | 66,0 | 24,0 | 15,0 | 34,9 | 17,6 | 32 | 7,8 sn |
| Genel ajan | 67,0 | 25,0 | 21,0 | 35,9 | 20,2 | 13,3 | 26,5 sn |

Ajan eksi baseline, %95 güven aralığı:

| Ölçü | Fark | Aralık |
|---|---|---|
| Acc | +1,0 | −7 ile +9 |
| Acc@GQA | +1,0 | −9 ile +11 |
| Acc@GQA (IoU) | +6,0 | −4 ile +16 |

- **Genel ajanın baseline'dan iyi olduğunu gösteremiyoruz.** 30 sorudaki 6,7 puanlık Acc@GQA farkı 100 soruda 1 puana indi. Az soruyla sonuç çıkarmamak gerektiğinin iyi bir örneği.
- Zamansal sorularda (43 soru) ajan önde görünüyor: Acc@GQA (IoU) 18,6'ya karşı 4,7. Soru az, ayrıca doğrulanmalı.
- Ajan 3,4 kat yavaş.
- **Aralık seçimi hâlâ en zayıf halka:** aralık puanlanan 82 sorunun 56'sında doğru aralık adaylar arasındaydı, 29'unda seçildi.
- Kontrolün Acc@GQA'sının 10,0 olması, videonun ortasını göstermenin bile bazen tuttuğunu gösteriyor. IoU ölçüsünde bu etki neredeyse yok (1,0), bu yüzden iki ölçüyü birlikte veriyoruz.

## 5. Önce/sonra karşılaştırması: 100 soru

Ajan, sabit adımlı arama, genel ajan, baseline, SigLIP ile 16 kare, eşit aralıklı 16 kare, doğru kanıt (üst sınır) ve kontrol, hepsi aynı sorularda. **Tamamlandı** (26 Aralık, 01.37). İlk deneme bellek hatasıyla durdu, aşağıya bakın.

| Yöntem | Durum | Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Farklı kare | Gönderilen görüntü | Çağrı | Süre/soru |
|---|---|---|---|---|---|---|---|---|---|---|
| Yeni ajan | bitti | 74,0 | 20,0 | 20,0 | 26,3 | 16,1 | 16,7 | 43,4 | 13,0 | 26,1 sn |
| Sabit adımlı (`no_planner`) | bitti | 75,0 | 32,0 | 31,0 | 35,3 | 25,1 | 16,9 | 51,7 | 9,9 | 21,3 sn |
| Genel ajan (`no_follow`) | bitti | 72,0 | 20,0 | 16,0 | 26,3 | 15,3 | 13,9 | 35,0 | 10,4 | 23,0 sn |
| Baseline | bitti | 71,0 | 28,0 | 8,0 | 33,6 | 11,2 | 32,0 | 32,0 | 1,0 | yaklaşık 8 sn |
| SigLIP ile 16 kare (`siglip_16`) | bitti | 74,0 | 25,0 | 10,0 | 30,4 | 12,2 | 15,8 | 15,8 | 1,0 | 4,4 sn |
| Eşit aralıklı 16 kare (`uniform_16`) | bitti | 72,0 | 24,0 | 13,0 | 30,5 | 12,9 | 16,0 | 16,0 | 1,0 | 4,5 sn |
| Doğru kanıt verilmiş 16 kare (`oracle_16`, üst sınır) | bitti | 80,0 | – | – | – | – | 16,0 | 16,0 | 1,0 | 4,5 sn |
| Videoyu görmeden (`blind`) | bitti | 50,0 | 4,0 | 0,0 | 10,7 | 1,8 | 0 | 0 | 1,0 | 0,1 sn |

**Aralıklar 5 saniyeye eşitlenince** (merkez korunur, güven aralıkları video bazında):

| Yöntem | Acc@GQA | Acc@GQA (IoU) | mIoU | Sabit adımlının farkı, Acc@GQA | Sabit adımlının farkı, IoU'lu |
|---|---|---|---|---|---|
| **Sabit adımlı** | 30,0 | 32,0 | 26,3 | | |
| Baseline | 26,0 | 30,0 | 26,8 | +4,0 (−4,0 ile +12,4) | +2,0 (−7,1 ile +11,3) |
| SigLIP ile 16 kare | 22,0 | 25,0 | 22,8 | +8,0 (−1,0 ile +17,8) | +7,0 (−3,1 ile +17,8) |
| Eşit aralıklı 16 kare | 21,0 | 24,0 | 21,1 | +9,0 (−0,9 ile +19,4) | +8,0 (−1,0 ile +18,2) |
| Yeni ajan | 19,0 | 24,0 | 19,4 | +11,0 (+1,0 ile +21,0) | +8,0 (−2,0 ile +18,8) |
| Genel ajan | 22,0 | 25,0 | 19,7 | | |
| Videoyu görmeden (hep orta) | 4,0 | 5,0 | 7,3 | | |

`oracle_16`'da kanıt verildiği için kanıt ölçüleri anlamsız, yalnızca doğruluğu üst sınır olarak kullanılır.

**Örnekler** (5 saniyeye eşitlenmiş; sabit yöntemin kazandığı 12, baseline'ın kazandığı 10 soru var):

| Soru | Doğru kanıt | Sabit adımlı | Baseline |
|---|---|---|---|
| İnsan kediyi yukarı taşıdıktan sonra ne yapıyor? (`5801184682_0`) | 19,8–25,2 sn | doğru, 22,4–26,6 | doğru cevap, yanlış yer: 66,3–67,3 |
| Kısa kadın uzun kadınla konuştuktan sonra ne yapıyor? (`2920952624_9`) | 27,5–34 sn | doğru, 26,4–30,6 | yanlış cevap |
| Bebek emziği tükürdükten sonra yaşlı kadın onu nereye koymaya çalışıyor? (`3164519967_7`) | 17,8–24,1 sn | doğru cevap, yanlış yer: 31,4–35,6 | doğru, 21,0–22,2 |
| Kırmızılı çocuk telefonuyla oynadıktan sonra ne yapıyor? (`3218498932_6`) | 12,2–14,1 sn | doğru cevap, yanlış yer: 18,4–22,6 | doğru, 13,5–14,5 |

Yorum: [bulgular.md](bulgular.md). Süreler ara ölçüm: GPU belleği dolduğu için bir kısmı şişmiş olabilir, rapordaki süreler final koşularından alınacak.

## Bulunan hatalar ve düzeltmeler

| Sorun | Etkisi | Düzeltme |
|---|---|---|
| transformers 5, sıkıştırılmamış görüntü kodlayıcısını 4-bit sandı | Model ilk karede çöküyordu | Atlanacak modül adı düzeltildi, yüklemeye kontrol eklendi |
| Windows'taki PyTorch'ta flash attention yok | 32 kare: 49 sn ve 13,0 GB | Bellek dostu yola geçildi: 5 sn ve 7,5 GB |
| Ajan araç kullanmadan cevaplıyordu | Arama yapmayan bir ajan | Yeni kanıt toplamadan cevap verilemiyor |
| Gözlemci, gösterilmeyen zamanlar için not uyduruyordu | Yanlış notlar | Uydurma zamanlı satırlar atılıyor |
| "28.6s" biçimindeki süreler okunamıyordu | 24 yakınlaştırmanın 20'si reddedildi | Birimli süreler de okunuyor |
| Model yüklenirken sanal bellek bitiyordu (C: diski dolu olduğu için Windows disk belleğini büyütemedi) | Python hata vermeden çöktü, bir gece koşusu başlamadan durdu | Ağırlıklar dosya belleğe eşlenmeden okunuyor, koşu çökerse kaldığı yerden devam ediyor |
| Uzun süren süreçte GPU belleği doldu (önceki yöntemlerden kalan önbellek) | İlk 20 baseline sorusunun 5'i 8 yerine 31 sn sürdü, cevaplar etkilenmedi | Süreç yeniden başlatıldı. Yeni kod her sorudan önce önbelleği boşaltıyor |
| Tekrarlanan arama yeni kare getirmiyordu | Boşa giden adımlar | Daha önce görülen anlar atlanıyor |

Zaman uydurma, araçsız cevap ve reddedilen yakınlaştırmalar raporun tartışma bölümünde kullanılabilir: küçük bir modelle ajan kurarken karşılaşılan gerçek sorunlar bunlar.
