# Şu ana kadarki bulgular

**Son güncelleme:** 26 Aralık 2026, 15.40. Bütün sayılar NExT-GQA `val` üzerinden, yani ara sonuç. Rapordaki ana sonuçlar `test` üzerinden olacak. Koşuların ayrıntısı: [deney-gunlugu.md](deney-gunlugu.md).

> **Düzeltme (26 Aralık, 02.20).** Model aralığı bazen `[1.4 - 4.2]` diye yazıyor. Kod bunu okuyamıyor, doğru cevabı bile yanlış sayıyordu. Bu, yalnızca JSON yazan yöntemleri, yani **baseline'ları** etkiliyordu. Kayıtlı cevaplar yeniden puanlandı:
>
> | Yöntem | Doğruluk | Acc@GQA | Acc@GQA (IoU) |
> |---|---|---|---|
> | Baseline (32 kare) | 71 → **74** | 28 → **29** | 8 → **9** |
> | Eşit aralıklı 16 kare | 72 → **74** | 24 | 13 |
> | SigLIP ile 16 kare | 74 | 25 | 10 |
>
> Sabit adımlının baseline'a farkı artık: doğruluk +1 (−7 ile +9), Acc@GQA +3 (−5 ile +12). 5 saniyeye eşitken Acc@GQA (IoU) farkı +1 (−8 ile +10). 60 saniyeden uzun videolarda Acc@GQA 37'ye 13, fark +23 (+10 ile +39), yani 17. bulgu duruyor. **Aşağıdaki tablolar düzeltmeden önceki sayılarla yazıldı.**


## Gece koşularının özeti (25-26 Aralık)

**Tarama ajanı, hiç görmediği 200 soruda cevabın kanıtını baseline'dan daha iyi buldu. Cevap doğruluğu artmadı.** Aşağıda skor, aksi yazmıyorsa Acc@GQA; bütün aralıklar 5 saniye.

| Ne denedik? | Ne bulduk? | Sorular | Bulgu |
|---|---|---|---|
| Kliplere nasıl soralım? | "Bu cevabı destekliyor mu?" 35, "şunu gösteriyor mu?" 33. Fark kanıtlı değil | 100 ayar | 20 |
| **Tarama ajanı, baseline'a karşı** | **32,5'e 22,0: +10,5 (+2,6 ile +18,6).** 60 sn'den uzun videolarda 38'e 12 | 200 yeni | 23 |
| Videonun tamamını göstermek | 26,5. Tarama önde, farkı kanıtlı değil: +6,0 (−1,9 ile +13,7) | 200 yeni | 24 |
| Sabit adımlı arama | Tutmadı: 20,5. Doğruluğu baseline'dan 7,5 puan düşük | 200 yeni | 25 |
| Taramadan sonraki döngü | Yardım etmedi: 1 cevabı düzeltti, 6 cevabı bozdu | 200 yeni | 23 |
| Bulunan 5 saniye yeterli mi? | Evet: yalnızca o anla doğruluk 79, videonun tamamıyla 77 | 100 yeni | 26 |
| O an silinirse? | Model çoğunu yine biliyor: doğruluk 76 | 100 yeni | 26 |
| Planlama | Sabit adımlara bir şey katmadı, tek başına da baseline'ı geçmedi | 100 ayar | 27, 28 |

**Öğrendiklerimiz**

1. Ana yöntem tarama ajanı. Sabit adımlı arama yeni sorularda elendi.
2. Yeni sorularla sınamak şarttı: ayar sorularındaki bazı iyi sonuçlar tekrarlanmadı.
3. En güçlü rakip videonun tamamı: yaklaşık 3 kat hızlı ve sonucu taramaya yakın.
4. Doğruluğun artmamasının muhtemel sebebi, modelin bu soruların çoğunu kanıtı görmeden de bilmesi.

**Açık sorular:** Yeni döngü testte katkı verir mi (300 val sorusunda +1,0, kanıtlı değil)? Tarama, videonun tamamını gerçekten geçiyor mu (1.449 soruluk final test)?

> Aşağıdaki bulgular zaman sırasıyla. 1-19 arası yalnızca ayar sorularından geliyor. Sabit adımlı aramayı öne çıkaranlar 25. bulguyla geçerliliğini yitirdi.

## Oldukça sağlam olanlar (ilk koşular, ayar soruları)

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

**8. Sabit yöntemin baseline'a karşı IoU üstünlüğü büyük ölçüde aralık uzunluğundan geliyor.** Aynı 100 soru:

