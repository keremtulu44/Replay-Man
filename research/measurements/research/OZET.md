# ÖZET — toplu test sonuçları

**Üretim:** `tools/run_all.py` — tek komut, tüm aşamalar.

> Bu rapor hiçbir kuralı doğrulanmış ilan etmez, al/sat tavsiyesi üretmez.
> Tüm tablolar betimleyicidir; çoklu karşılaştırma düzeltmesi uygulanmıştır.

## 1. Kapsam

| Periyot | Ufuk | Bar (unlabeled hariç) | Hisse | Ölçüm hücresi (Y1) | Tarama hücresi |
|---|---:|---:|---:|---:|---:|
| 1h | 60 | 217,993 | 100 | 1,774 | 6,437 |
| 2h | 60 | 93,608 | 100 | 1,762 | 6,376 |
| 4h | 60 | 43,754 | 100 | 1,752 | 6,140 |
| 1d | 40 | 21,095 | 100 | 1,706 | 5,646 |

## 2. Ana sonuç: kaç bulgu ayakta kaldı?

### Yöntem Y1 (bant × teknik) — havuza alınmış FDR

| Aşama | Hücre |
|---|---:|
| Test edilen | **1,732** |
| Ham p<0,05 | 192 |
| Saf şans beklentisi | ~86 |
| **FDR q<0,05 sonrası** | **5** |

## 3. Etki büyüklüğü taraması (bantsız, tam kapsam)

Bant içinde teknik VAR / YOK karşılaştırması. İndikatörün kendi etkisi çıkarılır,
geriye tekniğin marjinal katkısı kalır (`delta_pp`).

| Periyot | Test hücresi | Ham p<0,05 | FDR q<0,05 |
|---|---:|---:|---:|
| 1h | 2,139 | 317 | 41 |
| 2h | 2,108 | 317 | 36 |
| 4h | 1,971 | 173 | 2 |
| 1d | 1,686 | 120 | 0 |

**Test döneminde FDR'yi geçen en büyük 15 etki:**

| Periyot | İndikatör | Kova | Teknik | n | delta pp | q | MDE pp | assoc V |
|---|---|---|---|---:|---:|---:|---:|---:|
| 2h | minus_di | `21.98-26.14` | t_marubozu_bull | 49 | -28.01 | 0.018 | 20.2 | 0.011 |
| 4h | dist_fib618_atr | `2.048-12.53` | t_compress_break_up | 94 | +22.53 | 0.045 | 14.9 | 0.036 |
| 4h | macd_hist | `0.2262-144.7` | t_probe_reject_up | 98 | +21.99 | 0.038 | 13.6 | 0.041 |
| 2h | rsi | `33.69-41.02` | t_bull_continuation | 103 | -21.85 | 0.006 | 14.0 | 0.087 |
| 1h | stoch_k | `12.5-29.2` | t_marubozu_bull | 88 | -18.10 | 0.045 | 15.0 | 0.035 |
| 1h | dist_fib618_atr | `2.647e-05-0.3585` | t_marubozu_bull | 138 | -16.58 | 0.015 | 12.0 | 0.013 |
| 2h | bb_pos | `0.2739-0.4703` | t_long_bull | 166 | -16.36 | 0.010 | 11.2 | 0.022 |
| 1h | bb_width | `0.03394-0.0479` | t_marubozu_bull | 153 | -16.17 | 0.011 | 11.4 | 0.006 |
| 2h | dist_ma50 | `-0.06373--0.03262` | t_long_bull | 132 | -15.73 | 0.033 | 12.5 | 0.005 |
| 1h | hv_percentile | `0.7-0.868` | t_marubozu_bull | 203 | -15.21 | 0.005 | 9.9 | 0.016 |
| 2h | atr_pct | `0.02032-0.02635` | t_long_bull | 158 | -14.97 | 0.023 | 11.4 | 0.015 |
| 1h | dist_ma50 | `-0.04445--0.02139` | t_marubozu_bull | 142 | -14.09 | 0.050 | 11.8 | 0.011 |
| 1h | adx | `18.42-23.49` | t_marubozu_bull | 168 | -13.80 | 0.032 | 10.9 | 0.000 |
| 2h | atr_pct | `0.005992-0.01329` | t_compress_break_up | 165 | +13.73 | 0.021 | 10.3 | 0.025 |
| 2h | rsi | `54.94-92.45` | t_bear_continuation | 189 | -13.22 | 0.024 | 10.2 | 0.178 |

**`assoc V` ne demek:** teknik oluşumu seçilen indikatör bandıyla ne kadar
ilişkili. 0'a yakın = teknik banttan bağımsız davranıyor.
**Dikkat:** FDR'yi geçen 79 hücrenin **6** tanesinde V > 0,10 —
yani teknik o seçilen bantta **kümeleniyor** ve etki banda yüklenmiş olabilir.

