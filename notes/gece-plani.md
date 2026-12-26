# Gece planı ve mimari önerileri

**Tarih:** 26 Aralık 2026 gecesi. Sonuçlar çıktıkça [deney-gunlugu.md](deney-gunlugu.md) ve [bulgular.md](bulgular.md) güncellenecek. Kaynaklar: [docs/RESEARCH.md](../docs/RESEARCH.md).

## Neden yeni bir mimari?

1. 7B model planlayıcı olarak karar verdiğinde kanıt kayboluyor (sabit adımlı 32, ajan 20 Acc@GQA).
2. Baseline kanıtın yerini buluyor ama yaklaşık 1 saniyelik aralık söylüyor.
3. Literatür aynı modelin "ne zaman?" sorusunda zayıf, "bu klipte görünüyor mu?" sorusunda güçlü olduğunu gösteriyor.

## Öneriler

| | Mimari | Fikir | Durum |
|---|---|---|---|
| **A** | **Tarama ajanı (`scan`)** | Bütün videoya bak, her 2 saniyelik klipte olayı ve şıkları evet/hayır diye sor, ikisini sıralarıyla birleştir, en olası şıkkı yakından bakıp sına. Çürürse sıradaki şıkka geç | Yazıldı, bu gece çalışıyor. **En çok bunu bekliyoruz** |
| B | Hibrit ajan (`agent`) | Önce sabit adımlar, emin değilse planlayıcı | Yazıldı, bu gece çalışıyor |
| C | Cevap baseline'dan, kanıt taramadan (`scan_ground_only`) | Tek geçişli cevap + ayrı kanıt bulucu | Yazıldı, kayıtlı eğrilerden de hesaplanabilir |
| D | Adayları tek soruda karşılaştırma | Kanıt adaylarını ayrı ayrı değil birlikte sormak | Bu geceki aralık seçme ölçümünde |
| E | Kanıt uzunluğunu eğriden bulma | Sabit 5 saniye yerine eğrinin yüksek olduğu bölge | Kayıtlı eğrilerden hesaplanacak |

**A neden bir ajan?** En az iki adım (tara, sına), araç (klip tarama), doğrulayıcı (yakından bakış) ve açık bir durma kuralı var: sınanan şık onaylandı, en olası şık zaten sınandı veya bütçe bitti. Sıradaki adım gördüğüne bağlı. Serbest metinle plan yapmıyor, çünkü zayıf olan kısım o.

**Riskler.** Sıralamayla birleştirme bizim eklememiz, bir makalede "sorguyu parçalamak zarar verdi" deniyor. Tarama 32'den fazla farklı kareye bakıyor, bu yüzden adil rakibi 32 karelik baseline değil videonun tamamına bakan `dense_1fps`.

## Karar: tarama ajanına odaklanıyoruz

26 Aralık, 01.40. Akşam koşusunda planlayıcılı ajan sabit adımlardan geride kaldı. Doğrulukta kazanılacak alan da az: videoyu görmeden %50, doğru kanıt verilince %80. Bu yüzden ana mimari artık **tarama ajanı**. Planlayıcılı ajanın ablation'ları sıradan çıkarıldı. Tarama ajanı baseline'ı geçemezse sabit adımlı arama temel alınır ve ana bulgu "bu boyutta bir modelde planlama neden zarar veriyor?" olur.

## Kalan deneylerin sırası (26 Aralık, 13.45)

| Sıra | Deney | Soru | Tahmini süre |
|---|---|---|---|
| 1 | Döngü karşılaştırması (çalışıyor), ardından seçim ve tasarımın dondurulması | 200 val | 15.40'ta biter |
| 2 | `scan_no_event`, `uniform_8` | 100 val | 1,5 saat |
| 3 | **Final test:** baseline | 1.449 test | 3 saat |
| 4 | **Final test:** tarama ajanı | 1.449 test | 13 saat |
| 5 | **Final test:** videonun tamamı | 1.449 test | 4 saat |
| 5b | **Eşit bütçe:** 96 kare gören baseline (`uniform_96`) | 500 test | 4-5 saat |
| 6 | EgoSchema: `blind`, baseline, videonun tamamı, tarama ajanı | 200 | 7-8 saat |
| 7 | `blind`, 8 kare, 16 kare, SigLIP, oracle | 300 test | 2-3 saat |
| 8 | Olay bilgisi olmadan tarama | 300 test | 3 saat |
| 9 | Kanıtı çıkarma deneyi | 300 test | 3 saat |

Toplam yaklaşık 45 saat, 28 Aralık öğleden sonrası. Süreler val ölçümlerinden tahmin. Ana karşılaştırma öne alındı, bir aksilik olursa en önemli sayılar hazır olsun. `scan_no_loop` ve `scan_ground_only` test kayıtlarından hesaplanacak. Yazım takvimi: [TODO.md](../TODO.md).

**Testten önce yazılan analiz planı (26 Aralık, 15.20)**

