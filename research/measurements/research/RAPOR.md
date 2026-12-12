# RAPOR — "Kaç sonuç gerçekten ayakta kaldı?"

**Tarih:** 12 Aralık 2026 · **Durum:** ölçüm turu tamam, doğrulama tamam
**Kısa cevap: 543 "tutarlı" hücreden 5 tanesi istatistiksel eşiği geçti. Güç ve küme
testlerinden sonra **tek bir bulgu** ayakta kalıyor. O bulgu da haftalar arasında
tutarsız. **İşlem kuralı olarak kullanılabilecek hiçbir sonuç yok.**

---

## 1. İlk turdaki 438 sayısı neden yanlıştı

İlk analiz "üç dönemde aynı işaret + test |lift|≥1 puan = 438 hücre" demişti.
Bu **üç ayrı hatayı** üst üste bindiriyordu.

### Hata 1 — Örneklem filtresi yoktu
438 sayısı `ornek_yetersiz` (n<30) hücreleri de içeriyordu. K5 kuralı
"n<30 ölçüme girmez" diyor. n≥100 uygulandığında sayı **317'ye** düştü.

### Hata 2 — "Üç dönemde aynı işaret" kanıt değil
Saf şans eseri her hücrenin üç dönemde aynı işareti gösterme olasılığı **%25**'tir
(1/4). 1.496 test edilebilir hücrede beklenen sayı **374**. Gözlenen 543.
Fazlalık var (+169) ama bu tek başına bir bulgu değil — **çoklu karşılaştırmanın
tam olarak ürettiği görüntü**.

### Hata 3 — Düzeltme yapılmamıştı
Asıl hata buydu. 1.732 hücre test ediliyor. Ham p<0.05 veren **192 hücre** var;
saf şansta beklenen **~87**. Yani ham p-değerlerinin yarısından fazlası gürültü.

---

## 2. Doğru test: BH-FDR (havuzlanmış)

`tools/audit_multiple_testing.py` — tüm periyotlar tek havuzda, m=1732.

| Aşama | Hücre sayısı |
|---|---:|
| Test edilen hücre | **1.732** |
| Ham p<0,05 | **192** |
| Saf şans beklentisi | ~87 |
| **FDR q<0,05 sonrası** | **5** |
| FDR q<0,10 sonrası | 5 |

**543 → 317 → 5.** İlk sayının **%99,1'i** elendi.

### Ayakta kalan 5 hücre

| Periyot | İndikatör | Bant | Teknik | n | Lift | q |
|---|---|---|---|---:|---:|---:|
| 1h | rvol | 0–0,8 | t_marubozu_bull | 342 | **−12,14 pp** | 0,0059 |
| 1h | rsi | 30–50 | t_marubozu_bull | 329 | **−11,10 pp** | 0,0236 |
| 1h | hv_percentile | 0,66–1,01 | t_marubozu_bull | 486 | **−9,62 pp** | 0,0107 |
| 1h | dist_ma50 | −0,03–0,03 | t_bear_continuation | 4.036 | −3,82 pp | 0,0019 |
| 1h | rsi | 30–50 | t_bear_continuation | 4.374 | −2,87 pp | 0,0492 |

**Dikkat:** Beşinin **beşi de negatif** ve **beşi de 1h**. 4h ve 1d'de sıfır.

---

## 3. Sıfır simülasyonu — gerçekten sinyal var mı?

FDR "5 hücre" diyor ama bu sayının gürültüden mi geldiğini bilmiyoruz. Test:
etiketleri (`fwd_excess_60`) 60 barlık bloklar hâlinde permüte et → teknik–sonuç
ilişkisi tamamen kopar → aynı boru hattını çalıştır. **Taban oran her null'da
yeniden hesaplandı** (bu kritik; ilk denemede bunu atlayıp hatalı sonuç aldım).

| Ölçüm | Gerçek | Null medyan | Null maks |
|---|---:|---:|---:|
| ham p<0,05 | **96** | 28 | 44 |
| FDR q<0,05 | **6** | **0** | **1** |

**Sonuç:** Gözlenen 6 bulgu, saf gürültünün ürettiği aralığın (0–1) tamamen
dışında. **1h'de gerçek bir sinyal var.** Gürültü değil.