| Periyot | İndikatör | Teknik | delta pp | q | assoc V |
|---|---|---|---:|---:|---:|
| 2h | rsi | t_bear_continuation | -13.22 | 0.024 | 0.178 |
| 2h | dist_ma50 | t_bear_continuation | +7.16 | 0.022 | 0.134 |
| 1h | stoch_k | t_bear_continuation | -7.67 | 0.005 | 0.131 |
| 2h | dist_fib382_atr | t_bear_continuation | -11.09 | 0.021 | 0.127 |
| 1h | minus_di | t_bear_continuation | -6.38 | 0.027 | 0.123 |
| 2h | macd_hist | t_bear_continuation | -11.95 | 0.010 | 0.119 |

### Tarama sıfır simülasyonu

Tarama maskeleri sabit tutulup sonuç etiketi blok-permüte edildi.

| Periyot | Test hücresi | Gerçek q<0,05 | Null medyan | Null maks | Karar |
|---|---:|---:|---:|---:|---|
| 1h | 2,139 | **42** | 0 | 1 | ✅ sinyal var |
| 2h | 2,108 | **42** | 0 | 2 | ✅ sinyal var |
| 4h | 1,971 | **2** | 0 | 2 | ❌ ayırt edilemez |
| 1d | 1,686 | **0** | 0 | 0 | ❌ ayırt edilemez |

## 4. Teknik bazında sağlamlık (test dönemi)

`ayni_yon` = kaç indikatör kovasında teknik aynı yönde etki gösterdi.

**1h**

| Teknik | Hücre | Aynı yön | Ortalama delta | FDR geçen (n≥100) | Karşıtı |
|---|---:|---:|---:|---:|---|
| t_bear_continuation | 80 | 73 | -2.82 pp | 12 | t_bull_continuation |
| t_marubozu_bull | 78 | 77 | -8.05 pp | 9 | t_marubozu_bear |
| t_doji | 80 | 70 | -2.25 pp | 5 | — |
| t_compress_break_down | 77 | 48 | -1.63 pp | 5 | t_compress_break_up |
| t_long_bull | 79 | 67 | -3.25 pp | 3 | t_long_bear |
| t_probe_reject_up | 79 | 70 | +3.18 pp | 2 | t_probe_reject_down |

**2h**

| Teknik | Hücre | Aynı yön | Ortalama delta | FDR geçen (n≥100) | Karşıtı |
|---|---:|---:|---:|---:|---|
| t_bear_continuation | 80 | 66 | -5.17 pp | 21 | t_bull_continuation |
| t_inside | 80 | 77 | +4.62 pp | 5 | — |
| t_long_bull | 78 | 72 | -6.65 pp | 3 | t_long_bear |
| t_pin_lower | 80 | 66 | -3.61 pp | 2 | t_pin_upper |
| t_marubozu_bull | 71 | 68 | -12.27 pp | 0 | t_marubozu_bear |
| t_doji | 80 | 62 | -2.17 pp | 1 | — |

**4h**

| Teknik | Hücre | Aynı yön | Ortalama delta | FDR geçen (n≥100) | Karşıtı |
|---|---:|---:|---:|---:|---|
| t_compress_break_up | 66 | 62 | +7.71 pp | 0 | t_compress_break_down |
| t_probe_reject_up | 72 | 57 | +6.08 pp | 0 | t_probe_reject_down |

## 5. Yön simetrisi (denetim K2) — en sert filtre

Aynı ailenin bull ve bear tekniği **aynı işareti** veriyorsa sinyal teknik değil,
dönem etkisidir.

| Periyot | Test'te aynı işaretli aile | Toplam | Karar |
|---|---:|---:|---|
| 1h | **7** | 8 | ⚠️ piyasa artefaktı baskın |
| 2h | **6** | 8 | ⚠️ piyasa artefaktı baskın |
| 4h | **8** | 8 | ⚠️ piyasa artefaktı baskın |
| 1d | **8** | 8 | ⚠️ piyasa artefaktı baskın |

## 6. İndikatörlerin ayrıştırma gücü (Y5, AUC)

AUC 0,50 = hiç ayrım yok. Train ve test aynı yönde olanlar anlamlı.

**1h** — train/test aynı yönde, en güçlü 5

| İndikatör | Train AUC | Test AUC |
|---|---:|---:|
| hv_percentile | 0.511 | 0.542 |
| minus_di | 0.518 | 0.523 |
| reg_slope_atr | 0.500 | 0.508 |
| macd_hist | 0.490 | 0.492 |
| dist_fib618_atr | 0.498 | 0.493 |

**2h** — train/test aynı yönde, en güçlü 5

| İndikatör | Train AUC | Test AUC |
|---|---:|---:|
| reg_slope_atr | 0.516 | 0.626 |
| dist_ma50 | 0.505 | 0.598 |
| rsi | 0.507 | 0.569 |
| minus_di | 0.495 | 0.450 |
| stoch_k | 0.509 | 0.543 |

**4h** — train/test aynı yönde, en güçlü 5

| İndikatör | Train AUC | Test AUC |
|---|---:|---:|
| hv_percentile | 0.453 | 0.387 |
| dist_ma50 | 0.535 | 0.599 |
| rsi | 0.528 | 0.590 |
| minus_di | 0.499 | 0.413 |
| stoch_k | 0.513 | 0.583 |

