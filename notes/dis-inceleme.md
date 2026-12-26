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

# İkinci dış inceleme

**Tarih:** 26 Aralık 2026. Bu kez güncel `project-pipeline` dalına bakıldı.

## Bulunan kod sorunları: dördü de doğruydu, düzeltildi

| Sorun | Düzeltme |
|---|---|
| `no_verify`, bütçe bitince doğrulayıcıyı yine çağırıyordu | Artık planlayıcıdan zorunlu son cevap alınıyor |
| `no_search`, `follow` içinde SigLIP'i kullanıyordu | Ayrı bir `no_retrieval` ablation'ı eklendi |
| Koşu kimliği yalnızca bir klasörün koduna bakıyordu | Tahmini etkileyebilecek bütün kod, ayarlar ve model sürümü dahil |
| Süre yalnızca model çağrılarını ölçüyordu | Soru başına toplam süre ve en yüksek GPU belleği de kaydediliyor. SigLIP indeksi önceden hesaplandığı için dahil değil |

Bu ablation'lar henüz çalıştırılmamıştı, önceki sonuçlar etkilenmedi. Güven aralıkları artık video bazında hesaplanıyor.

## Hibrit ajan: önce ara, gerektiğinde planla

İncelemenin önerisi "doğrulayıcı eminse dur" idi. Sabit adımlı aramanın 100 val sorusundaki kayıtlarında ölçtük:

| Doğrulayıcının güveni | Soru | Cevap doğru | Kanıt doğru (IoP ≥ 0,5) |
|---|---|---|---|
| 0,7'nin altında | 30 | %53 | %47 |
| 0,7–0,9 | 19 | %68 | %42 |
| 0,9 ve üstü | 51 | %90 | %35 |

**Güven cevabın doğruluğunu gösteriyor, kanıtın doğruluğunu göstermiyor.** Bu yüzden ikinci bir koşul ekledik. Hangi işaretin kanıtı öngördüğüne de baktık (99 soru, IoU ≥ 0,3):

| İşaret (ortancaya göre) | Üstünde | Altında |
|---|---|---|
| Adaylar arasındaki puan farkı | %39 | %38 |
| Olayın karede görünme olasılığı | %46 | %31 |

Puan farkı hiçbir şey söylemiyor. Olayın görünürlüğü zayıf ama işe yarar bir işaret, planlayıcı bu olasılık 0,5'in altındaysa da devreye giriyor. Bu karar aynı 100 soruya bakılarak verildi, bu yüzden **kullanılmamış val sorularında doğrulanmalı**.

## Sonraya bıraktıklarımız

Kanıtı çıkarıp yeniden sorma deneyi (zaman kalırsa), farklı pencere uzunlukları, kalibrasyon grafiği. Streamlit arayüzü ve başlık değişikliği planda yok.

# Üçüncü ve dördüncü dış inceleme

**Tarih:** 26 Aralık 2026 gecesi.

- **Aralık uzunluğunu eşitleme** önerisi yapıldı ve ana sonucumuzu değiştirdi (8. bulgu).
- **Tarama ajanı için puanlama önerileri**, kayıtlı klip eğrilerinde GPU'suz karşılaştırılacak: olayla cevabın aynı klipte sayılıp sayılmaması, olaydan uzaklaştıkça azalan ağırlık, şık puanlarını ham / z-puanı / sıra / tepe belirginliği ile ölçekleme.
- **Doğrulayıcının kendi hatasını güçlendirmesi** uyarısı haklı: ilk tahmin ile yakın bakış aynı modelden geliyor. Döngülü ve döngüsüz sonuç karşılaştırılacak.
- Denenen kural sayısı çok (1.632) ve soru az (100). Bu yüzden kural, videoların bir bölümünde seçilip kalanında ölçülüyor, asıl karar hiç bakılmamış 200 soruda.

# Beşinci dış inceleme: 36 deneylik liste