| Yöntem | Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Aralık (ortalama) |
|---|---|---|---|---|---|---|
| Baseline (32 kare) | 71,0 | 28,0 | 8,0 | 33,6 | 11,2 | 2,5 sn |
| Sabit adımlı | 75,0 | 32,0 | 31,0 | 35,3 | 25,1 | 4,2 sn |
| Yeni ajan | 74,0 | 20,0 | 20,0 | 26,3 | 16,1 | 5,5 sn |

İlk bakışta sabit yöntem kanıtı çok daha iyi kapsıyor (Acc@GQA (IoU) farkı +23,0, güven aralığı +13,6 ile +32,7). Bunu sınamak için her tahminin merkezini koruyup uzunluğunu bütün yöntemlerde eşitledik (fikir dış incelemeden):

| Uzunluk | Acc@GQA: baseline / sabit / ajan | Acc@GQA (IoU): baseline / sabit / ajan | Sabit − baseline, IoU'lu |
|---|---|---|---|
| kendi uzunluğu | 28 / 32 / 20 | 8 / 31 / 20 | +23,0 (+13,6 ile +32,7) |
| 1 sn | 29 / 34 / 21 | 5 / 8 / 4 | +3,0 (−3,0 ile +9,0) |
| 3 sn | 28 / 33 / 21 | 23 / 27 / 20 | +4,0 (−4,1 ile +12,2) |
| 5 sn | 26 / 30 / 19 | 30 / 32 / 24 | +2,0 (−7,1 ile +11,3) |
| 10 sn | 13 / 14 / 5 | 30 / 34 / 26 | +4,0 (−4,9 ile +13,1) |

- **Baseline kanıtın yerini neredeyse sabit yöntem kadar iyi buluyor**, yalnızca çok kısa bir aralık söylüyor. Aralığını 5 saniyeye genişletmek tek başına Acc@GQA (IoU) değerini 8'den 30'a çıkarıyor.
- Sabit yöntem her uzunlukta 1–5 puan önde, ama hiçbir güven aralığı sıfırı dışlamıyor. 100 soru küçük bir farkı göstermeye yetmez.
- **Sabit yöntemin ajana üstünlüğü ise kalıcı:** Acc@GQA farkı her uzunlukta +9 ile +13 arasında ve güven aralıkları sıfırı içermiyor.
- Karşılaştırma için: her zaman videonun ortasını söylemek 5 saniyede 9 / 9 alıyor. Yani üç yöntem de bundan iyi.

Sonuç: ana karşılaştırmaya **"baseline + 5 saniyelik aralık"** da eklenmeli, yoksa kazancımızı olduğundan büyük gösteririz. Bu bölümdeki güven aralıkları video bazında hesaplandı.

**9. Önce/sonra sorularında doğruluk bizi ayırt edemez, kanıt ayırt edebilir.** Videoyu hiç görmeden %50 doğru yapılıyor. Doğru kanıt eline verildiğinde bile model %80'de kalıyor. Baseline 71, sabit yöntem 75: ikisi arasında oynanacak alan en çok 9 puan. Kanıtta ise en iyi yöntem 32'de, tavan 80. **İyileştirme çabası kanıta harcanmalı.**

**10. Yalnızca SigLIP ile kare seçmek öne geçirmiyor.** Aynı 16 karede doğruluk 74'e 72, Acc@GQA 25'e 24, yani eşit aralıklı kareden ayırt edilemiyor. Sabit adımlı arama ondan 7–8 puan önde görünüyor (uzunluklar eşitken), ama güven aralığı sıfırı hâlâ içeriyor.

**11. 16 kare 32 kare kadar iyi görünüyor.** Doğruluk 72'ye 71, süre 4,5 saniyeye yaklaşık 8 saniye. Acc@GQA 24'e 28.

## Umut veren ama kanıtlanmamış

**12. Zamansal sorularda ajan önde görünüyor.** 43 soruda Acc@GQA (IoU) 18,6'ya karşı 4,7. Soru az, ayrıca birden çok alt gruba baktığımız için şans payı var. Önce/sonra koşusu bunu sınıyor.

**17. Arama uzun videolarda ve kanıt kısayken işe yarıyor gibi.** Aynı 100 soru, aralıklar 5 saniyeye eşit, Acc@GQA:

