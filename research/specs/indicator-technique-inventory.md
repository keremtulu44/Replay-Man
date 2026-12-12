# Replay-Man Araştırma Evreni — İndikatör / Bilgi Ailesi / Teknik Envanteri

**Durum: tasarım belgesi. Ölçüm sonucu değildir. Hiçbir satır "kanıtlanmış" değildir.**

Bu belge, "hangi indikatörü, hangi bilgi ailesini ve hangi tekniği ölçeceğiz" sorusunun
tek kaynağıdır. Amaç, ölçüm scriptlerine girmeden önce **tanımları dondurmak**; böylece
her yeni ölçüm aynı isimleri ve aynı formülleri kullanır.

Bağlı belgeler: [`concept-map.md`](concept-map.md) (kavram → modül), [`research-process.md`](research-process.md)
(ölçüm süreci), [`atk-strategy-card.schema.json`](atk-strategy-card.schema.json) (kural kaydı).

---

## 0. Üç katman ayrımı (karışmaması gereken şey)

Bu projede dört farklı nesne var ve geçmişte karıştırıldı. Tanım:

| Katman | Nedir | Örnek | Fiyatın türevi mi? |
|---|---|---|---|
| **İndikatör** | Fiyattan hesaplanan sayısal seri | RSI(14), ATR(14), EMA(20) | Evet |
| **Teknik** | Fiyatın geometrik şekli / mum davranışı | engulfing, pin bar, çift tepe, S/R kırılımı | Evet (ama farklı aile) |
| **Yapısal olay** | Zaman içinde oluşan, teyit gerektiren olay | swing, ikinci deneme, sıkışma sonrası kırılım | Evet |
| **Bağlam** | Varlık dışı veya varlıklar arası bilgi | XU100 yönü, USD/TRY, altın, seans | **Hayır** |

**Kritik kural:** İndikatör × indikatör ve indikatör × teknik kombinasyonları *fiyatın
türevidir*; aynı bilgiyi iki kez sayma riski taşır. Ölçülmesi yasak değil, ama **Jaccard
örtüşmesi raporlanmadan** yorumlanamaz. Bağlam × indikatör kombinasyonu farklı bilgi taşır
ve önceliklidir.

---

## 1. İndikatör envanteri