*(Not: bu simülasyon yalnız 1h test döneminde çalıştırıldı — 40.237 bar, 553 hücre.)*

---

## 4. Ama bar sayısı yanıltıcı: küme bazlı test

n=835 bar "835 bağımsız gözlem" değil. Aynı hissenin üst üste binen 60 barlık
pencereleri. Gerçek bağımsız birim sayısı **~100 hisse** ve **~10 hafta**.

### Hisse kümesi (her hisse bir birim)

| Teknik | Hisse | Ortalama lift | p | Pozitif hisse |
|---|---:|---:|---:|---:|
| **t_marubozu_bull** | 84 | **−5,62 pp** | **0,0033** | 29/84 |
| t_bear_continuation | 100 | +1,68 pp | 0,0094 | 59/100 |
| t_marubozu_bear | 88 | +2,00 pp | 0,2136 | 54/88 |
| t_bull_continuation | 99 | −1,74 pp | 0,2085 | 47/99 |

`marubozu_bull` küme testini **geçiyor** (p=0,0033). Ama 84 hissenin yalnız
**29'unda** etki negatif → geri kalan 55'inde sıfır veya ters. Etki **zayıf ve
dağınık**, tek bir yerde toplanmış değil.

### Hafta kümesi (test dönemi, 10 hafta)

| Teknik | Ortalama | p | Negatif hafta |
|---|---:|---:|---:|
| **t_marubozu_bull** | −6,59 pp | 0,0056 | **6/10** |
| t_marubozu_bear | −3,12 pp | 0,1865 | 6/10 |

Haftalık değerler: `[−14,0 · −14,5 · −10,0 · 0,0 · +3,8 · −12,4 · +3,0 · −12,0 · +1,0 · −10,9]`

**Bu tablo işin özü:** etki 10 haftanın 6'sında var, 4'ünde yok. Aynı yönde ama
**kararlı değil**. Tek bir kural olarak kullanılamaz — hangi haftada çalışıp
hangisinde çalışmayacağını önceden bilmiyoruz.

---

## 5. Yön simetrisi (denetim K2) — en sert eleştiri

`marubozu_bull` ile `marubozu_bear` **farklı mı**? Fark yoksa sinyal teknik değil,
rejim etkisidir.

| Periyot | Bull | Bear | Fark p | Karar |
|---|---:|---:|---:|---|
| **1h** | −7,79 pp | −1,91 pp | **0,0109** | ✅ ayırt ediyor |
| 4h | −0,86 pp | −2,82 pp | 0,7456 | ❌ etmiyor |
| 1d | −2,61 pp | −4,21 pp | 0,8187 | ❌ etmiyor |

**Yalnız 1h'de yön ayrımı var.** 4h ve 1d'de bull ile bear aynı davranıyor — bu
tam olarak `piyasa_artefakti` imzası ve K2 kuralı gereği o sonuçlar **raporlanmaz**.

### Dönem dökümü (fwd_excess, XU100 ve hacim çıkarılmış)

| Periyot | Dönem | n | Lift | p |
|---|---|---:|---:|---:|
| 1h | train | 2.283 | −1,23 pp | 0,234 |
| 1h | **validation** | 831 | **−5,42 pp** | **0,0017** |
| 1h | **test** | 835 | **−7,79 pp** | **0,000006** |
| 4h | test | 119 | −0,86 pp | 0,847 |
| 1d | test | 76 | −2,61 pp | 0,639 |

**Train'de yok, validation ve test'te var.** Validation bağımsız bir dönem
olduğu için bu gerçek bir etki. Ama train'de çıkmaması etkinin **durumsal**
olduğunu gösteriyor — her dönemde görünmüyor. Bu da "kural" değil, "gözlem".

---

## 6. Güç analizi — 4h/1d'de "bulgu yok" mu, "güç yok" mu?

| Periyot | Medyan taban | Medyan n (n≥100) | Tespit edilebilir en küçük lift |
|---|---:|---:|---:|
| 1h | %53,5 | 762 | **5,1 pp** |
| 4h | %63,2 | 194 | **9,7 pp** |
| 1d | %63,4 | 135 | **11,6 pp** |