| Grup | Soru | Baseline | Sabit adımlı | Fark, %95 güven aralığı |
|---|---|---|---|---|
| **Video 60 saniyeden uzun** | 30 | 10 | **37** | **+27 (+12 ile +43)** |
| Video 60 saniye veya kısa | 70 | 33 | 27 | −6 (−14 ile +3) |
| **Kanıt videonun %10'undan az** | 45 | 7 | **22** | **+16 (+4 ile +28)** |
| Kanıt videonun %10'u veya fazlası | 55 | 42 | 36 | −5 (−16 ile +5) |

İki grup arasındaki fark da sıfırdan ayrılıyor: video uzunluğu için +32 (+15 ile +51), kanıt oranı için +21 (+5 ile +38). Bu, 6. bulguda gördüğümüz +4'lük ortalamanın iki zıt etkinin karışımı olabileceğini söylüyor.

**Dikkat:** Birden çok gruba baktıktan sonra bulundu ve gruplar küçük. Bu yüzden aşağıdaki hipotez, yeni 200 sorunun sonuçları gelmeden (26 Aralık, 02.05) yazıldı:

> **H1:** 60 saniyeden uzun videolarda sabit adımlı arama, 5 saniyeye eşitlenmiş aralıklarla Acc@GQA'da baseline'ı geçer. Tarama ajanı için de aynısını bekliyoruz.
> **H2:** Bu üstünlük kısa videolardakinden büyüktür.
> **Rakip açıklama:** Baseline uzun videolarda yalnızca seyrek kare gördüğü için kaybediyor olabilir. `dense_1fps` aynı videolarda farkı kapatırsa kazanç aramadan değil, kare sıklığından gelir.

**18. En sık hata: doğru cevap, yanlış yer.** 5 saniyeye eşitlenmiş aralıklar, IoP ≥ 0,5:

| Yöntem | Cevap ve kanıt doğru | Cevap doğru, kanıt yanlış | Cevap yanlış, kanıt doğru | İkisi de yanlış |
|---|---|---|---|---|
| Baseline | 26 | **45** | 8 | 21 |
| Sabit adımlı | 30 | **45** | 8 | 17 |
| Yeni ajan | 19 | **55** | 6 | 20 |

## Ajanın kaybettiği yerler

Yeni ajan, 100 önce/sonra sorusu:

**13. Yeni aracı az kullanıyor.** `follow` 100 sorunun yalnızca 44'ünde çalıştı. Planlayıcı ilk adımda 65 kez genel aramayı, 35 kez `follow`'u seçti.

**14. Olayı doğru karede bulma adımı fena değil.** `follow` kullanılan 44 soruda, olayın yanındaki 5 saniyenin kanıtla örtüşme oranı (IoU ≥ 0,3):

| Üç adaydan hangisi? | Oran |
|---|---|
| Rastgele biri | %33 |
| Modelin seçtiği | %43 |
| En iyisi (üst sınır) | %73 |

**15. Son aralık seçimi en zayıf halka.** Soruların %59'unda iyi bir aday vardı (IoU ≥ 0,3), ajan %25'inde onu seçti. En büyük iyileşme payı burada.

14 ve 15 farklı soru gruplarından geldiği için %43 ile %25 doğrudan karşılaştırılamaz.

**16. Ajanın kanıt seçicisi rastgele seçimden farksız, soruyu değiştirmek düzeltiyor.** Ajanın topladığı adaylar (100 soru, soru başına ortalama 4,6 aday) üzerinde farklı seçiciler:

| Seçici | Acc@GQA | Acc@GQA (IoU) | IoP ≥ 0,5 | IoU ≥ 0,3 |
|---|---|---|---|---|
| Şimdiki: her adaya ayrı "bu anı gösteriyor mu?", çevresindeki karelerle | 20 | 20 | 26 | 25 |
| **Tek soruda karşılaştır: "hangi aralık?"** | **30** | 26 | **39** | 33 |
| Yalnızca aralığın içindeki karelere bakıp evet/hayır | 28 | **29** | 37 | **38** |
| Yalnızca SigLIP benzerliği | 25 | 19 | 36 | 26 |
| Rastgele aday | – | – | 26 | 21 |
| En iyi aday (üst sınır) | – | – | 65 | 59 |

Şimdikine göre Acc@GQA farkı: tek soruda karşılaştırma +10,0 (+3,0 ile +17,2), yalnızca içeriye bakma +8,0 (0,0 ile +16,0). Yani planlayıcılı ajanın sabit yöntemden geri kalması kısmen kötü seçiciden kaynaklanıyor olabilir, **"planlama zarar veriyor" sonucu bu düzeltmeyle yeniden sınanmalı**. Seçiciler aynı sorularda karşılaştırıldığı için en iyisinin sayısı biraz iyimser.

