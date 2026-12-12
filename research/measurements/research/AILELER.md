# BİLGİ AİLELERİ

İndikatörleri ölçtükleri şeye göre grupladık: hangi bilgi türü hangi
taktiği açıklıyor?

| Aile | İndikatörler |
|---|---|
| **Volatilite** | `atr_pct`, `bb_width`, `bb_width_percentile`, `hv_percentile` |
| **Hacim** | `rvol` |
| **Trend gücü** | `adx`, `plus_di`, `minus_di`, `supertrend_dir`, `reg_slope_atr` |
| **Momentum** | `rsi`, `stoch_k`, `macd_hist` |
| **Konum** | `bb_pos`, `dist_ma50`, `dist_fib382_atr`, `dist_fib618_atr` |

## 1. Aileler arasında fark var mı?

| Aile | Hücre | FDR geçen | Oran | Ortalama \|delta\| | En büyük |
|---|---:|---:|---:|---:|---:|
| Volatilite | 2,035 | 24 | %1.2 | 4.15 pp | 26.77 pp |
| Konum | 1,952 | 18 | %0.9 | 4.25 pp | 23.17 pp |
| Momentum | 1,411 | 17 | %1.2 | 4.25 pp | 24.54 pp |
| Trend gücü | 2,008 | 17 | %0.8 | 4.37 pp | 28.01 pp |
| Hacim | 498 | 3 | %0.6 | 4.28 pp | 22.52 pp |

**Ortalama etki büyüklükleri neredeyse aynı** (fark 0.22 pp).
Yani "hangi aile daha güçlü" sorusunun cevabı: **hiçbiri belirgin değil**.
Fark ailede değil, ailenin **belirli bir bandında**.

## 2. Ama teknik bazında büyük fark var

Ortalama \|delta\| (pp) — yüksek = o aile o tekniği çok etkiliyor

| Teknik | Hacim | Konum | Momentum | Trend gücü | Volatilite |
|---|---:|---:|---:|---:|---:|
| 3 kırmızı mum | **5.8** | 5.0 | 5.0 | 5.2 | 4.5 |
| 3 yeşil mum | 4.4 | 4.5 | **5.1** | 4.9 | 4.9 |
| Sıkışma kırılım ↓ | **4.7** | 3.9 | 4.7 | 4.1 | 4.6 |
| Sıkışma kırılım ↑ | 5.8 | **5.9** | 5.2 | 5.7 | 5.3 |
| Doji | 2.9 | 3.7 | **3.8** | 3.7 | 3.1 |
| İkili dip | 2.9 | **3.3** | 2.7 | 3.0 | 2.8 |
| İkili tepe | 3.6 | 3.6 | 3.0 | 3.6 | **4.1** |
| Yutan ayı | 3.8 | 3.7 | 4.2 | **4.4** | 3.8 |
| Yutan boğa | 3.5 | **4.2** | 3.8 | 4.0 | 3.1 |
| Ayı harami | 3.0 | **3.4** | 3.1 | 3.3 | 3.3 |
| Boğa harami | 3.4 | 3.0 | 3.6 | **3.6** | 3.2 |
| İç bar | **4.6** | 3.4 | 3.7 | 3.7 | 3.6 |
| Uzun kırmızı | 3.3 | 3.4 | **3.6** | 3.5 | 3.2 |
| Uzun yeşil | 4.8 | 5.8 | **6.4** | 5.8 | 5.8 |
| Ayı marubozu | 4.8 | **5.4** | 5.2 | 4.9 | 4.8 |
| Boğa marubozu | 7.4 | 10.2 | **10.5** | 9.8 | 9.4 |
| Dış bar | **3.5** | 2.9 | 3.0 | 3.0 | 3.4 |
| Çekiç | **5.2** | 4.9 | 4.9 | 4.6 | 4.7 |
| Kayan yıldız | 3.5 | 3.2 | **3.9** | 3.6 | 3.5 |
| Alt sonda reddi | 4.7 | 4.3 | 4.8 | **5.4** | 4.0 |
| Üst sonda reddi | **6.9** | 5.6 | 5.5 | 6.1 | 6.5 |
| Geri alım ↓ | 3.2 | 3.3 | **3.8** | 3.7 | 3.2 |
| Geri alım ↑ | **3.2** | 3.0 | 2.5 | 2.9 | 2.2 |
| Akşam yıldızı | **4.2** | 3.9 | 4.0 | 3.7 | 4.2 |
| Sabah yıldızı | 4.1 | **5.1** | 3.8 | 3.6 | 3.7 |
| Üç siyah karga | **5.7** | 4.6 | 4.2 | 5.2 | 4.5 |
| Üç beyaz asker | 4.7 | 5.5 | 5.0 | **6.1** | 5.7 |

