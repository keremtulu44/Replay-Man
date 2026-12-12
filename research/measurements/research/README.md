# Araştırma ölçümleri — Y1, Y2, Y3, Y5, Y6

**Durum: ilk ölçüm turu tamamlandı. Hiçbir kural doğrulanmış ilan edilmedi.
Hiçbir al/sat sinyali üretilmedi. Tablolar betimleyicidir.**

Girdi: `research/features/` (558.121 bar, 4 periyot, 155 kolon).
Üretici: `tools/measure_research.py` — denetim kuralları K1–K5 kodun içinde uygulanır.
Denetim: [`../../features/DENETIM.md`](../../features/DENETIM.md).

---

## Kapsam

| Periyot | Bar (unlabeled hariç) | Ufuk | train XU100 | test XU100 |
|---|---:|---:|---:|---:|
| 1h | 223.993 | 60 | +%1,40 | −%2,75 |
| 4h | 46.054 | 60 | +%6,10 | −%13,97 |
| 1d | 22.195 | 40 | +%7,69 | −%16,69 |

**Not:** 1d'de 60 bar ufku raporlanmadı (denetim K1) — test döneminin tamamını yiyordu.

---

## K2 — Yön simetrisi: en önemli bulgu

**Test döneminde 8 teknik ailesinin 8'i de "bull" ve "bear" için AYNI işaretli.**

| Periyot | Aynı işaretli aile / toplam |
|---|---:|
| 1h | **7 / 8** |
| 4h | **8 / 8** |
| 1d | **8 / 8** |

**Anlamı:** Engulfing, harami, pin, üç asker/karga, yıldız, marubozu — hepsi aynı yönde
"pozitif". Bull bear'ı, bear bull'u ayrıştırmıyor. Bu, tekniğin bilgi taşımadığının
doğrudan kanıtı; fark dönemin piyasa yönünden geliyor.

`K2_yon_simetrisi_<periyot>.csv` — her satır `piyasa_artefakti_riski` etiketli.

---

## Y5 — Profil karşılaştırma: AUC ile en güçlü sinyaller

AUC 0,50 = ayrım yok. Test dönemi.

### 4h (en zengin örnek: 4.532 pozitif / 2.853 negatif)

| İndikatör | AUC | Medyan (poz) | Medyan (neg) | Train AUC | Yön |
|---|---:|---:|---:|---:|---|
| **hv_percentile** | **0,387** | 0,460 | 0,676 | 0,453 | ✅ aynı |
| **dist_ma50** | **0,599** | −0,008 | −0,030 | 0,536 | ✅ aynı |
| **rsi** | **0,590** | 48,6 | 44,2 | 0,528 | ✅ aynı |
| **stoch_k** | 0,583 | 47,4 | 35,4 | 0,513 | ✅ aynı |
| bb_pos | 0,569 | 0,470 | 0,357 | 0,506 | ✅ aynı |
| minus_di | 0,413 | 22,7 | 25,2 | 0,499 | ✅ aynı |
| atr_pct | 0,298 | 0,0225 | 0,0295 | — | — |

### 1d (2.102 / 1.298)

| İndikatör | AUC | Train AUC | Yön |
|---|---:|---:|---|
| hv_percentile | 0,429 | 0,477 | ✅ aynı |
| stoch_k | 0,547 | 0,522 | ✅ aynı |
| reg_slope_atr | 0,546 | 0,504 | ✅ aynı |

### Okunuş

**`hv_percentile` (geçmiş volatilite yüzdeliği) en güçlü ayrıştırıcı** — her iki periyotta
da train ve test aynı yönde, test AUC 0,387 / 0,429. Yorum: **düşük volatilite rejiminde**
sonuç daha sık pozitif (medyan hv_pct pozitif grupta 0,46, negatif grupta 0,68).

`atr_pct` ters yönde çok güçlü (0,298) ama **train/test uyumu raporlanmadı** — tek başına
güvenilmez, ilk sırada doğrulanması gereken aday.