**19. Seçici düzelince planlayıcılı ajan sabit adımlara yaklaşıyor.** Dört seçici, iki koşunun kayıtlı adaylarında (aynı 100 soru, `scripts/compare_judges.py`). Her hücre Acc@GQA / Acc@GQA (IoU):

| Seçici | Sabit adımlı | Planlayıcılı | Planlayıcılıda Acc@GQA farkı (eskiye göre) | Sabit − planlayıcılı, Acc@GQA |
|---|---|---|---|---|
| `padded` (eski) | 32 / 31 | 20 / 20 | | **+12,0 (+2,0 ile +22,0)** |
| `inside` | 30 / **34** | 28 / **30** | +8,0 (+1,0 ile +15,2) | +2,0 (−8,7 ile +12,7) |
| **`choose`** (tek soruda, bütün kareler) | **34** / 32 | **30** / 26 | +10,0 (+3,0 ile +17,1) | +4,0 (−5,9 ile +14,1) |
| `grouped` (kareler adaylara göre gruplu) | 28 / 27 | 26 / 20 | +6,0 (−3,1 ile +15,6) | +2,0 (−8,7 ile +12,7) |

- **6. bulgudaki "sabit adımlar ajandan iyi" sonucu eski seçiciye bağlıymış.** Yeni seçicilerle fark kanıtlanmış değil. "Planlama kanıtı kötüleştiriyor" diyemeyiz. Söyleyebildiğimiz: planlama, eklediği süreye karşılık bir kazanç göstermedi.
- **Karar: `choose`.** Ana ölçümde (Acc@GQA) iki yöntemde de birinci. IoU'lu ölçümde `inside` önde, aralarındaki fark küçük. Seçim bu 100 soruda yapıldığı için sayısı biraz iyimser, asıl ölçüm yeni 200 soruda.

**20. Tarama ajanı ayar sorularında ilk kez baseline'ın önünde görünüyor.** Döngü olmadan, kayıtlı klip eğrilerinden (100 soru, bütün aralıklar 5 saniye, baseline düzeltilmiş). Her hücre Acc@GQA / Acc@GQA (IoU):

| Yöntem | Hepsi | 60 sn'den uzun (30 soru) | 60 sn veya kısa (70) |
|---|---|---|---|
| Baseline | 27 / 31 | 13 / 17 | 33 / 37 |
| Sabit adımlı (`choose`) | 31 / 35 | 33 / 33 | 30 / 36 |
| Tarama, "klip şunu gösteriyor mu?" | 33 / 35 | **37 / 37** | 31 / 34 |
| **Tarama, "klip bu cevabı destekliyor mu?"** | **35 / 40** | 30 / 30 | **37 / 44** |
| Aynısı, olay ve sıra bilgisi olmadan | 30 / 34 | 27 / 30 | 31 / 36 |

- Seçilen taramanın baseline'a farkı: Acc@GQA +8,0 (−1,0 ile +17,5), IoU'lu +9,0 (0,0 ile +18,1). **Sınırda, henüz kanıt değil.**
- Olay ve sıra bilgisi +5,0 katıyor görünüyor (−2,1 ile +12,3).
- 1.632 kuralı deneyip en iyisini seçmek işe yaramıyor: videolar bölünüp dürüst ölçülünce kazanç kayboluyor (30 / 27). Bu yüzden en iyi kuralı almadık, varsayılandan tek bir şeyi, soru cümlesini değiştirdik. Aynı klipte olay ve cevap sayılsın mı (dış incelemedeki soru), fark etmiyor: 35'e 36.
- Uzun videolarda diğer soru cümlesi önde görünüyor, ama 30 soruda fark belirsiz.
- **Ayarlar 04.10'da sabitlendi.** Yeni 200 soru bu ayarla bir kez çalışacak.

**21. Tarama ajanı döngüsüyle birlikte çalıştı: kanıtta önde, döngünün katkısı küçük.** 100 ayar sorusu, bütün aralıklar 5 saniye:

| Yöntem | Doğruluk | Acc@GQA | Acc@GQA (IoU) | Süre | Gönderilen kare |
|---|---|---|---|---|---|
| **Tarama ajanı** | **76** | **35** | **41** | 34,0 sn | 110 |
| Döngüsüz (`scan_no_loop`) | 74 | 34 | 39 | | |
| Tarama yalnızca kanıt için (`scan_ground_only`) | 73 | 34 | 39 | | |
| Sabit adımlı (`choose`) | 75 | 31 | 35 | 21,1 sn (model) | 52 |
| Baseline (düzeltilmiş) | 74 | 27 | 31 | 8,8 sn (model) | 32 |

