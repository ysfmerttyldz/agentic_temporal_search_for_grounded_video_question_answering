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

## Deney sırası

| Sıra | Deney | Veri | Cevapladığı soru |
|---|---|---|---|
| 1 | Keşif: 12 farklı soruyla klip eğrileri | val, ayar soruları (100) | Hangi soru cümlesi ve hangi birleştirme kuralı kanıtı buluyor? |
| 2 | `scan` | aynı 100 | A baseline'ı geçiyor mu? |
| 3 | `dense_1fps` | aynı 100 | Bütün videoyu görmek yeter mi? |
| 4 | `agent` (hibrit) | aynı 100 | Planlayıcı, doğru başlangıçtan sonra katkı veriyor mu? |
| 5 | `baseline`, `no_planner` | val, **yeni 200 soru** | Bulgular hiç bakılmamış videolarda da geçerli mi? |
| 6 | `blind` ve bütün baseline'lar | test, 300 soru | Rapordaki baseline sayıları |
| 7 | `blind`, `baseline`, `dense_1fps` | EgoSchema, 200 soru | İkinci veri seti, 3 dakikalık videolar |
| 8 | Ablation'lar | val, aynı 100 | Ajanın hangi parçası ne katıyor? |

Hepsi bir geceye sığmayabilir, sıra önceliğe göre.

## Kendimizi kandırmamak için kurallar

- Ayarlar yalnızca 100 ayar sorusunda seçilir. Seçilen tasarım yeni 200 soruda **bir kez** sınanır. Bu soruların videoları ayar sorularındakilerle ortak değil.
- `test` üzerinde bu gece yalnızca tasarımı bitmiş baseline'lar çalışır. Ajanlar `test`e tasarım dondurulduktan sonra girer, test sayılarına bakıp ayar değiştirilmez.
- Her karşılaştırmada IoP, IoU ve aralıkları eşitlenmiş sonuç birlikte verilir. "Baseline + 5 saniye" de tabloda olur.
- Çok sayıda kural denendiği için ayar sorularındaki en iyi sayı iyimserdir, sonuç diye yeni sorulardaki sayı verilir.

## Gece bittikten sonra

Tasarım dondurulunca **kanıtı çıkarma deneyi**: yalnızca seçilen kanıtla, kanıt çıkarılmış halde ve rastgele bir parça çıkarılmış halde aynı soruyu sormak. Model gerçekten o kanıta mı dayanıyor?