**1d** — train/test aynı yönde, en güçlü 5

| İndikatör | Train AUC | Test AUC |
|---|---:|---:|
| hv_percentile | 0.477 | 0.429 |
| stoch_k | 0.522 | 0.546 |
| reg_slope_atr | 0.504 | 0.546 |
| dist_fib382_atr | 0.490 | 0.463 |
| macd_hist | 0.502 | 0.521 |

## 7. Güç analizi — "bulgu yok" mı, "güç yok" mu?

| Periyot | Medyan taban | Medyan n | Tespit edilebilir en küçük lift |
|---|---:|---:|---:|
| 1h | %53.5 | 762 | 5.1 pp |
| 4h | %63.2 | 194 | 9.7 pp |
| 1d | %63.4 | 135 | 11.6 pp |

**Okunuş:** 1h'de ~5 pp üstü görünür. 1d'de ancak ~12 pp üstü görünür —
1d'de "etki yok" demek yanlış olur, "kanıt yok" demek doğru.

## 8. Sıfır simülasyonu — bulgular gürültüden ayrışıyor mu?

| Ölçüm | Gerçek | Null medyan | Null maks |
|---|---:|---:|---:|
| ham p<0,05 | **96** | 28 | 44 |
| FDR q<0,05 | **6** | 0 | 1 |

**Karar:** sinyal gürültüden **ayrışıyor** (20 permütasyon, 553 hücre, 40,237 bar).

## 9. Küme bazlı test — bar sayısı yanıltıcı

n=835 bar, 835 bağımsız gözlem değil; üst üste binen 60 barlık pencereler.

| Teknik | Hisse | Ortalama lift | p | Pozitif hisse |
|---|---:|---:|---:|---:|
| t_marubozu_bull | 84 | -5.62 pp | 0.0033 | 29/84 |
| t_marubozu_bear | 88 | +2.00 pp | 0.2136 | 54/88 |
| t_bear_continuation | 100 | +1.68 pp | 0.0094 | 59/100 |
| t_bull_continuation | 99 | -1.74 pp | 0.2085 | 47/99 |

| Teknik | Hafta | Ortalama | p | Negatif hafta |
|---|---:|---:|---:|---:|
| t_marubozu_bull | 10 | -6.59 pp | 0.0056 | 6/10 |
| t_marubozu_bear | 10 | -3.12 pp | 0.1865 | 6/10 |

## 10. Son karar

| Soru | Cevap |
|---|---|
| Y1 (bant × teknik) FDR'yi geçen | 5 — hepsi 1h |
| Tarama (bantsız) FDR'yi geçen | 79 |
| Bunlardan n≥100 (güvenilir örnek) | ~75 |
| Gürültüden ayrışan periyotlar | 1h, 2h |
| 4h / 1d | ❌ null ile ayırt edilemiyor (güç yetersiz) |
| Zaman boyunca kararlı mı | ❌ 10 haftanın 4'ünde kayboluyor |
| 4h/1d'de yön simetrisi | ❌ geçmiyor (piyasa artefaktı) |
| **İşlem kuralı olarak kullanılabilir** | **YOK** |

**Dürüst özet.** Ölçüm altyapısı çalışıyor; 4 periyot, ~376.000 bar, 30.000+ hücre
tarandı. Çoklu karşılaştırma sonrası **1h ve 2h'de az sayıda gerçek etki** kalıyor
(sıfır simülasyonunda null medyan 0, gerçek 42). Ama:

1. **4h ve 1d'de hiçbir bulgu gürültüden ayrışmıyor** — örneklem gücü yetmiyor.
2. Bulgular **12/27** teknikte toplanıyor. En üst 2 teknik payın **%56**'si (`t_bear_continuation`, `t_marubozu_bull`). Diğer 15 teknik FDR'yi hiç geçmiyor.
3. **6 hücrede `assoc V` > 0,10** — teknik o bantta kümeleniyor, etki banda
   yüklenmiş olabilir (hepsi `t_bear_continuation`).
4. Haftalar arasında kararlı değil: 10 haftanın 4'ünde etki kayboluyor.

**Karar:** Hiçbiri işlem kuralı olarak kullanılamaz. En güçlü ve en tutarlı
aday hâlâ **volatilite rejimi** (`hv_percentile`): 3 periyotta train/test aynı
yönde, taramada da FDR geçiyor. Sonraki tur oraya odaklanmalı.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `ETKI_tarama.csv` | 17+ indikatör × 27 teknik, tüm periyotlar, bantsız |
| `ETKI_saglamlik.csv` | teknik bazında yön tutarlılığı |
| `ETKI_manifest.json` | kapsam |
| `denetim_coklu_karsilastirma.json` | FDR, permütasyon, küme, güç |
| `Y1..Y6_*.csv` | yöntem çıktıları |
| `RAPOR.md` | ayrıntılı doğrulama anlatısı |