- Baseline'a fark: Acc@GQA +8,0 (−2,0 ile +17,6), **IoU'lu +10,0 (+0,9 ile +19,6)**. Ayarlar bu sorularda seçildiği için sayılar iyimser.
- Sabit adımlıya fark kanıtlanmış değil: Acc@GQA +4,0 (−6,2 ile +14,4).
- Döngü 2 cevabı düzeltti, hiçbirini bozmadı. 100 sorunun 97'sinde tek hipotez sınandı, yani "çoklu hipotez" kısmı neredeyse hiç çalışmıyor. Yakın bakışın bütün şıkları mı yoksa yalnızca sınananı mı güncellediği (dış incelemedeki soru) fark etmiyor: Acc@GQA 35'e 36.
- **Uzun videolarda sabit adımlıdan iyi değil:** 60 saniyeden uzun 30 soruda 30'a 33. Kazancı kısa videolardan geliyor.
- Bedeli: baseline'ın yaklaşık 4 katı süre.
- **Yeni 200 sorunun sonuçları gelmeden (05.05) yazılan karar:** ana yöntem döngülü tarama ajanı, ayarları değişmeyecek. Ana karşılaştırma, 5 saniyeye eşitlenmiş aralıklarla Acc@GQA'da baseline'a fark.

> **Düzeltme (08.12):** 22. bulgu yeni 200 soruda aynı güçte tekrarlanmadı, bkz. 24. bulgu.

**22. (Yalnızca ayar soruları) Modele videonun tamamını göstermek kanıtı bulmaya yetmiyor gibi.** `dense_1fps` (saniyede bir kare, soru başına ortalama 47 kare), 100 ayar sorusu, bütün aralıklar 5 saniye:

| Yöntem | Doğruluk | Acc@GQA | Acc@GQA (IoU) | Acc@GQA, 60 sn'den uzun | Süre |
|---|---|---|---|---|---|
| Videonun tamamı | 75 | 24 | 30 | 13 | 11,4 sn |
| Baseline (32 kare) | 74 | 27 | 31 | 13 | 8,8 sn (model) |
| Sabit adımlı | 75 | 31 | 35 | **33** | 21,1 sn (model) |
| **Tarama ajanı** | 76 | **35** | **41** | 30 | 34,0 sn |

- Tarama ajanının videonun tamamına farkı: **Acc@GQA +11,0 (+2,0 ile +20,8), IoU'lu +11,0 (+2,0 ile +20,6)**.
- 17. bulgudaki rakip açıklama bu sorularda desteklenmiyor: uzun videolarda daha sık kare vermek baseline'ı iyileştirmedi (13'e 13). Kazanç kare sıklığından değil, aramadan geliyor gibi.
- Sınır: videonun tamamına bakan yöntem daha ucuz ve doğrulukta geride değil. Taramanın getirisi yalnızca kanıtta.

**23. ANA SONUÇ: Tarama ajanı, hiç bakılmamış 200 soruda kanıtı baseline'dan daha iyi buluyor.** 157 yeni video, ayarlar önceden sabit, karşılaştırma önceden yazılmış (21. bulgu), bütün aralıklar 5 saniye:

| | Tarama ajanı | Baseline | Fark, %95 güven aralığı |
|---|---|---|---|
| **Acc@GQA (ana ölçüm)** | **32,5** | 22,0 | **+10,5 (+2,6 ile +18,6)** |
| Acc@GQA (IoU) | 37,0 | 27,0 | +10,0 (+1,5 ile +18,7) |
| Doğruluk | 70,5 | 72,0 | −1,5 (−5,3 ile +2,1) |
| Acc@GQA, 60 sn'den uzun videolar (50 soru) | 38,0 | 12,0 | **+26,0 (+8,3 ile +43,5)** |
| Acc@GQA, 60 sn veya kısa (150 soru) | 30,7 | 25,3 | +5,3 (−2,8 ile +13,9) |
| Süre / soru | 31,5 sn | 7,6 sn | yaklaşık 4 kat |

Aralıklar eşitlenmeden, her yöntemin kendi aralığıyla: Acc@GQA 32,5'e 23,0, fark +9,5 (+1,4 ile +18,0).