Mevcut ölçümlerde kullanılan 128 olaydan indikatör olanlar. Her satır: formül, aile, rol,
mevcut durum (`cross_book_evidence_matrix.csv`'den).

### 1.1 Momentum ailesi (BR-C1-003/004/005)

| ID | İndikatör | Formül | Rol | Durum |
|---|---|---|---|---|
| IND-MOM-01 | RSI(14) | 100 − 100/(1+AG/AL), Wilder | momentum | `negative_or_regime_dependent` |
| IND-MOM-02 | Stokastik(14,3) | %K=(C−L14)/(H14−L14)×100; %D=SMA3(%K) | momentum | `regime_dependent` |
| IND-MOM-03 | MACD(12,26,9) | EMA12−EMA26; sinyal=EMA9 | momentum | `regime_dependent` |
| IND-MOM-04 | RSI divergence | fiyat yeni uç / RSI yeni uç uyuşmazlığı | momentum | **ölçülmedi** |

Mevcut olaylar: `rsi_above_70`, `rsi_below_30`, `rsi_cross_70_down`, `rsi_cross_30_up`,
`rsi_overbought_exit`, `rsi_oversold_exit`, `stoch_cross_down_80`, `stoch_cross_up_20`,
`macd_signal_up/down`, `macd_zero_up/down`, `macd_bull_cross`, `macd_bear_cross`.

### 1.2 Trend ailesi (BR-C1-002/012/013/014)

| ID | İndikatör | Formül | Rol | Durum |
|---|---|---|---|---|
| IND-TRD-01 | SMA/EMA(20,50,200) | kapanış ortalaması | trend | `mostly_regime_dependent` |
| IND-TRD-02 | ADX(14)/DMI | Wilder yönsel hareket | trend gücü | `context_dependent` |
| IND-TRD-03 | SuperTrend(10,3) | ATR tabanlı takip | trend | `regime_dependent` |
| IND-TRD-04 | Ichimoku(9,26,52) | tenkan/kijun/senkou | trend | `direction_asymmetric` |

Mevcut olaylar: `sma_cross_up/down`, `ema_cross_up/down`, `price_above/below_sma200`,
`ma_bull_stack`, `ma_bear_stack`, `adx_trend_up/down`, `supertrend_flip_up/down`,
`ichimoku_bull/bear`, `tenkan_kijun_up/down`.

### 1.3 Volatilite ailesi (BR-C1-006/007/008)

| ID | İndikatör | Formül | Rol | Durum |
|---|---|---|---|---|
| IND-VOL-01 | ATR(14) | TR ortalaması | risk/ölçek | `context_only` |
| IND-VOL-02 | Bollinger(20,2) | SMA20 ± 2σ | volatilite | `regime_dependent` |
| IND-VOL-03 | Keltner(20,2) | EMA20 ± 2×ATR | volatilite | `regime_dependent` |
| IND-VOL-04 | BB width / squeeze | (üst−alt)/orta | sıkışma | **kısmen** |
| IND-VOL-05 | Historical vol yüzdelik | 20 bar std, 250 bar yüzdelik | rejim | **ölçülmedi** |

Mevcut olaylar: `bb_break_up/down`, `bb_squeeze`, `bb_expansion`, `bb_reentry_up/down`,
`keltner_squeeze`, `atr_contraction`, `atr_expansion`.

### 1.4 Konum ailesi (BR-C1-015/016/017/019/020)

| ID | İndikatör | Formül | Rol | Durum |
|---|---|---|---|---|
| IND-POS-01 | Önceki gün pivot | P=(H+L+C)/3; R1/S1 | konum | `regime_dependent` |
| IND-POS-02 | Teyitli S/R | 2+2 pivot teyidi | konum | `regime_dependent` |
| IND-POS-03 | Fibonacci(0.382/0.618) | teyitli swing çiftinden | konum | `regime_dependent` |
| IND-POS-04 | Pitchfork | 3 teyitli pivot median | konum | `regime_dependent` |
| IND-POS-05 | Regresyon kanalı | OLS, geçmiş pencere | konum | `mixed` |
| IND-POS-06 | Gann normalize | eğim/ATR | konum | `continue_candidate` |

Mevcut olaylar: `daily_pivot_break_up/down`, `confirmed_support/resistance_break`,
`fib_382_hold`, `fib_618_hold`, `pitchfork_median_cross_up/down`,
`regression_upper/lower_break`, `gann_normalized_up/down`.

### 1.5 Hacim ailesi (BR-C1-009/010/011) — **kullanıcı tercihiyle sınırlı**

> `plans/genel-baglam-sistemi.md`: "Hacim hiçbir bağlam katmanında, koşulda veya
> değerlendirmede kullanılmaz."

| ID | İndikatör | Formül | Rol | Durum |
|---|---|---|---|---|
| IND-VLM-01 | RVOL | V / median(V[t−20:t−1]) | katılım | `data_gated_context` |
| IND-VLM-02 | VWAP / AVWAP | Σ(P×V)/ΣV | konum | `regime_dependent` |
| IND-VLM-03 | Volume profile POC | rolling 60 bar typical-price | konum | `approximation_context` |

**Not:** 125 varlığın yalnız 107'sinde merkezi hacim var; endeks/FX'te `data_unsuitable`.
Hacmi araştırmaya dahil etmek **politika değişikliğidir** ve kullanıcı onayı ister.

---

## 2. Bilgi ailesi envanteri

İki ölçüm üçüncüsünü doğrulamıyor; ikisi de ayrı ayrı tutulur.

### 2.1 Cilt 1 aileleri (ölçüldü: `cilt1-information-families/family_overlap.csv`)

Jaccard örtüşmesi (0 = ayrı, 1 = aynı olaylar):

| | trend | momentum | volatility | volume | structure | drawing |
|---|---:|---:|---:|---:|---:|---:|
| **trend** | 1,000 | 0,350 | 0,546 | 0,579 | 0,371 | 0,261 |
| **momentum** | 0,350 | 1,000 | 0,319 | 0,261 | **0,173** | **0,163** |
| **volatility** | 0,546 | 0,319 | 1,000 | 0,448 | 0,328 | 0,238 |
| **volume** | 0,579 | 0,261 | 0,448 | 1,000 | 0,371 | 0,265 |
| **structure** | 0,371 | **0,173** | 0,328 | 0,371 | 1,000 | 0,266 |
| **drawing** | 0,261 | **0,163** | 0,238 | 0,265 | 0,266 | 1,000 |

**En bağımsız çiftler:** momentum↔drawing (0,163), momentum↔structure (0,173).
**En bağımlı:** trend↔volume (0,579), trend↔volatility (0,546).
**Hiçbir çift 0,15'in altında değil.** trend bir "kara delik": her şeyle örtüşüyor.

### 2.2 Cilt 2 özellik aileleri (`concept-map.md` — 10 aile)

| # | Aile | Tanım | Ölçüm durumu |
|---|---|---|---|
| 1 | Candle Geometry | gövde/aralık, fitil/aralık, kapanış konumu | `cilt2-single-candles` (912.810 olay) |
| 2 | Movement Quality | net mesafe / toplam yol | `cilt2-pressure-quality` |
| 3 | Pressure Decay | mesafe küçülmesi, süre uzaması | `cilt2-pressure-quality` (1.350.145) |
| 4 | Swing Geometry | teyitli pivot, bacak mesafesi/süresi/hızı | `cilt2-swing-geometry` |
| 5 | Breakout Acceptance | sınır dışı kapanış, takip | `cilt2-lifecycle` (556.255) |
| 6 | Failed Attempt | ikinci deneme, yeni uç başarısızlığı | `attempts` (112.790) |
| 7 | Pullback Quality | derinlik, süre, verimlilik | `cilt2-second-attempt-pullback` |
| 8 | Follow-Through | kırılım sonrası devam | `cilt2-lifecycle` |
| 9 | Relative Strength | XU100'e göre hareket | `market-context` |
| 10 | Cross-Market Event | XU100/USDTRY/altın/Brent as-of | `market-context` |

### 2.3 Bağlam katmanları (fiyat türevi OLMAYAN tek grup)

| ID | Kaynak | Rol | Veri |
|---|---|---|---|
| CTX-01 | XU100 yönü/büyüklüğü | piyasa | var (10 endeks) |
| CTX-02 | Sektör endeksi | konum | üyelik doğrulanmadı |
| CTX-03 | USD/TRY, EUR/TRY | makro | var (2 seri) |
| CTX-04 | Altın, gümüş, bakır, platin, paladyum | emtia | var (5 vadeli) |
| CTX-05 | Brent, WTI | enerji | var (2 vadeli) |
| CTX-06 | DXY | küresel | var |
| CTX-07 | Seans / gün / saat | zaman | **doğrulanmadı** (E03/E04 açık) |
| CTX-08 | VIX | risk iştahı | var |
| CTX-09 | Rejim (trend/yatay, vol yüzdelik) | rejim | **tanım eksik** |

---

## 3. Teknik envanteri (fiyat geometrisi, indikatör değil)

### 3.1 Tek mum

| ID | Teknik | Tanım | Mevcut olay |
|---|---|---|---|
| TEK-01 | Doji | gövde/aralık < 0,10 | `doji` |
| TEK-02 | Marubozu (boğa/ayı) | gövde/aralık > 0,90 | `bull/bear_marubozu` |
| TEK-03 | Pin bar (alt/üst fitil) | fitil/aralık > 0,60, gövde < 0,30 | 12 varyant: `bull/bear_pin_w{0.4,0.5,0.6}_b{0.2,0.3}` |
| TEK-04 | Uzun güçlü kapanış | gövde > 0,70 ve kapanış uçta | `long_bull/bear_close` |
| TEK-05 | Fitil reddi | `upper/lower_wick_rejection` | var |

### 3.2 İki mum

| ID | Teknik | Tanım | Mevcut olay |
|---|---|---|---|
| TEK-06 | Engulfing | gövde önceki gövdeyi yutar | `bull/bear_engulf_strict` |
| TEK-07 | Harami | gövde önceki gövdenin içinde | `bull/bear_harami` |
| TEK-08 | İki bar geri alma | önceki barın kapanışını geri alır | `bull/bear_two_bar_reclaim` |
| TEK-09 | İç bar | H/L önceki barın içinde | `inside_break_up/down` |

### 3.3 Üç+ mum

| ID | Teknik | Tanım | Mevcut olay |
|---|---|---|---|
| TEK-10 | Sabah/akşam yıldızı | 3 mum dönüş | `morning_star`, `evening_star` |
| TEK-11 | Üç asker / üç karga | 3 ardışık aynı yön | `three_soldiers`, `three_crows` |
| TEK-12 | Devam dizisi | 3 mum aynı yön, gövde büyüyor | `bull/bear_continuation_3` |

### 3.4 Formasyon / yapı

| ID | Teknik | Tanım | Mevcut olay |
|---|---|---|---|
| TEK-13 | Çift tepe/dip | iki teyitli eşit uç | `double_top`, `double_bottom` |
| TEK-14 | Sıkışma + kırılım | ≤3 ATR pencere, kapanış kırılımı | `compression_break_{up,down}_w{6,10,15}` |
| TEK-15 | Probe reddi | fitille taşma, kapanış içeride | `compression_probe_reject_{up,down}_w*` |
| TEK-16 | Karşı genişleme | sıkışma sonrası ters yön | `opposite_expansion_after_{up,down}_w*` |
| TEK-17 | Kırılım kabulü | seviye dışında kapanış + takip | `BR-004-acceptance` |
| TEK-18 | Retest/tutunma | kırılan seviyeye dönüş + tutunma | `BR-005-retest-hold` |

### 3.5 Kullanıcıya ait, henüz gelmemiş

| ID | Teknik | Durum |
|---|---|---|
| TEK-19 | OB (order block) | `deferred_ob_fvg` — kullanıcı sistemi bekleniyor |
| TEK-20 | FVG (fair value gap) | `deferred_ob_fvg` |

---

## 4. Ölçüm yöntemi seçenekleri

Yukarıdaki üç envanterden herhangi ikisini birleştirmenin **altı** farklı yolu var. Her biri
farklı soruya cevap verir; karıştırılmamalıdır.

### Y1 — Değer aralığı → teknik

> "RSI **70–80 arasındayken** hangi mum davranışı ne yapmış?"

- Birinci boyut: indikatörün **bandı** (eşik değil)
- İkinci boyut: teknik **var/yok**
- Örnek kaybı: yok (bölümleme)
- Cevap: "bant içinde hangi teknik en iyi" → **marjinal katkı**
- Risk: indikatör ve teknik aynı fiyat türevi; Jaccard raporlanmalı

### Y2 — Bilgi olayı → indikatör durumu → sonuç

> "Sıkışma **olduğunda** indikatörler nasıldı, sonra ne oldu?"

- Birinci boyut: teknik/yapısal **olay** (zaman damgalı)
- İkinci boyut: o anda indikatörlerin **durumu** (anlık görüntü)
- Örnek kaybı: yok
- Cevap: "olay anında indikatör profili sonucu ayırt ediyor mu" → **profil karşılaştırma**
- Risk: olay tanımı indikatörü zaten içeriyorsa döngüsellik

### Y3 — İndikatör durumu → hangi teknik oluştu

> "RSI 70-80'deyken hangi teknikler **oluşuyor**?" (sonuç değil, oluşum)

- Birinci boyut: indikatör bandı
- İkinci boyut: teknik oluşum **sıklığı**
- Örnek kaybı: yok
- Cevap: "hangi bantta hangi teknik daha sık" → **koşullu olasılık P(teknik|bant)**
- Kullanım: bir teknik sinyal verdiğinde "bu bantta normal mi, anormal mi" ayrımı
- Risk: sonuç ölçmüyor; yalnız betimleyici

### Y4 — Tekil → marjinal (ablation)

> "Teknik tek başına ne yapıyor, indikatör eklenince **ne kadar** değişiyor?"

- Birinci boyut: teknik tek başına
- İkinci boyut: +indikatör koşulu
- Örnek kaybı: var (kesiştirme)
- Cevap: "indikatör marjinal katkı sağlıyor mu" → **fark**
- Risk: `decision-chain` bunu yaptı ve çöktü (309k → 5.9k)

### Y5 — Profil karşılaştırma (kutu grafiği)

> "Sonuç pozitif olan olaylarda RSI dağılımı, negatiflerden farklı mı?"

- Birinci boyut: sonuç (pozitif/negatif)
- İkinci boyut: indikatörün o andaki **tam dağılımı**
- Örnek kaybı: yok
- Cevap: "hangi indikatör seviyesi sonucu ayırt ediyor" → **dağılım ayrımı (AUC)**
- Avantaj: bant seçimi keyfi değil, veri söylüyor
- Risk: çoklu karşılaştırma; AUC anlamlılığı düzeltilmeli

### Y6 — Bağlam → indikatör+teknik

> "XU100 yukarı giderken teknik+indikatör nasıl davranıyor?"

- Birinci boyut: **bağlam** (fiyat türevi olmayan)
- İkinci/üçüncü: indikatör, teknik
- Örnek kaybı: yok (bölümleme)
- Cevap: "bağlam koşulu sonucu değiştiriyor mu"
- Avantaj: **tek gerçek bağımsız bilgi kaynağı**
- Risk: bağlam dilimleri örnek azaltır; rejim tanımı keyfi

---

## 5. Ortak ölçüm sözleşmesi (her yöntemde zorunlu)

Hangi yöntem seçilirse seçilsin, her hücre için **beşi birlikte** raporlanır. Biri eksikse
sonuç yorumlanamaz:

1. **n** — olay sayısı; n<30 ise `ornek_yetersiz`, n<100 ise `ipucu` etiketi
2. **Sembol yaygınlığı** — kaç hissede test edildi / kaçında aynı işaret
3. **Yön simetrisi** — up ve down olayı ayrı ayrı; ikisi de pozitifse `piyasa_artefakti` uyarısı
4. **Dönem piyasa getirisi** — aynı pencerede XU100 ne yaptı
5. **Ham ve nötrlenmiş** — hem ham getiri hem XU100-aşırı; çelişirse nötrlenmiş geçerli

Ek olarak kombinasyon ölçümlerinde:

6. **Jaccard örtüşmesi** — iki koşulun olay kümeleri ne kadar aynı
7. **Dönem kararlılığı** — train/validation/test işareti aynı mı (takvim bazlı bölme şart)

> **Bilinen engel:** mevcut `time_split` takvim tarihine göre değil, sembol başına olay
> sırasına göre yapılıyor (`tools/measure_cilt2_multi_candles.py:37`). Bu düzeltilmeden
> hiçbir dönem karşılaştırması sağlıklı değildir. Bkz. `measurements/regime-conditioning/`.

---

## 6. Önerilen sıra

| Sıra | İş | Neden |
|---|---|---|
| 0 | `time_split` takvim tarihine çevrilir | Diğer her şeyin önkoşulu |
| 1 | Y5 (profil karşılaştırma) — 12 indikatör × 128 olay | Bant keyfi seçimini ortadan kaldırır, en ucuz |
| 2 | Y3 (koşullu oluşum) — betimleyici taban | "Normal mi anormal mi" referansı |
| 3 | Y1 (band × teknik) — en bağımsız 3 çift | Jaccard raporlanarak |
| 4 | Y2 (olay → indikatör profili) | Olay bazlı bağlam |
| 5 | Y6 (bağlam → teknik) | Tek bağımsız bilgi kaynağı |
| — | Y4 (ablation) | `decision-chain` ile çürütüldü; tekrarlanmaz |

---

## 7. Kullanıcı kararları (12 Aralık 2026)

| Konu | Karar | Sonuç |
|---|---|---|
| **Hacim** | **Dahil edilecek** | Politika değişikliği; `genel-baglam-sistemi.md` güncellenecek |
| **OB / FVG** | **Yok** | `deferred_ob_fvg` olarak kalır; tanım gelmeden ölçülmez |
| **Bağlam önceliği** | **Yok** | Bağlam katmanları öncelikli değil, diğer boyutlarla eşit |
| **Periyot** | **Hepsi** (1h, 2h, 4h, 1d) | Dört periyotta ölçüm yapılır |
| **Yöntem** | **Y1, Y2, Y3, Y5, Y6** | Y4 (ablation) kullanılmaz |
| **Ufuk** | 60 bar (korunur) | Mevcut ölçümlerle karşılaştırılabilirlik için |
| **Çalıştırma** | Toplu replay | Hepsini tek geçişte üret |

### Kararlardan doğan zorunlu notlar

**Hacim — veri sınırı.** 125 varlığın yalnız **107**'sinde merkezi hacim var. Endeks (10),
FX (2), küresel endeks (6) gruplarında `volume = 0` geliyor. Hacim kullanılan her ölçümde
bu 18 varlık **otomatik dışlanır** ve `data_unsuitable` olarak raporlanır. Yani hacim
ölçümleri 107 hisse üzerinden yapılır; 100 hissenin 100'ü hacimlidir, kayıp BIST hisse
tarafında değil, endeks/FX tarafındadır.

**Periyot — bağımsızlık uyarısı.** 1h, 2h, 4h, 1d barlar birbirinden bağımsız değildir:
2h/4h zaten 1h'den türetilmiştir (`derived_from=1h`), 1d ise ayrı sağlayıcı serisidir.
Dört periyottan alınan sonuç aynı yönü gösteriyorsa bu **dört bağımsız doğrulama değil,
tek bir sonucun dört çözünürlükte görünmesidir**. Her periyot ayrı raporlanır; "4 periyotta
da tutarlı" ifadesi kanıt gücü olarak **çoğaltılmaz**.

**Y4 dışlama gerekçesi.** Ablation (`decision-chain`) 309.467 olayı 5.895'e indirdi ve
medyan %0,02'den −%0,13'e düştü. Kesiştirme yöntemi bu evrende zaten çürütüldü; tekrar
edilmeyecek.

**Toplu replay.** Beş yöntem (Y1, Y2, Y3, Y5, Y6) aynı olay/feature geçişinden üretilecek:
tek bir feature matrisi (indikatör durumu + teknik etiketi + bağlam etiketi, her bar için),
sonra her yöntem bu matrisin farklı bir görünümü. Böylece 5 ayrı ölçüm scripti yerine
**tek üretici + 5 rapor** olur.

### Önkoşul (değişmedi)

`time_split` takvim tarihine çevrilmeden hiçbir dönem karşılaştırması geçerli değildir.
Bkz. `measurements/regime-conditioning/README.md`. Toplu replay bu düzeltmeyle başlar.