**Okunuş:** `Boğa marubozu` her ailede en yüksek etkiyi gösteriyor
(7,4–10,5 pp). `Doji`, `ikili tepe/dip`, `dış bar` ise her ailede zayıf
(< 4 pp). Yani etki **tekniğin kendisinden** geliyor, indikatörden değil.

## 3. Hangi aile hangi tekniği FDR'den geçiriyor?

| Teknik | Volatilite | Hacim | Trend gücü | Momentum | Konum | Toplam |
|---|---:|---:|---:|---:|---:|---:|
| 3 kırmızı mum | 7 | 1 | 8 | 9 | 8 | **33** |
| Boğa marubozu | 3 | 1 | 3 | 1 | 3 | **11** |
| Sıkışma kırılım ↓ | 3 | 0 | 2 | 0 | 1 | **6** |
| Uzun yeşil | 3 | 0 | 1 | 0 | 2 | **6** |
| Doji | 2 | 0 | 1 | 2 | 1 | **6** |
| İç bar | 2 | 1 | 1 | 1 | 0 | **5** |
| Sıkışma kırılım ↑ | 1 | 0 | 1 | 0 | 1 | **3** |
| Çekiç | 0 | 0 | 0 | 1 | 2 | **3** |
| Üst sonda reddi | 2 | 0 | 0 | 1 | 0 | **3** |
| Akşam yıldızı | 0 | 0 | 0 | 1 | 0 | **1** |
| 3 yeşil mum | 0 | 0 | 0 | 1 | 0 | **1** |
| Üç siyah karga | 1 | 0 | 0 | 0 | 0 | **1** |

**Hiçbir ailede FDR'yi geçemeyen 15 teknik:** Ayı harami, Boğa harami, Yutan ayı, İkili tepe, İkili dip, Yutan boğa, Ayı marubozu, Kayan yıldız, Dış bar, Uzun kırmızı, Alt sonda reddi, Geri alım ↑, Geri alım ↓, Sabah yıldızı, Üç beyaz asker.

## 4. Bağlam aileleri — aynı teknik, farklı ortamda

Bağlam (trend rejimi, volatilite rejimi, MA konumu, XU100 konumu) değişince
aynı tekniğin etkisi **işaret değiştiriyor**.

### 1h

**Trend rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| düşüş | Boğa marubozu -10.0 · Üst sonda reddi +5.6 · Doji -4.2 |
| yatay | Boğa marubozu -8.0 · Sabah yıldızı +5.3 · Uzun yeşil -4.9 |
| yükseliş | Alt sonda reddi +8.1 · Boğa marubozu -4.8 · 3 kırmızı mum -4.6 |

**Volatilite rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| düşük vol | Boğa marubozu -12.2 · Sabah yıldızı +5.5 · Üst sonda reddi +4.7 |
| normal vol | Akşam yıldızı +4.9 · Boğa marubozu -4.4 · Uzun yeşil -4.4 |
| yüksek vol | Boğa marubozu -9.6 · Üst sonda reddi +4.8 · Üç siyah karga +4.3 |

**MA rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| MA altı | Boğa marubozu -11.8 · Üst sonda reddi +7.8 · Sıkışma kırılım ↑ -5.4 |
| MA civarı | Boğa marubozu -5.6 · Üç beyaz asker +4.6 · Ayı marubozu -3.9 |
| MA üstü | Boğa marubozu -8.6 · 3 kırmızı mum -5.6 · Dış bar +4.3 |

**XU100 konumu**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| XU100 MA civarı | Boğa marubozu -7.1 · Sabah yıldızı +5.1 · Üç beyaz asker +5.0 |
| XU100 MA altı | Üst sonda reddi +5.5 · Boğa marubozu -4.2 · Çekiç +3.1 |
| XU100 MA üstü | Kayan yıldız +6.9 · Üst sonda reddi -5.1 · Uzun yeşil -3.7 |

### 4h

**Trend rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| düşüş | Üst sonda reddi +9.1 · Alt sonda reddi +6.3 · İkili dip +5.6 |
| yatay | Sıkışma kırılım ↑ +8.6 · 3 yeşil mum +8.3 · Yutan boğa -6.9 |
| yükseliş | Geri alım ↓ -10.0 · Sıkışma kırılım ↑ +7.3 · Üst sonda reddi +6.9 |

**Volatilite rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| düşük vol | Üç siyah karga -7.7 · Sıkışma kırılım ↑ +7.5 · İkili tepe -6.2 |
| normal vol | 3 yeşil mum +9.4 · Sıkışma kırılım ↑ +8.2 · Ayı harami +5.5 |
| yüksek vol | Üst sonda reddi +14.8 · Sıkışma kırılım ↑ +8.0 · Çekiç -6.6 |