- **H1 tarama ajanı için doğrulandı.** Sabit adımlı arama için doğrulanmadı (25. bulgu).
- **H2:** uzun videolardaki kazanç kısalardakinden +20,7 puan fazla (+0,5 ile +40,9).
- **Döngü yardım etmedi.** 1 cevabı düzeltti, 6 cevabı bozdu. Döngüsüz tarama 73,0 / 33,5 / 38,0, döngülü 70,5 / 32,5 / 37,0. Doğruluk farkı −2,5 (−5,2 ile 0,0). Ayar sorularındaki küçük kazanç yeni sorularda tekrarlanmadı. Kazancın kaynağı tarama, döngü değil.
- Doğrulukta kazanç yok.
- Videonun tamamıyla karşılaştırma 24. bulguda. Sabit adımlı arama 25. bulguda.

**24. Yeni sorularda tarama ajanının videonun tamamına üstünlüğü kanıtlı değil.** Aynı 200 soru, bütün aralıklar 5 saniye:

| Yöntem | Doğruluk | Acc@GQA | Acc@GQA (IoU) | Acc@GQA, 60 sn'den uzun (50) | Süre |
|---|---|---|---|---|---|
| Baseline (32 kare) | 72,0 | 22,0 | 27,0 | 12,0 | 7,6 sn |
| Videonun tamamı (saniyede bir kare) | 73,0 | 26,5 | 30,5 | 26,0 | 10,3 sn |
| **Tarama ajanı** | 70,5 | **32,5** | **37,0** | **38,0** | 31,5 sn |

- Tarama − videonun tamamı: Acc@GQA +6,0 (−1,9 ile +13,7), IoU'lu +6,5 (−1,9 ile +14,8), uzun videolarda +12,0 (−6,8 ile +30,6). Yön aynı, ama fark sıfırdan ayrılmıyor. Ayar sorularındaki +11,0 iyimsermiş.
- **Kare sıklığı kazancın bir kısmını açıklıyor olabilir.** Uzun videolarda sık kare vermek Acc@GQA'yı 12'den 26'ya çıkardı. 17. ve 22. bulgularda "kazanç kare sıklığından gelmiyor" demiştik, bunu artık söyleyemeyiz.
- Videonun tamamı, baseline'a yakın sürede kanıtı ondan iyi buluyor görünüyor. **Raporda en güçlü tek geçişli rakip olarak yer almalı.**

**25. Sabit adımlı arama yeni sorularda tutmadı, tarama ajanı onu açıkça geçti.** Aynı 200 soru, bütün aralıklar 5 saniye:

| Yöntem | Doğruluk | Acc@GQA | Acc@GQA (IoU) | Acc@GQA, 60 sn'den uzun (50) | Süre |
|---|---|---|---|---|---|
| **Tarama ajanı** | 70,5 | **32,5** | **37,0** | **38,0** | 31,5 sn |
| Videonun tamamı | **73,0** | 26,5 | 30,5 | 26,0 | 10,3 sn |
| Baseline (32 kare) | 72,0 | 22,0 | 27,0 | 12,0 | 7,6 sn |
| Sabit adımlı arama | 64,5 | 20,5 | 24,0 | 20,0 | 18,1 sn |

- Tarama − sabit adımlı: **Acc@GQA +12,0 (+5,0 ile +19,2)**, IoU'lu +13,0 (+5,4 ile +20,6), doğruluk +6,0 (−0,5 ile +12,6).
- Sabit adımlı − baseline: **doğruluk −7,5 (−14,5 ile −0,5)**, Acc@GQA −1,5 (−8,3 ile +5,3).
- **H1 sabit adımlı arama için doğrulanmadı:** 60 saniyeden uzun videolarda Acc@GQA +8,0 (−4,0 ile +20,8). Ayar sorularındaki uzun video üstünlüğü yeni sorularda aynı güçte çıkmadı.
- Önceki bulgularda sabit adımlı aramayı öne çıkaran sayılar yalnızca ayar sorularından geliyor, onlara dayanarak sonuç yazılmamalı.
- Sabit adımlı arama yedek yöntem olmaktan çıktı. Raporda "denedik, yeni sorularda tutmadı" diye yer alacak.

**26. Tarama ajanının bulduğu 5 saniye cevap için yeterli, ama gerekli değil.** Yeni soruların ilk 100'ü. Aynı model 16 kareyle yeniden cevaplıyor: yalnızca bulunan 5 saniyeden, sonra o 5 saniye çıkarılmış videodan. Gerçek kanıt kendi uzunluğunda.