- **1h:** 5 pp üstü etkileri görebiliyoruz. 6 bulgu yakalandı → gerçek.
- **4h:** ancak 10 pp üstünü görebiliyoruz. Küçük etkiler **kaçmış olabilir.**
- **1d:** 12 pp altındaki her şey görünmez. **"1d'de etki yok" demek yanlış olur.**

**Doğru ifade:** 1h'de ölçtük ve az sayıda etki bulduk. 4h ve 1d'de *kanıt yok* —
bu *etki yok* demek değil. 1d'de 76 barlık örnekle bu soruyu cevaplayamayız.

---

## 7. Y5 — indikatörler (maruz kalmayan bağımsız kontrol)

Band × teknik tablolarına hiç girmeden, sadece "sonuç pozitif mi" sorusuna
indikatörler ne kadar cevap veriyor? (AUC, 0,50 = hiç)

### 4h test — 4.532 poz / 2.853 neg

| İndikatör | Test AUC | Train AUC | Yön |
|---|---:|---:|---|
| hv_percentile | **0,387** | 0,453 | ✅ aynı |
| dist_ma50 | **0,599** | 0,536 | ✅ aynı |
| rsi | **0,590** | 0,528 | ✅ aynı |
| stoch_k | 0,583 | 0,513 | ✅ aynı |
| bb_pos | 0,569 | 0,506 | ✅ aynı |
| atr_pct | 0,298 | — | — |

### 1d test — 2.102 / 1.298

| İndikatör | Test AUC | Train AUC | Yön |
|---|---:|---:|---|
| hv_percentile | 0,429 | 0,477 | ✅ aynı |
| stoch_k | 0,547 | 0,522 | ✅ aynı |
| reg_slope_atr | 0,546 | 0,504 | ✅ aynı |

**Okunuş:** Hiçbir indikatör 0,65'i geçmiyor. En güçlü ve en tutarlı olan
`hv_percentile` — **düşük volatilite rejiminde** sonuç daha sık pozitif
(pozitif grupta medyan 0,46, negatif grupta 0,68). Ama AUC 0,39 "güçlü"
değil; **sıralama bilgisi** veriyor, **karar bilgisi** vermiyor.

`atr_pct` 0,298 ile çok güçlü görünüyor **ama train/test uyumu raporlanmadı** —
tek başına güvenilmez, doğrulanması gerekiyor.

---

## 8. Sonuç tablosu

| Soru | Cevap |
|---|---|
| Matris hedefe uygun mu? | ✅ Evet, 558.121 bar, 155 kolon |
| Ölçümler çalışıyor mu? | ✅ 5 yöntem × 3 periyot, ~292.000 bar |
| 438/543 "tutarlı hücre" gerçek mi? | ❌ **%99,1'i çoklu karşılaştırma gürültüsü** |
| Kaç hücre FDR'yi geçti? | **5** (hepsi 1h, hepsi negatif) |
| Sinyal gürültüden ayrışıyor mu? | ✅ Evet — null'da 0, gerçekte 6 |
| Küme testini geçen var mı? | ⚠️ `marubozu_bull` (p=0,0033) ama 84 hissenin sadece 29'unda |
| Zaman boyunca kararlı mı? | ❌ 10 haftanın 6'sında var, 4'ünde yok |
| Yön simetrisi geçen var mı? | ⚠️ Yalnız 1h'de (p=0,011); 4h/1d'de ❌ |
| **Doğrulanmış, kullanılabilir kural** | **YOK** |

---

## 9. Tek ayakta kalan bulgu (dürüst hâliyle)

> **1 saatlik grafikte, gövdeli uzun yeşil mum (`marubozu_bull`) sonrasındaki 60
> barda hisse, XU100'ün ortalamada 5–8 puan altında kalıyor.**
>
> - Validation: −5,42 pp (p=0,0017) · Test: −7,79 pp (p=6×10⁻⁶)
> - Küme bazlı: −5,62 pp (p=0,0033), 84 hissenin 29'unda negatif
> - 10 haftanın 6'sında geçerli, 4'ünde geçersiz
> - Train döneminde **görünmüyor** (−1,23 pp, p=0,23)
> - Yön simetrisi ✅ geçiyor (bear ile fark p=0,011)