**MA rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| MA altı | Yutan ayı +7.0 · Akşam yıldızı +5.7 · Alt sonda reddi +4.4 |
| MA civarı | Uzun yeşil +12.1 · Üst sonda reddi +5.7 · Yutan ayı -4.4 |
| MA üstü | Geri alım ↓ -8.4 · Sıkışma kırılım ↑ +7.3 · Üç beyaz asker +5.6 |

**XU100 konumu**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| XU100 MA civarı | Alt sonda reddi +10.3 · Sıkışma kırılım ↑ +9.1 · Üç beyaz asker +7.9 |
| XU100 MA altı | Yutan boğa -5.0 · 3 yeşil mum +5.0 · Üç siyah karga +3.8 |
| XU100 MA üstü | Sıkışma kırılım ↓ -4.3 · Sıkışma kırılım ↑ +4.0 · Çekiç -2.4 |

### 1d

**Trend rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| düşüş | Uzun kırmızı -5.2 · Yutan ayı +4.7 · Üç siyah karga -4.2 |
| yükseliş | İç bar +8.8 · Boğa harami +8.4 · Kayan yıldız -6.2 |

**Volatilite rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| düşük vol | Dış bar -7.0 · Üst sonda reddi +6.9 · Uzun kırmızı -6.2 |
| normal vol | Dış bar +8.8 · Geri alım ↓ +8.3 · Uzun kırmızı +6.5 |
| yüksek vol | 3 kırmızı mum -12.7 · İç bar +8.2 · Boğa harami +6.7 |

**MA rejimi**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| MA altı | Ayı marubozu -8.2 · Üç siyah karga -7.4 · Uzun kırmızı -5.4 |
| MA civarı | İç bar +8.6 · Geri alım ↓ +5.3 · Boğa harami +2.8 |
| MA üstü | Sıkışma kırılım ↑ +10.0 · İç bar +5.5 · Ayı harami +4.5 |

**XU100 konumu**

| Ortam | En güçlü 3 teknik (lift) |
|---|---|
| XU100 MA civarı | Kayan yıldız -7.3 · İç bar +6.4 · Yutan ayı +5.2 |
| XU100 MA altı | 3 kırmızı mum -7.2 |
| XU100 MA üstü | Üst sonda reddi +12.4 · Boğa harami +8.6 · 3 kırmızı mum -7.7 |

### Bağlam etkisi: işaret dönen teknikler

| Teknik | Bağlam | En iyi ortam | En kötü ortam | Fark |
|---|---|---:|---:|---:|
| Üst sonda reddi | XU100 konumu | +12.4 pp | -5.1 pp | 17.5 pp |
| Uzun yeşil | MA rejimi | +12.1 pp | -3.8 pp | 15.9 pp |
| Alt sonda reddi | XU100 konumu | +10.3 pp | -3.2 pp | 13.5 pp |
| Sıkışma kırılım ↑ | MA rejimi | +10.0 pp | -5.4 pp | 15.4 pp |
| Sıkışma kırılım ↑ | XU100 konumu | +9.1 pp | -2.2 pp | 11.3 pp |
| Dış bar | Volatilite rejimi | +8.8 pp | -7.0 pp | 15.8 pp |
| Sıkışma kırılım ↑ | Trend rejimi | +8.6 pp | -2.8 pp | 11.4 pp |
| İç bar | MA rejimi | +8.6 pp | -3.1 pp | 11.7 pp |
| Boğa harami | Trend rejimi | +8.4 pp | -3.5 pp | 11.9 pp |
| 3 yeşil mum | Trend rejimi | +8.3 pp | -2.2 pp | 10.5 pp |
| Geri alım ↓ | Volatilite rejimi | +8.3 pp | -4.0 pp | 12.3 pp |
| Sıkışma kırılım ↑ | Volatilite rejimi | +8.2 pp | -2.3 pp | 10.5 pp |

**12 teknik/bağlam çiftinde etki +2 pp ile −2 pp arasında gidip geliyor.**
Yani "bu teknik işe yarıyor" demek için **hangi ortamda** olduğunu da
söylemek gerekiyor.

## 5. Özet

1. **Aileler arasında fark yok** — volatilite, hacim, trend, momentum, konum
   hepsi ortalama ~4,2 pp etki gösteriyor.
2. **Fark teknikte** — boğa marubozu 7–10 pp (her ailede güçlü), doji ve
   ikili tepe/dip < 4 pp (her ailede zayıf).
3. **8 teknik hiçbir ailede FDR'yi geçemiyor** — bunlar bilgi taşımıyor.
4. **Bağlam etkisi en güçlü kaldıraç** — aynı teknik bir ortamda +10 pp,
   başka ortamda −10 pp olabiliyor.

**Pratik sonuç:** "hangi indikatör ailesi daha iyi" diye aramak yerine,
"hangi teknik + hangi ortam" kombinasyonuna bakmak gerekiyor. Veri bunu
söylüyor: aile ortalaması düz, teknik × bağlam kesişimi hareketli.