| Kanıt | Yalnızca o gösterilince doğruluk | O çıkarılınca doğruluk |
|---|---|---|
| **Tarama ajanı** | **79** | 76 |
| Gerçek kanıt (insan etiketi) | 77 | 73 |
| Baseline | 74 | 71 |
| Sabit adımlı | 66 | 71 |
| Rastgele 5 saniye | 62 | 80 |

Videonun tamamı (16 kare): 77.

- **Yeterlilik:** taramanın 5 saniyesi rastgele 5 saniyeden +17,0 (+9,1 ile +25,3), sabit adımlıdan +13,0 (+5,2 ile +21,0) iyi. Baseline'ın 5 saniyesinden +5,0 (−2,0 ile +12,1), kanıtlı değil. Videonun tamamıyla arasında fark görünmüyor: +2,0 (−5,2 ile +9,3).
- **Gereklilik gösterilemedi:** taramanın kanıtı çıkarılınca kayıp, rastgele parça çıkarmaya göre +4,0 (−2,1 ile +11,0). Baseline'da +9,0 (+2,0 ile +16,5), gerçek kanıtta +7,0 (+1,0 ile +14,0).
- **Gerçek kanıt çıkarılınca bile doğruluk yalnızca 77'den 73'e iniyor** (−4,0, −11,5 ile +3,0). Model bu soruların çoğunu o anı görmeden de cevaplıyor. Kanıtı daha iyi bulmanın doğruluğu neden artırmadığını bu açıklıyor olabilir.
- Sınırlar: 100 soru. Tarama, klipleri kendi cevabını destekledikleri için seçiyor ve aynı model yeniden cevaplıyor, bu yüzden yeterlilik kısmen modelin kendisiyle tutarlılığını ölçüyor. Rastgele parça bazen gerçek kanıta denk geliyor.