**Uyarı:** AUC 0,60 bile "zayıf" sınırdadır. Hiçbiri 0,65'i geçmiyor. Yani hiçbir indikatör
tek başına güçlü sinyal değil; sıralama bilgisi veriyor, karar bilgisi vermiyor.

---

## Y1 — Band × teknik: marjinal katkı

Toplam **1.496 test edilebilir hücre** (3 periyot × 6 indikatör × 5 bant × 27 teknik).

| Ölçüm | Değer |
|---|---:|
| Üç dönemde aynı işaretli hücre | **543 (%36,3)** |
| Saf şans eseri beklenen (p=0,25) | **374 (%25)** |
| Fazlalık | +169 hücre (%45 görece) |

**Kritik denetim:** 543 hücrenin 169'u şansın üstünde. Ama bu **çoklu karşılaştırma**
problemidir: 1.496 test yapıldığında %36 kararlılık **beklenen** bir sonuçtur.
**"Üç dönemde tutarlı" tek başına kanıt sayılmaz.**

En yüksek ortalama lift (yine de ihtiyatla):

| Periyot | İndikatör | Bant | Teknik | Train | Val | Test |
|---|---|---|---:|---:|---:|---:|
| 1h | rsi | 70-80 | t_probe_reject_up | +1,60 | +10,14 | +18,81 |
| 1d | rsi | 30-50 | t_probe_reject_down | +7,62 | +5,87 | +12,13 |
| 4h | rsi | 70-80 | t_inside | +5,89 | +6,02 | +11,28 |
| 1d | bb_width_pct | 0,66-1,01 | t_probe_reject_down | +0,53 | +2,53 | +17,39 |

**Dikkat:** Bunlar `ornek_yetersiz` etiketli hücrelerde de çıkabilir. Aşağıdaki
`Y1_bant_teknik_<periyot>.csv` dosyalarında `sample` kolonu zorunlu filtredir.

**Hedef soruya cevap:** "RSI 70-80 bandında şu teknik varsa çalışma ihtimali en yüksek mi?"
— **Bu veriyle evet denemez.** Üç dönemde tutarlı 543 hücre var ama %25'i şans eseri.
Kararlı sonuç için (a) örnek n≥100, (b) yön simetrisi geçmeli, (c) dönem etkisi ayrıştırılmalı.

---

## Y3 — Koşullu oluşum (betimleyici referans)

1d, RSI bandında tekniklerin oluşma sıklığı (%):

| RSI | doji | engulf_bear | engulf_bull | pin_upper | three_crows |
|---|---:|---:|---:|---:|---:|
| 0-30 | 10,59 | 3,53 | 1,18 | 7,06 | **23,53** |
| 30-50 | 10,84 | 9,19 | 3,87 | 10,01 | 11,28 |
| 50-70 | 9,52 | 7,40 | **5,72** | 8,29 | 3,50 |
| 70-80 | 10,41 | 5,78 | 4,34 | **11,85** | 0,87 |
| 80-101 | 9,68 | **0,81** | **8,07** | 7,26 | **0,00** |

**Kullanım:** "bu bantta bu teknik normal mi anormal mi" referansı. Örnek: RSI 80+ iken
üç karga **hiç oluşmuyor** (0,00) — mantıksal çelişki, `örnek yetersiz` değil **imkânsız**.

---

## Y2 — Olay anında indikatör profili

4h test, taban pozitif oran %61,4:

| Teknik | n | Pozitif | Fark | medyan RSI | medyan ADX | Sembol |
|---|---:|---:|---:|---:|---:|---:|
| t_compress_break_up | 356 | %71,1 | **+9,7** | 57,9 | 20,9 | 98 |
| t_three_soldiers | 270 | %70,0 | +8,6 | 57,5 | 21,6 | 92 |
| t_probe_reject_up | 360 | %69,4 | +8,1 | 52,0 | 21,2 | 96 |
| t_long_bull | 334 | %65,9 | +4,5 | 50,9 | 22,4 | 100 |

