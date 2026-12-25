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

## Deney sırası

| Sıra | Deney | Veri | Cevapladığı soru |
|---|---|---|---|
| 1 | Keşif: 12 farklı soruyla klip eğrileri | val, ayar soruları (100) | Hangi soru cümlesi ve hangi birleştirme kuralı kanıtı buluyor? |
| 2 | `scan`, `dense_1fps` | aynı 100 | Baseline'ı ve videonun tamamını görmeyi geçiyor mu? |
| 3 | **`scan`, seçilen ayarla** | val, **yeni 200 soru** | Kazanç hiç bakılmamış videolarda da var mı? |
| 4 | `baseline`, `dense_1fps`, `no_planner` | aynı yeni 200 | 3. satırın rakipleri |
| 5 | `scan_no_event`, `agent` (hibrit) | val, ayar soruları | Olay ve sıralama ne katıyor? Planlayıcı sabit adımlardan sonra yararlı mı? |
| 5b | **Kanıtı çıkarma deneyi** (`scripts/evidence_test.py`) | yeni 200 sorunun ilk 100'ü | Cevap gösterilen kanıta gerçekten dayanıyor mu? |
| 5c | `uniform_8` | val, ayar soruları | Çok az kareyle ne kadar kaybediliyor? |
| 6 | `blind` ve bütün baseline'lar | test, 300 soru | Rapordaki baseline sayıları |
| 7 | `blind`, `baseline`, `dense_1fps` | EgoSchema, 200 soru | İkinci veri seti, 3 dakikalık videolar |

`scan_no_loop` ve `scan_ground_only` ayrıca çalıştırılmıyor, `scan` kayıtlarından birebir hesaplanabiliyor. Sıra önceliğe göre, sonu gündüze sarkabilir.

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