**27. Planlama sabit adımlara bir şey katmıyor (ayar soruları).** Düzeltilmiş kod, 100 soru, 5 saniyelik aralıklar: sabit adımlar + planlama 75 / 30 / 34 (doğruluk / Acc@GQA / IoU'lu), planlamasız 75 / 31 / 35.

**28. Yalnızca planlamayla ilerleyen ajan baseline'ı geçmiyor (ayar soruları).** 100 soru, 5 saniyelik aralıklar: 74 / 26 / 30, baseline 74 / 27 / 31. Süre 24 sn. 60 saniyeden uzun videolarda ikisi de Acc@GQA 13. Taramanın bu ajana farkı Acc@GQA +9,0 (−2,0 ile +19,6).

### Döngüyü düzeltme planı (26.12, sonuçlardan önce yazıldı)

**Sorun:** yakın bakış yalnızca en güçlü adayın anına bakıyor. Rakip şık hiç sınanmıyor, model kendi tahminini onaylıyor. Model eminken de çalışıyor ve videonun geri kalanını görmüyor.

**Adaylar** (`scripts/explore_loop.py`):
- `single`: şimdiki hali, tek adayın anı.
- `duel`: en güçlü iki adayın anları birlikte.
- `duel_wide`: aynısı ve videonun genelinden 16 kare.
- Her biri iki şekilde: her soruda, ya da yalnızca en güçlü şıkkın olasılığı 0,9'un altındayken.

**Seçim kuralı:** 100 ayar sorusu ve hiçbir koşuda kullanılmamış videolardan 200 yeni val sorusu, toplam 300. En yüksek doğruluk seçilir, eşitlikte daha az kare kullanan. Döngüsüz taramayı hiçbiri geçmezse bu açıkça yazılır. 200 sınama sorusu ayar için kullanılmaz.

**Ara sonuç (26.12, 12.56): ilk bölüm, 100 ayar sorusu.** Karar değil, seçim 300 soru bitince yapılacak. 5 saniyelik aralıklar:

| Döngü | Doğruluk | Acc@GQA | Acc@GQA (IoU) | Düzelttiği | Bozduğu | Ek kare: her soruda / yalnızca kararsızken |
|---|---|---|---|---|---|---|
| Döngüsüz | 74 | 34 | 39 | – | – | 0 |
| `single` (şimdiki) | 76 | 35 | 41 | 2 | 0 | 8,2 / 3,6 |
| **`duel`** | **77** | **36** | **42** | 3 | 0 | 16,0 / 6,7 |
| `duel_wide` | 76 | 35 | 41 | 2 | 0 | 32,0 / 13,4 |

- `duel` önde, ama şimdiki döngüden yalnızca 1 cevap farkla. Döngüsüze farkı doğrulukta +3,0 (0,0 ile +6,9). Kanıt değil.
- Bu sorular iyimser olabilir: şimdiki döngü burada hiç cevap bozmadı, sınama sorularında ise 1 düzeltip 6 bozdu. Bunu 200 yeni soru gösterecek.
- Döngüyü yalnızca model kararsızken çalıştırmak (100 sorunun 42'si) her soruda çalıştırmakla aynı sonucu verdi.
- Videonun genelini eklemek yarar sağlamadı. "Bağlam kayboluyor" açıklaması bu sorularda desteklenmiyor.

**SONUÇ ve karar (26.12, 15.40): `duel`, yalnızca kararsızken. Tasarım donduruldu.** 300 sorunun tamamı, 5 saniyelik aralıklar:

| Döngü (yalnızca kararsızken) | Doğruluk | Acc@GQA | Acc@GQA (IoU) | Düzelttiği | Bozduğu | Ek kare | Döngüsüze göre doğruluk |
|---|---|---|---|---|---|---|---|
| Döngüsüz | 76,7 | 34,7 | 39,3 | – | – | 0 | – |
| `single` (eski) | 77,0 | 35,0 | 40,0 | 5 | 4 | 3,8 | +0,3 (−1,7 ile +2,3) |
| **`duel` (seçilen)** | **77,7** | **35,7** | **40,7** | 7 | 4 | 6,9 | +1,0 (−1,3 ile +3,3) |
| `duel_wide` | 77,3 | 35,7 | 40,3 | 4 | 2 | 13,8 | +0,7 (−1,0 ile +2,3) |

- **Döngünün katkısı kanıtlanmadı.** Seçilen döngünün kazancı 100 ayar sorusundan geliyor (74'ten 77'ye). 200 yeni soruda döngüsüzle aynı: 78,0'a 78,0, 4 cevabı düzeltti, 4 cevabı bozdu.
- Eski döngü yeni sorularda döngüsüzün yarım puan altında kaldı (77,5).
- Kararsız olunan soru: 300'de 129. Kalanında yakın bakış yapılmıyor, sonuç her soruda bakmakla aynı.
- **Dondurulan ayarlar:** `wording: supports`, `loop: duel`, `sure: 0.9`. Tarama ajanı testte bu ayarla bir kez çalışacak. Döngüsüz hali aynı kayıtlardan hesaplanıp raporda yanında verilecek.

**29. Yakın bakış döngüsü zarar vermeden yazılabildi, ama ölçülebilir bir kazanç getirmedi.** Kazancın kaynağı tarama. Raporda döngüye kazanç atfedilmemeli.

**Final test büyüdü:** ana karşılaştırma (tarama, baseline, videonun tamamı) test bölümündeki bütün 1.449 önce/sonra sorusunda yapılacak (732 video). Daha küçük yan karşılaştırmalar 300 soruda kalıyor. Tarama ajanı testte, döngü seçildikten sonra bir kez çalışacak.

## Yeni ajanın sayıları

| Acc | Acc@GQA | Acc@GQA (IoU) | mIoP | mIoU | Kare | Çağrı | Süre/soru |
|---|---|---|---|---|---|---|---|
| 74,0 | 20,0 | 20,0 | 26,3 | 16,1 | 16,7 | 13,0 | 26,1 sn |

Aynı sorularda baseline Acc@GQA'da 28,0 aldı, yani yeni ajan ondan iyi değil (8. bulgu). Genel ajanın yukarıdaki 100 soruluk koşusu başka sorulardan oluşuyor, onunla kıyaslanmamalı.

## Denenecek düzeltmeler

Karşılaştırma bittikten sonra, yalnızca `val` üzerinde:

1. **İkisini birleştirmek (öncelikli).** Önce her zaman olayı bul ve yanına bak. Doğrulayıcı emin değilse ajan devreye girsin: başka bir ana baksın, arasın veya yakınlaşsın. Emin olunca dursun. Sabit yöntem tek başına dersin istediği "gördüğüne göre sonraki adımı seçen ajan" şartını karşılamıyor, bu tasarım karşılıyor. Daha iyi olacağını henüz bilmiyoruz.
2. Son aralık seçiminde olayın yanındaki pencereye öncelik vermek veya adayları tek soruda karşılaştırmak.

## Raporda nasıl kullanırız?

Ajan sonunda baseline'ı geçmese de anlatılacak bir sonuç var: ajan nerede işe yarıyor, nerede ve neden kaybediyor? 2, 4, 6, 7, 8, 9, 13 ve 15 numaralı bulgular tartışma bölümünün temeli olabilir.