- Ana karşılaştırma: tarama ajanı ile baseline, Acc@GQA, aralıklar 5 saniyeye eşit. İkinci karşılaştırma: tarama ajanı ile videonun tamamı.
- Eşit bütçe: tarama ajanı ile `uniform_96`, aynı 500 soruda. Tarama öndeyse kazanç yalnızca kare sayısıyla açıklanamaz. Önde değilse raporda bu açıkça yazılır.
- Yan sonuç, seçim için kullanılmayacak: kayıtlı klip puanlarından komşu ağırlığı 0,25 olan yumuşatma (7. incelemenin önerisi).
- Yan sonuç, verimlilik: `adaptive_96` (32 genel kare + en çok 21 klip, 10 klipten başlar, komşu ağırlığı 0,25), tarama testinin kayıtlarından. Üç karşılaştırma: aynı bütçede eşit aralıklı klipler (`uniform_clips_96`), yumuşatılmış döngüsüz tarama, tarama ajanı. Sonuç ne çıkarsa çıksın ana yöntem değişmez. Süre ölçülmediği için yalnızca kare sayısı verilecek.
- `after` ve `before` soruları ayrıca verilecek (1.356 ve 93 soru).

## İlk gecenin deney sırası

Kuyruk 02.05'te boşaltıldı, hatalar düzeltildikten sonra 02.17'de bu sırayla yeniden başlatıldı.

| Sıra | Deney | Veri | Cevapladığı soru |
|---|---|---|---|
| 0 | Gerçek modelle kontrol | birkaç soru | Düzeltilmiş kod çalışıyor mu, en uzun videolar belleğe sığıyor mu? |
| 1 | Dört kanıt seçici | val, ayar soruları (100), iki ajan koşusu | Hangi seçici kanıtı en iyi buluyor? |
| 2 | Klip eğrileri, `scan`, `dense_1fps` | aynı 100 | Tarama ajanı videonun tamamını görmeyi geçiyor mu? |
| 3 | `baseline`, `dense_1fps`, `no_planner` ve **ayarları seçilmiş `scan`** | val, **yeni 200 soru** | Kazanç hiç bakılmamış videolarda da var mı? H1 ve H2 burada sınanır |
| 4 | Kanıtı çıkarma deneyi | yeni 200 sorunun ilk 100'ü | Cevap gösterilen kanıta dayanıyor mu? |
| 5 | `agent` (hibrit), `planner_only`, `scan_no_event`, `uniform_8` | val, ayar soruları | Planlayıcı, olay bilgisi ve kare sayısı ne katıyor? |
| 6 | `blind` ve bütün baseline'lar | test, 300 soru | Rapordaki baseline sayıları |
| 7 | `blind`, `baseline`, `dense_64` | EgoSchema, 200 soru | İkinci veri seti |

`scan_no_loop` ve `scan_ground_only`, `scan` kayıtlarından hesaplanıyor. Ajanlar test sorularında tasarım dondurulmadan çalışmayacak. Sonu gündüze sarkabilir.

## Kanıtı çıkarma deneyi nasıl çalışıyor?

Aynı model her soruyu 16 kareyle yeniden cevaplıyor, yöntemin kendisi tekrar çalışmıyor:

| Koşul | Model ne görüyor? |
|---|---|
| Videonun tamamı | 16 eşit aralıklı kare |
| Yalnızca kanıt | Yöntemin gösterdiği 5 saniye |
| Kanıtsız video | O 5 saniye çıkarılmış video |
| Rastgele bölüm, yalnızca / çıkarılmış | Kontrol: aynı uzunlukta rastgele bir bölüm |
| Doğru kanıt, yalnızca / çıkarılmış | Üst sınır: insanların işaretlediği aralık, kendi uzunluğunda |

Kanıt işe yarıyorsa gösterildiğinde rastgele bölümden daha çok kazandırmalı, çıkarıldığında daha çok kaybettirmeli. Bütün kanıtlar 5 saniyeye eşitleniyor (10 saniyeden kısa videolarda videonun yarısına), yoksa uzun aralık veren yöntem haksız kazanır.

Sınırları: Cevaplayan model, videosuz da soruların yarısını biliyor. Bu yüzden kanıtı çıkarmak doğruluğu az düşürebilir. Deney, cevabın kanıta **bağlı olduğunu** gösterir, modelin iç nedenini kanıtlamaz. `scan` sonuçları gelince aynı deneye eklenecek.

## Kendimizi kandırmamak için kurallar

- Ayarlar yalnızca 100 ayar sorusunda seçilir. Seçilen tasarım yeni 200 soruda **bir kez** sınanır. Bu soruların videoları ayar sorularındakilerle ortak değil.
- `test` üzerinde bu gece yalnızca tasarımı bitmiş baseline'lar çalışır. Ajanlar `test`e tasarım dondurulduktan sonra girer, test sayılarına bakıp ayar değiştirilmez.
- Her karşılaştırmada IoP, IoU ve aralıkları eşitlenmiş sonuç birlikte verilir. "Baseline + 5 saniye" de tabloda olur.
- Çok sayıda kural denendiği için ayar sorularındaki en iyi sayı iyimserdir, sonuç diye yeni sorulardaki sayı verilir.

## Gece bittikten sonra

Tasarım dondurulunca **kanıtı çıkarma deneyi**: yalnızca seçilen kanıtla, kanıt çıkarılmış halde ve rastgele bir parça çıkarılmış halde aynı soruyu sormak. Model gerçekten o kanıta mı dayanıyor?
