# Hedef uygunluk doğrulaması — feature matrisi hedefe yeter mi?

**Durum: altyapı doğrulaması. Hiçbir ölçüm sonucu değildir. Hiçbir kural test edilmedi.**

Bu belge, `research/features/` matrisinin Y1/Y2/Y3/Y5/Y6 yöntemlerini çalıştırmaya
**yeterli olup olmadığını** sayısal olarak denetler. Üretim: `tools/build_feature_matrix.py`.
Çalıştırma: aşağıdaki beş kontrol, BIST hisse grubunda, 100 hisse üzerinde.

---

## Özet karar

| Yöntem | Durum | Not |
|---|---|---|
| **Y1** bant × teknik | ✅ **Uygun** (1h/4h), ⚠️ sınırlı (1d) | 4h'de hücrelerin %83'ü n≥30 |
| **Y2** olay → indikatör profili | ✅ **Uygun** | olay n=1.308–3.449, doldurma %93-100 |
| **Y3** koşullu oluşum | ✅ **Uygun** | 1h'de 223.993 bar, tüm bantlar dolu |
| **Y5** profil karşılaştırma | ✅ **Uygun** | 43.754 etiketli bar (4h), 19.095 (1d) |
| **Y6** bağlam → teknik | ✅ **Uygun** | çapraz piyasa %92–96 dolu, rejim %100 |

**Sonuç: matris hedefe uygun. Tek ciddi kısıt 1d periyodu ve düşük-likidite teknikleri.**

---

## A) Y1 — Band × Teknik: hücre doluluk

5 RSI bandı × 15 teknik = **75 hücre**.

| Periyot | Boş hücre | n≥30 | n≥100 |
|---|---:|---:|---:|
| 1d | 2 | **57 (%76)** | 41 (%55) |
| **4h** | 2 | **62 (%83)** | 53 (%71) |
| **1h** | 1 | **69 (%92)** | 62 (%83) |

**En zayıf hücreler (n<10):**

| Hücre | n | Neden |
|---|---:|---|
| RSI 80-101 × three_crows | 1 | RSI 80+ ile üç karga mantıksal olarak neredeyse imkânsız |
| RSI 80-101 × double_top | 2 | aynı |
| RSI 0-30 × compress_break_up | 3 | RSI 0-30'da yukarı kırılım sıkışması beklenmez |
| RSI 70-80 × compress_break_down | 3 (4h) | |

**Yorum:** boş hücreler hata değil, **mantıksal çelişki**. "RSI 80+ iken üç karga" aramak,
"gece iken güneşli" aramak gibi. Bu hücreler ölçümde `ornek_yetersiz` olarak işaretlenmeli,
"sonuç yok" diye yorumlanmamalı.

**1d kullanımı:** 1d'de 75 hücrenin 18'i (n<30) ölçülemez. 1d tek başına Y1 için **yetersiz**;
4h ve 1h ile birlikte kullanılmalı.

---

## B) Y5 — Profil karşılaştırma: etiketli örnek

`fwd_excess_60` tanımlı bar sayısı (60 bar ileri getiri + benchmark):

| Periyot | Etiketli | Pozitif | Negatif |
|---|---:|---:|---:|
| 1d | 19.095 | 7.527 | 11.568 |
| **4h** | **43.754** | 18.171 | 25.583 |

İndikatör doluluğu (pozitif/negatif gruplarında):

| İndikatör | 1d (poz/neg) | 4h (poz/neg) |
|---|---|---|
| rsi | 7.112 / 10.583 | 17.691 / 24.663 |
| adx | 6.779 / 9.716 | 17.354 / 23.800 |
| rvol | — | — |
| hv_percentile | (daha az) | (daha az) |

**Yorum:** Y5 için örnek bol. 4h'de 43.754 bar, dağılım AUC hesaplamak için fazlasıyla yeterli.
Dikkat: negatif grup pozitiften **%41 daha büyük** — yani bu dönemde XU100'ü geçen hisse azınlıkta.
Bu bir yanlılık değil, dönemin gerçeği; ama raporlanmalı.

---

## C) Y2 — Olay → indikatör profili: olay sayıları

| Teknik | 1d n | 4h n | rsi dolu | adx dolu | rvol dolu | hv_pct dolu |
|---|---:|---:|---:|---:|---:|---:|
| t_engulf_bear | 1.721 | 2.779 | %95 | %90 | %93 | %69 |
| t_three_crows | 1.688 | 3.449 | %96 | %91 | %93 | %74 |
| t_compress_break_up | 1.435 | 2.397 | **%100** | %94 | %97 | %66 |
| t_double_top | 1.636 | 3.414 | **%100** | %96 | %98 | %72 |
| t_probe_reject_down | 1.308 | 2.265 | **%100** | %95 | %98 | %76 |

**Yorum:** Y2 için en sağlam yöntem. Her olayda indikatör profili neredeyse tam dolu.
`hv_percentile` daha düşük (%66-76) çünkü 250 bar geçmiş ister — beklenen davranış.

---

## D) Y3 — Koşullu oluşum: P(teknik | bant)

1h, 223.993 bar. Aynı bandın içinde tekniklerin oluşma sıklığı:

| RSI bandı | bar | doji | engulf_bull | engulf_bear | harami_bull | harami_bear | pin_upper |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0-30 | 18.658 | %12,24 | %3,21 | %6,84 | %10,47 | %4,30 | %8,00 |
| 30-50 | 96.628 | %13,04 | %7,14 | %7,46 | %11,11 | %8,56 | %9,06 |
| 50-70 | 92.632 | %12,37 | **%10,61** | %5,68 | %9,39 | **%12,42** | %9,33 |
| 70-80 | 12.141 | %11,68 | **%11,60** | %2,78 | %5,69 | %12,73 | %8,40 |
| 80-101 | 2.530 | %10,95 | %9,01 | **%0,87** | **%2,41** | %9,09 | %7,31 |

**Bu tablo tek başına kullanılabilir bir referanstır.** Örnek:
"RSI 70-80'de engulf_bull normalde %11,60 görülür; RSI 0-30'da %3,21." Yani
**bir teknik sinyalin "normal mi anormal mi" olduğu ölçülebilir.** Y3 hedefe uygun.

Dikkat: sıklık ile **kazanç** aynı şey değil. Y3 yalnız "oluşum" ölçer.

---

## E) Y6 — Bağlam: çapraz piyasa doluluğu

| Kolon | 1d | 4h |
|---|---:|---:|
| bm_xu100_ret20 | %92,0 | %96,0 |
| bm_usdtry_ret20 | %91,6 | %96,0 |
| bm_xauusd_ret20 | %91,6 | %96,0 |
| bm_brent_ret20 | %91,6 | %96,0 |
| regime_trend | %100 | %100 |
| regime_vol | %100 | %100 |

**Yorum:** Y6 tam uygun. Eksik %4-8, serilerin başlangıç kısmı (pencere ısınması).
As-of birleştirme doğrulandı: ileri veri kullanılmıyor.

---

## F) Hacim kapsamı

| Grup | Hacimli | Hacimsiz (data_unsuitable) |
|---|---:|---:|
| bist_equities | **400** | 0 |
| metals | 20 | 0 |
| energy | 8 | 0 |
| global_indices | 13 | 11 |
| bist_indices | 4 | 36 |
| fx | 0 | 8 |

**Yorum:** Hacim kullanılan her ölçümde **BIST hisse tarafı tamamen kullanılabilir**
(100 hisse × 4 periyot = 400 seri). Kayıp endeks/FX tarafında ve beklendiği gibi.
`volume_available=0` olan seriler ölçümden otomatik dışlanmalı.

---

## G) Tespit edilen sorunlar ve kararı

### S1 — `hv_percentile` düşük dolu (%66-76 gains)
- **Neden:** 250 bar geçmiş + yüzdelik ister.
- **Karar:** Kabul. Y5/Y2'de bu kolon için n daha küçük raporlanacak.

### S2 — 1d'de 18 hücre n<30
- **Neden:** 1d'de 100 hissede ~25.095 bar; bant × teknik kesişimi hızla küçülür.
- **Karar:** 1d tek başına Y1 için kullanılmaz. **4h ve 1h birincil**; 1d yalnız
  karşılaştırma olarak raporlanır.

### S3 — Boş hücreler mantıksal çelişki
- **Karar:** `ornek_yetersiz` etiketi, "sonuç yok" değil. Boş hücre **sonuç değildir**.

### S4 — Negatif grup pozitiften %41 büyük
- **Neden:** Dönemde XU100'ü geçen hisse azınlıkta.
- **Karar:** Yön simetrisi zorunlu kontrolde raporlanır; bu bir bulgu değil, dönem gerçeği.

### S5 — 27 teknikten 15'i Y1'de kullanıldı
- **Neden:** `t_inside`, `t_outside`, `t_reclaim_*`, `t_star_*`, `t_bull/bear_continuation`,
  `t_long_bull/bear`, `t_marubozu_*` da matriste var.
- **Karar:** Y1'de hepsi kullanılabilir; bu doğrulamada ilk 15'i örneklendi.

---

## H) Doğrulanan kolon envanteri (hedefe göre)

| Yöntem | Gerekli kolonlar | Durum |
|---|---|---|
| Y1 | 9 indikatör + 27 `t_*` | ✅ 36/36 mevcut |
| Y2 | 27 `t_*` + 12 indikatör | ✅ tam |
| Y3 | 9 bant indikatörü + 27 `t_*` | ✅ tam |
| Y5 | 12 indikatör + `fwd_excess_*` | ✅ tam |
| Y6 | `regime_*`, `bm_*`, `t_*` | ✅ tam |
| — | `fwd_*` **feature değil, etiket** | ✅ test ile korunuyor |

---

## Sonuç

**Matris hedefe uygun.** Beş yöntemin beşi de çalıştırılabilir durumda. Üç kısıt bilinerek
raporlanmalı:

1. **1d** Y1 için zayıf → 4h/1h birincil
2. **düşük-likidite teknikleri** (three_crows, double_top) aşırı uç bantlarda çelişkili → boş hücre
3. **hv_percentile** 250 bar ısınma ister → n daha küçük

Hiçbir ölçüm sonucu bu belgede ilan edilmedi. Ölçümler ayrı dizinde yapılacak.
