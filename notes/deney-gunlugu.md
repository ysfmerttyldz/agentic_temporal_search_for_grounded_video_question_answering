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

## 4. Önce/sonra karşılaştırması: 100 soru

Yeni ajan, araçsız ajan, baseline ve kontrol aynı sorularda. **25 Aralık akşamı sırada, sonuç henüz yok.**

## Bulunan hatalar ve düzeltmeler

| Sorun | Etkisi | Düzeltme |
|---|---|---|
| transformers 5, sıkıştırılmamış görüntü kodlayıcısını 4-bit sandı | Model ilk karede çöküyordu | Atlanacak modül adı düzeltildi, yüklemeye kontrol eklendi |
| Windows'taki PyTorch'ta flash attention yok | 32 kare: 49 sn ve 13,0 GB | Bellek dostu yola geçildi: 5 sn ve 7,5 GB |
| Ajan araç kullanmadan cevaplıyordu | Arama yapmayan bir ajan | Yeni kanıt toplamadan cevap verilemiyor |
| Gözlemci, gösterilmeyen zamanlar için not uyduruyordu | Yanlış notlar | Uydurma zamanlı satırlar atılıyor |
| "28.6s" biçimindeki süreler okunamıyordu | 24 yakınlaştırmanın 20'si reddedildi | Birimli süreler de okunuyor |
| Tekrarlanan arama yeni kare getirmiyordu | Boşa giden adımlar | Daha önce görülen anlar atlanıyor |

Zaman uydurma, araçsız cevap ve reddedilen yakınlaştırmalar raporun tartışma bölümünde kullanılabilir: küçük bir modelle ajan kurarken karşılaşılan gerçek sorunlar bunlar.