**Tarih:** 26 Aralık 2026 gecesi. README ve TODO'nun eski haline göre, altı haftalık bir plan. Teslime 8 gün var.

- **Zaten var veya kuyrukta:** videoyu görmeden, 16 ve 32 kare, SigLIP, sabit adımlı arama, ajan, üst sınır, araç ablation'ları, maliyet, video bazlı güven aralıkları, çoklu hipotez araması (tarama ajanı).
- **Hemen yapıldı (GPU'suz):** kanıt oranı ve video uzunluğu analizi (17. bulgu), cevap/kanıt hata tablosu (18. bulgu).
- **Eklendi, kuyrukta:** kanıtı çıkarma deneyi, 8 karelik baseline.
- **Yapılmayacak:** 64 karelik tam bütçe tablosu, dört farklı durma kuralı, altı arama sorgusu, yeni modeller, 1.000 soruluk test, yeni başlık. Süre yetmez ve ana sorumuzu değiştirmez.

# Altıncı dış inceleme: kod incelemesi

**Tarih:** 26 Aralık 2026 gecesi, `9bfc249` sürümü. Bu kez güncel kod okunmuş. İddiaları koda ve kayıtlı 100 soruya (önce/sonra, val) bakarak kontrol ettik, GPU kullanmadan.

**Ana tespit yarı doğru.** Kanıt seçici planlayıcılı ajanda bozuk, sabit yöntemde değil. Aynı seçici, IoP ≥ 0,5:

| | Seçicinin seçtiği | Rastgele aday | En iyi aday |
|---|---|---|---|
| Planlayıcılı ajan | 26 | 26 | 65 |
| Sabit adımlı | **40** | 31 | 58 |

Sabit yöntemde seçici, ilk adayı almaktan da iyi: Acc@GQA 32'ye 28, fark +4,0 (+1,0 ile +8,2). Ayrıca en iyi aday bile soruların %35–42'sinde yanlış, yani adayları **bulmak** da seçmek kadar sorun.

| İddia | Kodda doğru mu? | 100 soruda kaç kez? | Karar |
|---|---|---|---|
| Seçici aday dışındaki kareleri de görüyor | evet | her soruda | düzeltilecek, içeriye bakınca Acc@GQA 20 → 28 |
| 8.1 Aramada bakılan kare aday olmuyor | evet | 417 karenin 109'u, 37 soru | düzeltilecek |
| 8.2 İyi aday 8 sınırına takılıyor | mümkün | 0 (soru başına ortalama 4–5 aday) | gerek yok |
| 8.3 Görülmemiş aralık dönüyor | mümkün | 0 | tek satır, düzeltilecek |
| 8.4 Eski kanıt yeni cevapla birleşiyor | evet | 1 | tek satır, düzeltilecek |
| 8.5 `follow` bütçeyi bitiriyor | mümkün | 55 çağrının 1'i | gerek yok |
| Aynı cevap iki kez düşük güvenle durduruyor | mümkün | 3 durma, güven hiç 0,5'in altında değil | gerek yok |
| Doğrulayıcı en çok 8 kare görüyor | evet | sabit yöntemde 100 sorunun 92'si sınırda | denenebilir, ama doğruluk tavanı 80 |
| Olay tek karede kontrol ediliyor | evet | her soruda | tarama ajanı zaten klip başına 3 kare kullanıyor |
| Tarama ajanı 200 kareye kadar bakıyor | evet | | rakibi 32 kare değil, `dense_1fps` |
| Tarama: aynı klip hem olay hem cevap sayılıyor | evet | | klip eğrilerinde iki kural karşılaştırılacak |
| Tarama: yakın bakış bütün şıkları güncelliyor | evet | | kayıtlardan hesaplanabilir, karşılaştırılacak |

"Tek soruda karşılaştır" denememizde (Acc@GQA 30) model bütün kareleri birlikte gördü. Kareleri adaylara göre gruplama önerisi henüz denenmedi.

## Düzeltilen hatalar (26 Aralık, 02.20)

Dış incelemedekiler:

- Aramada bakılan her kare artık kanıt adayı.
- Görülmemiş bir aralık artık sonuç olarak dönmüyor.
- Son cevap değişirse eski cevabın kanıtı öne alınmıyor.
- `top_k_times` sıfır kare istenince bütün kareleri döndürüyordu.
- Seçicinin dört biçimi var (`agent.judge`): `padded` (eski), `inside`, `choose`, `grouped`. Hangisinin kullanılacağına `scripts/compare_judges.py` ile val üzerinde karar verilecek.

Kendi taramamızda bulunanlar:

- **`[1.4 - 4.2]` biçimindeki aralıklar okunmuyordu**, baseline'ın doğruluğu 3 puan düşük görünüyordu.
- SigLIP dizinini ilk kez çıkarma süresi soru süresine ekleniyordu. Artık ayrı kaydediliyor (`index_seconds`).
- Koşu yarıda kesilirse yarım kalan satır, devam ederken dosyayı bozabiliyordu.
- "before and after" ve "After X, what..." biçimindeki sorularda olay yanlış ayrılıyordu. NExT-GQA'nın önce/sonra sorularında yok, EgoSchema'da 500 soruda en çok 11.

Ayrıca bu gecenin 800 sorusunun videoları tek tek açıldı: bozuk video yok, videonun dışına taşan etiket yok.

## 7. inceleme (26 Aralık, 15.10): Scan Agent V2 önerisi

İnceleyen, `b492add` sürümünün kayıtlarını yeniden puanlamış. Sayıları bizimkilerle aynı. İki yeni sürüm önermiş: kararsızken bakan ağırlıklı döngü (`scan_selective`) ve kanıt eğrisini komşu kliplerle yumuşatma (`scan_smooth`). Yamayı uygulamadık, önerileri kendi kodumuzla kayıtlardan hesapladık. Döngüsüz taramaya karşı, 5 saniyelik aralıklar, her hücre Acc@GQA:

| Öneri | 100 ayar sorusu | 200 yeni soru | 300 soruda fark |
|---|---|---|---|
| Döngüsüz tarama (karşılaştırma) | 34,0 | 33,5 | |
| Yumuşatma 0,10 | 34,0 | 34,0 | +0,3 (−1,7 ile +2,3) |
| **Yumuşatma 0,25 (önerilen)** | 36,0 | 35,0 | +1,7 (−1,0 ile +4,4) |
| Yumuşatma 0,50 | 32,0 | 36,0 | +1,0 (−2,7 ile +4,7) |
| Yumuşatma 1,00 | 30,0 | 35,5 | 0,0 (−4,3 ile +4,3) |
| Olay kesinlikle önceki klipte (`gap > 0`) | 36,0 | 32,5 | 0,0 (−2,7 ile +2,6) |
| En iyi 2 klibin ortalaması | 34,0 | 32,5 | −0,7 (−1,7 ile 0,0) |
| En iyi 3 klibin ortalaması | 34,0 | 33,0 | −0,3 (−1,4 ile +0,7) |
| Yakın bakış 0,5 ağırlıkla, eşik 0,70 | 35,0 | 33,0 | 0,0 (−1,6 ile +1,7) |

- **Hiçbiri kanıtlı bir kazanç değil.** Yumuşatmanın kazancı 0,25'te en yüksek, iki yanında azalıyor. 200 yeni soru artık bu öneriyi seçmekte kullanıldığı için onun için temiz bir sınama sayılmaz.
- Yumuşatma cevabı değiştirmiyor, yalnızca gösterilen anı değiştiriyor. İnceleyenin doğruluktaki kazancı (70,5 → 73) yumuşatmadan değil, döngüyü kapatmaktan geliyor.
- Yakın bakışı zayıflatmak döngünün sorununu çözmüyor: ağırlık 0,25 ile 1 arasında sonuç neredeyse aynı.

**Diğer iddialar**

| İddia | Doğru mu? | Not |
|---|---|---|
| Döngü 1 cevabı düzeltti, 6 cevabı bozdu | evet | 23. bulgu, yeni döngü bu yüzden seçiliyor |
| Erken durma kapalı (`sure: 1.1`) | evet | bilerek, döngü seçilene kadar |
| Tarama daha çok kare görüyor, eşit bütçeli rakip yok | **evet, en önemli eksik** | tarama ortalama 105, videonun tamamı 43 kare |
| Yeni 200 sorunun %95'i "after" | evet | 190'a 10. Testte 1.356'ya 93. İki tür ayrı raporlanmalı |
| Satır sonu olmayan geçerli son kayıt siliniyor | evet, etkisi küçük | o soru yeniden çalışır, sonuç kaybolmaz |
| Önbellekli sorular gerçek modelde denenmedi | kısmen | `check3`: 1 klip, 5 soru. Konumlar aynı, en büyük olasılık farkı 0,009. Daha çok kliple tekrarlanabilir |
| Notebook ve rapor eski mimaride, `main` geride | evet | takvimde, 27-31 Aralık |

## 8. öneri (26 Aralık, 16.00): Adaptive Multi-Resolution Agent

Codex'in yazdığı yeni ajan. 32 kareyle genele bakıyor, seyrek kliplerle başlıyor, sonra her gözlemden sonra hangi klibe bakacağını yeniden seçiyor (keşfet, komşusuna bak, olayın ardına bak). Bütçe bitince duruyor. Kodu okuduk: ajan yalnızca istediği klibin puanını görüyor, kayıtlardan yeniden oynatma adil.

Öneri "taramadan +3,5 puan iyi" diyor. Ama aynı anda üç şey değişiyor: döngü kapalı, yumuşatma açık, klipler seçilerek bakılıyor. Ayırınca (5 saniyelik aralıklar, Acc@GQA):

| Yöntem | 100 ayar sorusu | 200 yeni soru | Kare (200 yeni soru) |
|---|---|---|---|
| Tarama, eski döngü | 35 | 32,5 | 105 |
| Döngüsüz tarama | 34 | 33,5 | 96 |
| Döngüsüz tarama + yumuşatma 0,25 | 36 | 35 | 96 |
| **`adaptive_96`** | 36 | **36** | **81** |
| Aynı bütçe, eşit aralıklı klipler | 35 | 32,5 | 81 |
| `adaptive` (64 kare) | 27 | 30,5 | 61 |

- **Uyarlanır aramanın kendi katkısı küçük:** döngüsüz ve yumuşatılmış taramaya göre 300 soruda +0,7 (−1,3 ile +2,6).
- 300 sorunun 169'unda video kısa olduğu için `adaptive_96` zaten bütün kliplere bakıyor, yani taramayla aynı.
- **Ayara duyarlı:** başlangıç klibi 10 yerine 8 olunca 31 / 34, 12 olunca 34 / 34,5, 14 olunca 32 / 33,5. Önerilen değer en iyi nokta, bu yüzden sayı iyimser.
- **Değerli tarafı maliyet:** benzer sonuç, eski döngülü taramadan %23, döngüsüz taramadan %16 daha az kareyle (105 ve 96 yerine 81). Kare seçimi eşit aralıklı kliplerden iyi görünüyor.
- 200 yeni soru artık birçok sürümü karşılaştırmakta kullanıldı, bu sürümler için temiz sınama değil.

**Karar:** ana yöntem değişmiyor, tasarım dondurulmuş durumda. Bu ajan yalnızca taramanın da baktığı kliplere baktığı için testte GPU olmadan, taramanın kayıtlarından hesaplanacak: `scripts/replay_adaptive.py`. Ayarı testten önce sabitlendi. Fikir ve aramanın ilk hali Codex ile yazıldı, raporun yapay zeka kullanım beyanında geçmeli.
