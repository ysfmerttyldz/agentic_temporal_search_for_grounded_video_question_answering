# Odak kararı: önce/sonra soruları

**Tarih:** 25 Aralık 2026. Başlık ve veri setleri değişmedi, yalnızca ana araştırma sorusu daraldı.

> **Araştırma sorusu:** Önce sorudaki olayı bulup sonra onun çevresine bakan bir ajan, kanıtı tek geçişli modelden daha iyi bulur mu?

## Değerlendirilen seçenekler

| Seçenek | Artısı | Eksisi |
|---|---|---|
| **Önce/sonra soruları (seçilen)** | Soru zaten iki adımlı, ajan kullanmanın doğal nedeni var, videoda kolay anlatılır | Yeni araç kazanç getirmeyebilir |
| Doğru cevap, yanlış kanıt | Az iş, ilginç analiz | Ajan geri planda kalır |
| Az kareyle arama | Maliyet açısından ilginç | Ajan az kareye baksa da daha yavaş |

İkinci seçeneğin analizini (doğru cevabı doğru kanıtla mı verdi?) yine de rapora ekleyeceğiz. Notebook bunu hesaplıyor.

## Veri

| | val | test |
|---|---|---|
| "Sonra" soruları (TN) | 879 | 1356 |
| "Önce" soruları (TP) | 52 | 93 |
| Toplam | 931 | 1449 |

- Kanıt bölümleri kısa: önce/sonra sorularında ortanca yaklaşık 4 saniye (val).
- Olay ve yön, val'deki 931 sorunun 927'sinde soru metninden okunabiliyor. Veri setinin soru türü etiketi ajana verilmiyor.
- Soruların yaklaşık %40'ı olayın yerini de söylüyor ("at the start", "in the middle", "at the end").

## Yeni araç: `follow(event)`

1. SigLIP2, soruda geçen olay için üç aday an önerir. Soru yer belirtiyorsa bu da hesaba katılır.
2. VLM her adayın karesine bakıp "bu olay görünüyor mu?" sorusunu yanıtlar, en olası an seçilir.
3. Ajan o anın hemen sonrasındaki (veya öncesindeki) 5 saniyeye bakar.
4. Doğrulayıcı cevabı, puanlayıcı kanıt aralığını seçer.

Aracın katkısını `no_follow` ablation'ı ölçer: aynı ajan, bu araç olmadan.

## Raporda açıkça yazılması gerekenler

- "Önce" soruları çok az, bulgular pratikte "sonra" soruları için geçerli.
- EgoSchema'daki 500 sorunun yalnızca 11'inde önce/sonra ifadesi var. Orada yeni araç neredeyse hiç devreye girmez, yani ikinci deney genel ajanı uzun videolarda sınar.
- Yöntemin parçaları VideoAgent, VideoMind ve DiffGround'dan esinleniyor.

## Yedek plan

Araç val'de kazanç getirmezse izlere bakıp bir kez düzelteceğiz. Yine olmazsa genel ajana döneceğiz.

## Baseline'lar

| Baseline | Modelin gördüğü | Sorusu |
|---|---|---|
| `dense_1fps` | Videonun tamamı, saniyede bir kare (en fazla 128) | Model her şeyi görebiliyorsa aramaya gerek var mı? |
| `baseline` (`uniform_32`) | Eşit aralıklı 32 kare | Ana baseline, ajanın kare bütçesiyle aynı |
| `uniform_16` | Eşit aralıklı 16 kare | Ajanın gerçekten baktığı kare sayısına yakın |
| `siglip_16` | Soruya en benzeyen 16 kare | Ajan olmadan yalnızca arama yeter mi? |

**Bütün ham kareler neden değil?** Önce/sonra sorularının videoları ortanca yaklaşık 1.000 kare, EgoSchema videoları yaklaşık 5.400 kare. Bu kadar kare 12 GB'lık karta ve modelin bağlamına sığmaz. Saniyede bir kare, videonun tamamını görmenin yapılabilir hali.

**`dense_1fps` ile 32 kare ne kadar farklı?** Test sorularında ortanca video 33 saniye, yani çoğu soruda iki yöntem birbirine yakın. Asıl fark uzun videolarda: soruların %10'unda video 84 saniyeden uzun. EgoSchema'da (180 saniye) fark daha da belirgin olur, orada 128 kare sınırı devreye girer.