**Yön simetrisi uyarısı:** listedeki en iyi 4 tekniğin 3'ü **yukarı yönlü**. Aynı dönemde
aşağı yönlü karşılıkları da pozitif (K2). Yani bu tablo **dönem etkisini** yansıtıyor.

**Yine de kayda değer:** `t_compress_break_up` sembol yaygınlığı 98/100 — yani tek hissede
toplanmamış. Örnek n=356. Ama dönem etkisi ayrıştırılmadan sonuç ilan edilemez.

---

## Y6 — Bağlam → teknik

`Y6_baglam_teknik_<periyot>.csv` — 966-972 satır. Rejim (trend/vol/MA) ve
`bm_xu100_dist_ma50` bantlarında teknik bazlı lift.

**Kritik:** bu tabloda `regime_trend` **anlık** rejimi gösterir, sonuç penceresini değil.
Dönem etkisiyle karışma riski en yüksek yöntem. Yorum için önce K2 geçilmeli.

---

## Genel karar

| Soru | Cevap |
|---|---|
| Matris hedefe uygun mu? | ✅ Evet |
| Ölçümler çalışıyor mu? | ✅ 5 yöntem, 3 periyot, ~292.000 bar |
| Teknikler bilgi taşıyor mu? | ❌ **K2: 8/8 aile aynı işaretli** |
| İndikatörler sonucu ayırt ediyor mu? | ⚠️ Zayıf: en iyi AUC 0,60 (hv_percentile, dist_ma50, rsi) |
| Band × teknik tutarlı mı? | ⚠️ 543 hücre ama %25'i şans; çoklu karşılaştırma |
| Doğrulanmış kural | **YOK** |

**En somut bulgu:** `hv_percentile` (volatilite rejimi) iki periyotta da train/test aynı
yönde ve en güçlü AUC'ye sahip. **Sonraki adımın adayı budur** — diğer 16 indikatör değil.

---

## Dosyalar

| Dosya | İçerik |
|---|---|
| `K2_yon_simetrisi_{1h,4h,1d}.csv` | bull/bear aynı işaret kontrolü |
| `Y1_bant_teknik_{1h,4h,1d}.csv` | 1.706-1.774 satır, bant × teknik lift |
| `Y2_olay_profili_{1h,4h,1d}.csv` | olay anı indikatör profili |
| `Y3_kosullu_olusum_{1h,4h,1d}.csv` | P(teknik\|bant) |
| `Y5_profil_karsilastirma_{1h,4h,1d}.csv` | AUC, medyanlar |
| `Y6_baglam_teknik_{1h,4h,1d}.csv` | bağlam × teknik |
| `manifest_*.json` | kapsam, uygulanan kurallar |

Yeniden üretim: `.venv/bin/python -m tools.measure_research --intervals 1h,4h,1d`

---

## Doğrulama turu (12 Aralık 2026)

İlk turdaki "438 tutarlı hücre" iddiası **çürütüldü.** Ayrıntı: [`RAPOR.md`](RAPOR.md).

| Aşama | Hücre |
|---|---:|
| İlk iddia | 438 |
| n≥100 filtresi sonrası | 317 |
| Ham p<0,05 (1.732 testte) | 192 |
| **FDR q<0,05 sonrası** | **5** |
| Sinyal gürültüden ayrışıyor mu? | ✅ (null'da 0, gerçekte 6) |
| Haftalar arası kararlı? | ❌ 6/10 |
| Kullanılabilir kural | **YOK** |

**Denetim aracı:** `tools/audit_multiple_testing.py` — FDR, blok permütasyon
sıfır simülasyonu, küme bazlı test (hisse/hafta), güç analizi. Tek komut:

```
.venv/bin/python -m tools.audit_multiple_testing --nulls 20
```