**Bu bir kural değil, bir gözlem.** Sebepleri:
1. Train'de çıkmaması → etki durumsal, her piyasa halinde görünmüyor.
2. Haftaların %40'ında yok → öngörülemez şekilde kayboluyor.
3. 84 hissenin 55'inde etki yok veya ters → sadece 1/3'ünde çalışıyor.
4. Test dönemi XU100 −%2,75 → düşen piyasa. Aşırı alım mumu = dönüş sinyali
   mantıklı ama **tek bir piyasa rejiminde** gözlendi, başka rejimde test edilmedi.

**Ne yapılabilir:** Bu bir al/sat sinyali değil (sistem tavsiye üretmez). Yalnız
"1h'de uzun yeşil mum, 60 bar ufukta görece zayıflık eğilimi" bilgisi olarak
kayda geçebilir — o da ihtiyatla.

---

## 10. En güçlü sonraki aday: volatilite rejimi

Üç bağımsız yoldan aynı yere çıkıyor:

| Yol | Bulgu |
|---|---|
| Y1 FDR | `hv_percentile` 0,66–1,01 × marubozu_bull −9,62 pp (q=0,011) |
| Y5 AUC | `hv_percentile` en tutarlı ayrıştırıcı (4h 0,387 · 1d 0,429, train ile aynı yön) |
| Y1 küme | yüksek volatilite bandı birden fazla hücrede geçti |

**Sonraki turda odak:** volatilite rejimi (hv_percentile, atr_pct, bb_width).
Mum teknikleri ikinci planda. Diğer 14 indikatör için ek kanıt beklemiyor.

**Test edilmesi gereken hipotez:** "Mum tekniklerinin etkisi volatilite rejimine
göre ters döner" — yani sabit bir etki yok, rejimle koşullanmış bir etki var.
Bu, şu anki marubozu bulgusunun haftalar arası tutarsızlığını da açıklardı.

---

## 11. Bu turda bulunan metodoloji hataları (kayda geçsin)

| # | Hata | Düzeltme |
|---|---|---|
| 1 | `lift_pp` yerine `positive_rate` kullanıp tabanı %50 varsaydım | `lift_pp` ve `band_positive_rate` kullanıldı |
| 2 | n<30 hücreler sayıya dahildi | n≥100 filtresi |
| 3 | "üç dönemde aynı işaret"i kanıt saydım | Şans eseri %25 → FDR şart |
| 4 | FDR periyot başına ayrı yapıldı (m=590) | Havuzlanmış m=1.732 (doğrusu bu) |
| 5 | Sıfır simülasyonunda taban oranı sabit tuttum → null'da 74 "bulgu" | Taban her null'da yeniden hesaplandı → null'da 0 |
| 6 | "Teknik başına en iyi hücre" seçip BH — **geçersiz** | Bu bir seçim yanlılığı; terk edildi, blok permütasyon kullanıldı |
| 7 | n=835 barı 835 bağımsız gözlem saydım | Küme bazlı test (hisse/hafta) eklendi |

Hata 5 ve 6 özellikle tehlikeliydi: ikisi de **"gerçek sinyal yok"** ya da
**"37 bulgu var"** gibi birbirine zıt yanlış cevaplar üretiyordu. İkisi de
yakalanıp düzeltildi.

---

## Dosyalar

| Dosya | İçerik |
|---|---|
| `denetim_coklu_karsilastirma.json` | Tüm sayılar, makine okunur |
| `README.md` | Yöntem, kapsam, tablo sözlüğü |
| `Y1_bant_teknik_{1h,4h,1d}.csv` | Ham ölçüm (1.706–1.774 satır) |
| `K2_yon_simetrisi_*.csv` | Yön simetrisi bayrakları |
| `Y2/Y3/Y5/Y6_*.csv` | Diğer yöntem çıktıları |
| `../../features/DENETIM.md` | Veri denetimi (7 denetim) |

**Yeniden üretim:**
```
.venv/bin/python -m tools.measure_research --intervals 1h,4h,1d
.venv/bin/python -m tools.audit_multiple_testing --nulls 20
```

**Kurallar (bağlayıcı):** K1 1d'de 60-bar raporlanmaz · K2 yön simetrisi ·
K3 dönem XU100 · K4 unlabeled girmez · K5 n<30 yetersiz, n<100 ipucu.
