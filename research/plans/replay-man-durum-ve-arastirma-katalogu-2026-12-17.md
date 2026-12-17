# Replay-Man — Mevcut Durum İncelemesi ve Araştırma Kataloğu Önerisi

**Tarih:** 2026-12-17
**İnceleme türü:** Salt-okuma (kod değiştirilmedi, veri/sonuç silinmedi, hiçbir ölçüm yeniden çalıştırılmadı)
**İnceleme yapılan dal (branch):** `arena/a0d74b53-replay-man` — `main` üzerindeki `b66a544` commit'inden ayrılmış, durum `active`
**Depo:** `keremtulu44/Replay-Man`

> Bu belge **karar bekleyen bir öneri**dir. Hiçbir bölümü "yapıldı" iddiası taşımaz.
> Üç ayrı ses kullanılır:
> **(A) Kullanıcı anlatısı** — sizin hedef ve kısıtlarınız.
> **(B) Kodla/veriyle doğrulanan** — bu incelemede fiilen kontrol ettiğim şey.
> **(C) Önerim** — tasarım görüşüm; ayrı ve tartışmaya açık.

---

## 0. Kısa özet

### 0.1 Dal tespiti

İstenen ilk iş yapıldı: çalışılan dal `arena/a0d74b53-replay-man`, `main`'in `b66a544` commit'inden ayrılmış ve `active`. Bu dalda **tek commit** var (`b66a544 Merge pull request #3 ...`); yani depoda ince taneli git geçmişi yok. Araştırma belgelerinin bir kısmı "kod sürümü/commit kimliği taşır" diyor; bunu git üzerinden doğrulamak **mümkün değil** (bkz. §6.5).

### 0.2 En önemli üç bulgu

1. **Sistem düşündüğümden çok daha olgun.** Replay-Man yalnız bir mum kuralı veya risk ekranı değil: 125 varlık × 4 periyot üzerinde nedensel (gelecek sızıntısız) bir replay çekirdeği, 32 ölçüm paketi, 71 kitap kuralı ve 778 sayfalık kaynak bilgi tabanı zaten kurulu. Bu korunmalı.
2. **En büyük teknik yara kodda değil, veride.** Kurumsal işlem (bedelsiz/bedelli/split) uyumsuzluğu saatlik serilerde gerçek **-%77 ile -%95 arası tek-bar çöküşleri** üretiyor (9 hisse). Bu olaylar 315 bin saatlik barın içinde ve kırılım/retest/hareket kalitesi ölçümlerini kirletiyor. Ayrıca her günün ilk saatlik barı **hacimsiz** (24.703/25.077 seans günü) ve türetilmiş günlük ile sağlayıcı günlüğü **%98,9 uyuşmuyor** ki bu zaten rapora yazılmış ama işleme alınmamış.
3. **Tekrar üretilebilirlik kaydı eksik.** 32 ölçüm paketinin yalnız 4'ünde girdi dosyalarının SHA-256 manifesti var; hiçbirinde kod sürümü, veri sürümü kimliği veya çalıştırma kimliği yok. Sonuçlar bugün "kayıtlı", ama "hangi girdiyle, hangi kodla" sorusu çoğu pakette cevapsız.

### 0.3 Kullanıcı isteğiyle çelişen tek nokta

Depoda iki yerde açıkça **"hacim kapsam dışıdır"** yazıyor (`research/measurements/README.md`, `research/plans/genel-baglam-sistemi.md` — "Kullanıcı tercihiyle hacim kapsam dışıdır"). Yeni istekte ise "fiyat–hacim ilişkisi ve hissenin kendi geçmişine göre hacim" araştırma kapsamına alınmış. Bu bir çelişki; karar sizin (§15, Soru 1). İyi haber: hacim ölçümleri **kodda zaten var** ve veri uygunluk kapısıyla ayrılmış durumda (`cilt1-volume-vwap`, `cilt2-volume-mtf`, `volume_gate.csv`). Yani sıfırdan yazılması gerekmez; kapsam kararı verilirse mevcut çıktılar kullanılabilir.

---

## 1. Mevcut mimari ve çalışma akışı

### 1.1 Katmanlar (B: kodla doğrulandı)

Depo iki ayrı sistem barındırıyor ve bunlar birbirine **gevşek** bağlı:

| Katman | Yer | Görev | Durum |
|---|---|---|---|
| **Veri indirici** | `run.py`, `replayman/{runner,provider,normalize,resample,series,state,report,dataset}.py` | Yahoo'dan OHLCV çekme, türetme, kalite karşılaştırması, görev kuyruğu | Çalışıyor; 1250 görev `complete` |
| **Replay/ölçüm çekirdeği** | `replayman/{replay,swings,structure,attempts,lifecycle,book_features,advanced_features}.py` | Nedensel özellik, teyitli pivot, yapı olayları, ileri sonuç etiketleri | Çalışıyor, testli |
| **Bağlam modülleri** | `replayman/{market_context,tenbar_research,metal_backtest}.py` | Endeks/kur/emtia koşullu hisse tepkisi, sanal işlem | Çalışıyor |
| **Ölçüm betikleri** | `tools/*.py` (36 dosya, ~2.585 satır) | Her araştırma paketini üretip `research/measurements/<paket>/` altına yazar | Çalışıyor |
| **Kayıtlı sonuçlar** | `research/measurements/` (32 paket, **288 MB**) | CSV/JSON/MD çıktılar | Kayıtlı |
| **Kitap bilgi tabanı** | `research/library/` (3 PDF, 17 MB), `research/knowledge/` (778 sayfa kartı) | Kaynak → kavram → ölçüm haritası | Kayıtlı |
| **Kural kararları** | `research/experiments/` (71 kural, 60 MB) | Kitap kuralı → ölçüm → karar | Kayıtlı |
| **Veri** | `data/ohlcv/` (**191 MB, .gitignore'da**) | 500 CSV | Yerelde var, git'te yok |

### 1.2 Veri akışı

```
data/universe.csv (125 varlık)
   → run.py / runner.plan_task_list  (görev kuyruğu, SQLite, kilit, hız sınırı)
   → provider.fetch → normalize_prices → bars/1h.csv + bars/1d.csv
   → resample.derive_timeframes → bars/2h.csv, bars/4h.csv
   → resample.daily_comparison → quality/daily_comparison.csv
   → dataset.build_dataset_index → data/ohlcv/index.csv (SHA-256 + satır + tarih)
   → report.write_reports → data/reports/{latest.md,summary.json,...}
```

Ölçüm tarafı ayrı ve tek yönlü:

```
data/ohlcv/**/bars/*.csv
   → tools/measure_*.py
       replay.load_bars            (şema, sıra, tekrar, OHLC geometrisi doğrulaması)
       replay.causal_features      (yalnız geçmiş bar; negatif shift yok)
       swings.confirmed_swings     (pivot ancak teyit barında yayımlanır)
       structure.structure_events  (seviye confirmed+1'de aktif)
       *_features.attach_*_outcomes (5/20/40/60 bar ileri sonuç)
   → research/measurements/<paket>/{summary.json, *.csv, README.md}
```

**Kritik gözlem:** `tools/` betikleri `data/ohlcv` içeriğini **glob ile tarar**; hiçbirinde `--symbols` / `--single-symbol` parametresi yok. Yani bugünkü sistem yalnız **toplu (tüm evren)** çalışabilir. Tek hisse için ayrı çalıştırma **yok** (§5, §10).

### 1.3 Doğrulanan çalışırlık

`python -m pytest -q` → **98 test geçti** (3,56 sn, ağa çıkmadan). Testler şunları kapsıyor: katalog/ayar doğrulama, OHLC doğrulama, SQLite retry/resume, istek bütçesi, cooldown, 401/403/429 davranışı, önbellek, seri kimliği, zaman dilimi türetme eşitliği, swing/yapı/deneme mantığı, kapsam (coverage) defterleri.

**Ama:** testler **hesapların doğruluğunu** değil, **defter tutarlılığını** doğruluyor. Örnek: `tests/test_cilt2_coverage.py` 109 sayfanın disposition'ının boş olmadığını, `test_research_completion_audit.py` 778 sayfa / 71 kural sayısını kontrol ediyor. Hiçbir test, kayıtlı medyan getirinin yeniden hesaplandığında aynı çıktığı doğrulamıyor. Yani "testler geçiyor" ≠ "sonuçlar doğru" (§14).

---

## 2. Hazır veri setleri

### 2.1 Sembol, periyot, tarih aralığı (B: `data/ohlcv/index.csv`, 500 satır)

| Grup | Varlık | Periyotlar | Satır (1d / 1h / 2h / 4h) | Tarih aralığı (UTC) |
|---|---:|---|---|---|
| `bist_equities` | 100 | 1d, 1h, 2h\*, 4h\* | 25.095 / 223.993 / 124.385 / 74.531 | 2025-11-13 → 2026-11-13 |
| `bist_indices` | 10 | 1d, 1h, 2h\*, 4h\* | 1.006 / 22.420 / 12.450 / 7.460 | aynı |
| `global_indices` | 6 | 1d, 1h, 2h\*, 4h\* | 1.510 / 17.026 / 9.218 / 5.258 | aynı |
| `fx` | 2 | 1d, 1h, 2h\*, 4h\* | 488 / 12.378 / 6.245 / 3.186 | aynı |
| `metals` | 5 | 1d, 1h, 2h\*, 4h\* | 1.255 / 28.594 / 14.934 / 7.737 | aynı |
| `energy` | 2 | 1d, 1h, 2h\*, 4h\* | 502 / 11.390 / 5.951 / 3.082 | aynı |
| **Toplam** | **125** | 4 | **620.094 satır** (558.121 tamamlanmış bar) | **~1 yıl** |

\* `2h` ve `4h` **türetilmiştir**: `replayman/resample.py`, `1h` barlarından, `Europe/Istanbul` işlem günü içinde sıralanarak. `complete=false` işaretli kısmi barlar var: toplam **61.973 kısmi satır**. Ölçümlerde `load_bars(complete_only=True)` varsayılanı bunları dışlar.

- Kaynak: **tek sağlayıcı, Yahoo/yfinance** (`series.json` → `"provider": "yahoo"`), `auto_adjust=false`, ham OHLC + sağlayıcının `adj_close`'ı ayrı kolonda.
- `1d` **native** (sağlayıcıdan), `1d_from_1h` ise yalnız **kalite kontrolü** için (`quality/1d_from_1h.csv`) ve ana günlük kaynak olarak kullanılmıyor. Bu doğru tercih; `research/specs/concept-map.md` de böyle diyor.

### 2.2 Veri kalitesi bulguları — bu incelemede fiilen ölçtüklerim

Bunlar depoda yazılı olmayan, benim bu oturumda hesapladığım sayılar:

| Bulgu | Ölçüm | Nerede görünür |
|---|---|---|
| Günün **ilk saatlik barı hacimsiz** | **24.703 / 25.077** seans günü (%98,5) | `bars/1h.csv`, 06:30Z barı, `volume=0.0` |
| BIST endekslerinde hacim tamamen 0 | 10/10 endeks, 1h'de **%100 sıfır** | `bars/1h.csv` |
| FX, DXY, GDAXI, VIX hacmi | **%100 sıfır** | aynı |
| Vadeli metal/petrol hacmi | %3,6–4,4 sıfır (kısmen kullanılabilir) | aynı |
| Native 1d ile türetilmiş 1d uyuşmazlığı | **28.884 / 29.194 gün**, `match=true` yalnız **%1,06** | `data/reports/latest.md`, `quality/daily_comparison.csv` |
| Close farkı medyanı | %0,17; p99 **%500** | `daily_comparison.csv` |
| Hacim farkı medyanı | **%18,6**; p90 %62,5 | aynı |
| **Kurumsal işlem kaynaklı tek-bar çöküş** | 9 hisse, -%49 ile -%95 | `bars/1h.csv` |
| Yarım seans günleri | hisse başına 3 gün 4 bar (ör. 2026-03-19), 1 gün 7 bar | `bars/1h.csv` |

Kurumsal işlem detayı (en kritik bulgu):

| Hisse | Saatlik seride en kötü bar | 1d'de kayıtlı `stock_splits` | 1h/1d seviye oranı |
|---|---:|---|---:|
| BIST_KORDS | **-%94,7** (2026-08-27 06:30Z) | 18,999 (2026-09-14) | **19,0×** |
| BIST_AKFYE | -%83,3 | 6,0 | 6,0× |
| BIST_OBAMS | -%83,4 | 6,0 | 1,0× |
| BIST_ALTNY | -%76,8 | 4,25 | 1,0× |
| BIST_FENER | -%63,1 | — | — |
| BIST_CVKMD | -%61,7 | — | — |
| BIST_BIMAS | -%50,5 | — | 1,012× (temettü) |
| BIST_TURSG | -%50,1 | — | 1,013× |
| BIST_ENTRA | -%49,1 | 2,0 | 1,17× |

Yorum: Aynı `series_id` klasöründe **`1d` geriye dönük düzeltilmiş, `1h`/`2h`/`4h` düzeltilmemiş** duruyor. KORDS'ta günlük seri 2,4–5,0 bandında ilerlerken saatlik seri 56–98 bandında; split tarihi de iki seride **farklı güne** düşüyor (1h: 27 Ağu, 1d: 14 Eyl). Bu, ölçümlerin çoğunun (315 bin bar 1h) içine gerçek bir -%95 sıçrama sokuyor.

### 2.3 Veri kalitesi bilgisi **nerede** tutuluyor?

| Bilgi | Dosya | Kapsam |
|---|---|---|
| Dosya bazında satır/complete/tarih/SHA-256 | `data/ohlcv/index.csv` | 500 dosya |
| Şema/OHLC/sıra/tekrar denetimi | `data/ohlcv/audit_summary.json`, `audit_findings.csv` | 125 varlık, 500 dosya, **0 hata / 0 uyarı** |
| Native/türetilmiş günlük karşılaştırması | `quality/daily_comparison.csv` (125 dosya) | 29.194 gün |
| Seri bazında sıfır-hacim oranı | `research/measurements/ohlcv-baseline/series_inventory.csv` (`zero_volume_ratio`) | 500 seri |
| Kapsam/boşluk | `data/reports/coverage.csv`, `target-availability.csv`, `source-availability.csv` | seçili kapsam |
| Eksik/kısmi bar | `index.csv` → `partial_rows` | 61.973 kısmi satır |

**Eksik olan:** Bu kalite bilgisi **ölçüm sonuçlarına taşınmıyor**. Yani `cilt2-single-candles/event_study.csv` içindeki bir satır, ölçülen sembolün KORDS gibi split kirliliği taşıdığını söylemiyor. Tek istisna `cilt2-volume-mtf` (hacim kapısı) ve `macro-risk-screen` (`no_jump10` duyarlılığı).

---

## 3. Hazır araştırma setleri, sonuçlar ve raporların envanteri

### 3.1 32 ölçüm paketi (B: `research/measurements/`, 288 MB)

| # | Paket | Ne ölçüyor | Kayıtlı olay | Üreten araç |
|---:|---|---|---:|---|
| 1 | `ohlcv-baseline` | Mum geometrisi, örtüşme, volatilite, hareket kalitesi, baskı kaybı, teyitli swing, swing bacakları, kırılım/kabul/failure, ileri getiri + MFE/MAE | 151.450 minor + 67.705 major swing; 127.561 probe; 116.136 close break; 91.351 acceptance; 62.104 retest; 67.971 failure | `tools/measure_ohlcv_replay.py` |
| 2 | `book-batch1` | Pullback, güçlü kapanış/engulfing, rejim, çoklu zaman | 309.467 (85.475 pullback) | `tools/measure_book_batch1.py` |
| 3 | `book-batch2` | RSI/MACD/Bollinger, ikili tepe/dip, çapraz piyasa, seans, 1 ATR risk | 156.386 | `tools/measure_book_batch2.py` |
| 4 | `attempts` | İkinci deneme, yeni uç başarı/başarısızlığı | 112.790 | `tools/measure_attempts.py` |
| 5 | `cilt2-single-candles` | Tek mum: pin/marubozu/fitil reddi, 12 varyant | 912.810 | `tools/measure_cilt2_single_candles.py` |
| 6 | `cilt2-multi-candles` | Engulfing/harami/star/üç asker/üç karga | 343.617 | `tools/measure_cilt2_multi_candles.py` |
| 7 | `cilt2-pressure-quality` | Gövde/ilerleme küçülmesi, örtüşme artışı | 1.350.145 | `tools/measure_cilt2_pressure_quality.py` |
| 8 | `cilt2-compression` | Sıkışma (6/10/15 bar) ve ilk taşma | 245.802 | `tools/measure_cilt2_compression.py` |
| 9 | `cilt2-lifecycle` | Kırılım yaşam döngüsü, karşı genişleme | 556.255 | `tools/measure_cilt2_lifecycle.py` |
| 10 | `cilt2-swing-geometry` | Minor/major pivot komşuluğu, tolerans | 1.582.677 | `tools/complete_cilt2_p7_p12.py` |
| 11 | `cilt2-second-attempt-pullback` | Deneme ve pullback bantları | 112.790 + 309.467 | aynı |
| 12 | `cilt2-location-context` | Rejim/kanal konumu/ATR uzamışlığı bağlamı | 309.467 | aynı |
| 13 | `cilt2-volume-mtf` | Göreceli hacim + üst zaman bağlamı | 246.111 kullanılabilir / 309.467 | aynı |
| 14 | `cilt2-decision-chain` | Bağlam→kalite→pullback→MTF zinciri | 309.467 → 5.895 | aynı |
| 15 | `cilt2-robustness` | Maliyet stresi + olay örtüşme matrisi | 4 kaynak | aynı |
| 16 | `cilt1-moving-averages` | SMA/EMA kesişim, SMA200, 20/50/100/200 dizilimi | 698.098 | `tools/measure_cilt1_p2_p6.py` |
| 17 | `cilt1-momentum` | RSI/Stochastic/MACD | 226.723 | aynı |
| 18 | `cilt1-volatility` | Bollinger/Keltner/ATR squeeze-break | 475.850 | aynı |
| 19 | `cilt1-volume-vwap` | RVOL, rolling VWAP, AVWAP | 356.969 (107 varlık) | aynı |
| 20 | `cilt1-volume-profile` | Rolling POC + %70 value area | 314.439 (107 varlık) | aynı |
| 21 | `cilt1-trend-systems` | ADX/DMI, Supertrend, Ichimoku | 603.297 | `tools/measure_cilt1_p7_p9.py` |
| 22 | `cilt1-level-tools` | Önceki gün pivotu, teyitli S/R, Fibonacci | 306.925 | aynı |
| 23 | `cilt1-drawing-tools` | OLS kanal, Pitchfork vekili, Gann eğimi | 158.003 | aynı |
| 24 | `cilt1-information-families` | 6 ailenin Jaccard örtüşmesi | — | `tools/complete_cilt1_p10_p12.py` |
| 25 | `cilt1-decision-robustness` | Karar zinciri + maliyet | — | aynı |
| 26 | `cilt1-final-acceptance` | 106 parametre varyantı, ablation, ortak takvim | — | `tools/complete_cilt1_acceptance.py` |
| 27 | `market-context` | 18 endeks/kur kaynağının 100 hisseye etkisi (1h/4h, 10 mum) | 345.600 satır tablo | `measure_market_context.py` + `organize_...` |
| 28 | `macro-risk-screen` | 7 emtianın 110 hisse/endekse etkisi | 295.680 satır tablo | `measure_macro_risk.py` + `organize_...` |
| 29 | `metal-filter-backtest` | Altın/gümüş uyarısıyla sanal işlem | 26.174 sinyal / 104.696 varyant | `measure_metal_filter.py` |
| 30 | `10bar-commodity-reactions` | Brent/emtia 10-mum tepkileri | — | `measure_tenbar_reactions.py` |
| 31 | `atk-p2-p7` | Önceki gün/hafta bölge olayları | 250.809 | `measure_atk_p2_p7.py` |
| 32 | `atk-final` | 71 kuralın çapraz kanıt matrisi | 145.479 kanıt satırı | `complete_atk_p13_p16.py` |

**Uyarı (paketlerin kendi README'lerinden):** Bu olay sayıları **bağımsız gözlem sayısı değildir**. Aynı bar onlarca varyanta girebilir (`cilt2-single-candles`: "Olaylar geometrik varyantlar arasında bilerek örtüşebilir; bağımsız gözlem sayılmaz"), aynı seviye birden çok olay üretir, komşu barlar aynı hareketi paylaşır. Toplamı "4,7 milyon kanıt" diye okumak yanlış olur.

### 3.2 Kitap kuralı katmanı (B: `research/experiments/`)

- **71 kural**, 3 kitaptan: `CILT2` 34, `CILT1` 22, `ATK` 15.
- **42 farklı karar etiketi** kullanılmış: `regime_dependent` (11), `rejime_bagli` (4), `olumlu_baglam` (3), `baglam_gerekli` (3), `tek_basina_kararsiz` (3), `context_dependent` (3), `crossbook_validated` (3), `devam_et` (2), `external_data_required` (2), … `yazi_tura`, `bilgi_tekrari`, `redundant_filters_detected`, `duplicate_information` vb.
- Bu 42 etiket, `CILT2_COMPLETION_PLAN.md` içinde tanımlı **10 resmî sonuç türüyle** (tested / tested_as_variant / context_only / duplicate_information / chance_like / negative / insufficient_sample / not_ohlcv_testable / deferred_ob_fvg / reference_only) uyuşmuyor. Aynı anlam 4 ayrı yazımla geçiyor: `regime_dependent`, `rejime_bagli`, `cogu_rejime_bagli`, `mostly_regime_dependent`. **Katalogun ilk somut işi bu sözlüğü tekilleştirmek olmalı.**
- `research/experiments/FINAL_RESEARCH_AUDIT.md`: durum **PASSED**; 778 sayfa, 2.228 atomik iddia, 0 unresolved. Bu bir **defter** denetimi (her sayfa bir karta ve bir kurala bağlı mı), **sonuç** denetimi değil. Belge de bunu böyle sınırlıyor.
- `book-rule-results/BR-*` klasörlerinin çoğunda (34 klasör) yalnız `source-links.json` var; gerçek sonuç `measurements/` altında. `atk-rule-results/BR-ATK-*` (15 klasör) `decision.json` taşıyor. Yani **karar kaydı iki farklı biçimde** tutuluyor.

### 3.3 İnsan-okur raporlar

| Rapor | Yer | Ne diyor |
|---|---|---|
| `FINANCIAL_RESULTS.md` | `measurements/ohlcv-baseline/` | Ham olay çalışması; "sağlam avantaj yok, bağlam gerekli" |
| `LONG_HORIZON_RESULTS.md` | aynı | **En değerli belge.** XU100-aşırı getiriye geçince eğitimdeki güçlü farkların çoğunun kaybolduğunu gösteriyor; "4h aşağı acceptance 60 bar" adayını doğrulama %0,63 / test %1,40 ile sınırlıyor |
| `measurements/README.md` | kök | Paket indeksi ve saklama notları |
| Paket `README.md`'leri | 32 klasör | Her paketin kapsamı, ana sonucu, kararı ve dosya listesi |
| `reports/latest.md` | `data/reports/` | Son indirme koşusu (1250 görev complete, 28.884 günlük uyuşmazlık) |

---

## 4. Mevcut teknik aileler: çalışan / çalışmayan / doğrulanamayan

### 4.1 Kodda **gerçekten var** olanlar (B)

| Aile | Kod | Kanıt |
|---|---|---|
| Mum anatomisi | `replay.causal_features` (gövde, fitil, kapanış konumu, gap, inside/outside, örtüşme, TR/ATR, range/ATR) | `replayman/replay.py:41-113` |
| Kısa mum dizileri | `book_features.candle_and_regime_features` (engulfing, güçlü kapanış, doji, body expansion) + `cilt2-multi-candles` | `replayman/book_features.py:27-42` |
| Yeşil/kırmızı, yön | her yerde `direction` / `thesis_direction` / `sign`; yukarı-aşağı **ayrı satırlarda** raporlanıyor | `structure_event_study.csv`, `event_study.csv` |
| Teyitli tepe/dip | `swings.confirmed_swings` — `pivot_position` ≠ `confirmed_position` | `replayman/swings.py:23-75` |
| Seviyeye yaklaşma/temas/aşma/kapanışla geçiş/retest | `structure.structure_events`: `probe_rejection`, `close_break`, `follow_through`, `acceptance`, `retest_hold`, `failure` | `replayman/structure.py:23-100` |
| Hareket kalitesi, daralma/genişleme | `path_efficiency`, `mean_overlap`, `body_decay_ratio`, `progress_decay_ratio`; `cilt2-compression` | `replay.py:78-92` |
| Hacim (kendi geçmişine göre) | `volume_relative` (20-bar medyan), RVOL, VWAP, AVWAP, Volume Profile | `replay.py:73`, `measure_cilt1_p2_p6.py` |
| Geçmiş fiyat konumu | rejim etiketi (`trend_up/trend_down/range/transition`), kanal konumu, ATR uzamışlığı | `book_features.py:36-41` |
| Formasyon (kısmi) | **yalnız** `double_top` / `double_bottom` (`formation_events`, 0,5 ATR tolerans) | `advanced_features.py:14-22` |
| Risk/işlem sonucu | `risk_outcomes` (1 ATR hedef/stop, 20 bar, `ambiguous` etiketli); `metal_backtest.simulate` (sonraki bar açılışından giriş, gap/ambiguous ayrımı) | `advanced_features.py:24-37`, `metal_backtest.py:76-104` |
| Çapraz piyasa | `book-batch2` (backward-asof 5-bar), `market-context`, `macro-risk-screen` | `measure_book_batch2.py`, `measure_market_context.py` |

### 4.2 **Olmayan** aileler — yazılmış gibi anlatılmamalı

| İstenen alan | Durum | Kanıt |
|---|---|---|
| **Harmonik: AB=CD, Bat, Gartley** | **YOK.** Kodda, ölçümde, sonuçta tek satır yok | `grep -ri "gartley\|harmonic\|harmonik\|ab=cd"` → **0 sonuç** |
| **OBO / ters OBO (H&S)** | **YOK.** Yalnız kitap metninde kavram olarak var | `patterns.md` metni var, `formation_events` yalnız çift tepe/dip |
| Üçlü tepe/dip, üçgen, kama, bayrak | **YOK** (kitap haritasında planlı: `OHLCV_MEASUREMENT_MAP.md` A10) | — |
| Tek hisse (per-symbol) çalıştırma | **YOK** — CLI yok, tüm betikler glob ile tam evreni tarar | `grep -n "add_argument" tools/*.py` |
| Kurumsal işlem filtresi (mekanik) | **YOK** — yalnız `cilt2-robustness/summary.json` içinde *metin* olarak "corporate_action_filter" yazıyor; kodu yok | `complete_cilt2_p7_p12.py:72` |
| Seans takvimi doğrulaması | **YOK** — README'de E03/E04 açık | `README.md`, "Henüz açık olan veri sözleşmesi riskleri" |
| Bar içi sıra (aynı barda hedef+stop) | Kısmen: `ambiguous` etiketi var, çözüm yok | `advanced_features.risk_outcomes`, `metal_backtest.simulate` |

### 4.3 Doğrulanamayan / kanıtlanmamış

- **Canlı Yahoo erişimi:** README açıkça "canlı uygunluk testi yapılmadı / kanıtlanmış değil" diyor. Veri elde var ama **hangi tarihte, hangi politika ile çekildiği** yalnız `fetched_at` kolonunda (2026-11-14).
- **Kârlılık:** Hiçbir paket kârlılık iddia etmiyor; hepsi açıkça reddediyor. Bu iyi.
- **Sonuçların birebir yeniden üretilebilirliği:** Denenmedi (bulguların üzerine yazma riski nedeniyle). Sadece 4 pakette girdi hash manifesti var (`market-context`, `macro-risk-screen`, `metal-filter-backtest`, `10bar-commodity-reactions`); diğer 28'de **veri kimliği kaydı yok**.
- **"Kod sürümü taşır" iddiası:** `research/specs/research-process.md` §9 bunu şart koşuyor; depoda tek commit olduğu için **karşılanmış sayılamaz**.

---

## 5. Hisseye özel ve toplu çalışmalar bugün nasıl yürüyor?

### 5.1 Toplu (evren) çalışma — **var ve iyi**

```
for p in sorted(DATA.glob('*/*/*/bars/*.csv')):   # 500 dosya
    b = load_bars(p); f = causal_features(b)
    ... olay üret → attach_forward → grupla
```
(B: `tools/measure_cilt2_single_candles.py:10`, `measure_cilt1_p2_p6.py:15`, `complete_cilt2_p7_p12.py:11`)

- Evren: **125 varlık** (100 hisse + 10 endeks + 6 küresel + 2 kur + 7 emtia).
- Gruplama: `group × interval × time_split × event × direction` (+ bağlam bantları).
- Sembol tutarlılığı: `*_symbol_results.csv` dosyalarında **sembol başına** `observations`, `assets`, `median`, `positive_rate` var — yani "genel evren yüzdesini tek hissenin olasılığı gibi gösterme" kuralı **altyapı düzeyinde** destekleniyor.

### 5.2 Tek hisse — **yok**

- Hiçbir araçta `--symbols`, `--symbol`, `--start`, `--end` parametresi yok. Tek hisse için tek yol: betiği kopyalayıp glob'u elle değiştirmek. Bu, sonucu **kayıtsız** üretir (hangi dosyaya yazıldığı belli değil).
- `run.py` yalnız **veri indirmede** `--symbols` destekliyor (`run.py:parse_args`). Araştırma tarafında karşılığı yok.
- Dolayısıyla "seçilen hisse için ayrı Replay çalıştırma" isteği bugün **karşılanmıyor** — ne kısmen, ne dolaylı.

### 5.3 Zaman bölmesi tutarsızlığı (B — önemli)

İki ayrı yöntem bir arada kullanılıyor:

| Yöntem | Nerede | Sonuç |
|---|---|---|
| **Sembol içi olay sıralaması** (`rank(pct=True)` → %60/%20/%20) | `measure_cilt2_single_candles.py:34`, `complete_cilt2_p7_p12.py:35` | Her sembolün kendi "eğitim"i farklı takvim aralığına düşer |
| **Ortak takvim sınırı** (`2026-06-24`, `2026-09-03`) | `cilt1-final-acceptance/summary.json` → `common_calendar_boundaries` | Tüm sembollerde aynı tarih |

Sonuç: havuzlanmış `train` tablosunda bir sembolün Ağustos 2026 olayı, başka sembolün `validation` dönemine denk gelebilir. Yani **havuzlanmış "doğrulama" ileri-zaman doğrulaması değildir**. Bu, tabloların kendi README'lerinde yazmıyor; ben kod okuyarak tespit ettim. Katalogda her satırın hangi bölme yöntemini kullandığı yazılmalı.

---

## 6. Olay zamanı, teyit, erişilebilirlik ve gelecek sızıntısı

### 6.1 İyi kurulmuş olanlar (B)

| Kural | Uygulama | Kanıt |
|---|---|---|
| Pivot ancak teyit barında bilinir | `pivot_position` (geometrik) ≠ `confirmed_position` (bilinebilir) | `swings.py:23-75` |
| Seviye teyitten **sonraki** barda aktif | `activations.setdefault(confirmed_position + 1, ...)` | `structure.py:36` |
| Özellikler yalnız geçmiş bar | negatif shift / merkezlenmiş pencere yok | `replay.py:41-113` |
| İleri sonuç ayrı etiket | `attach_forward` / `attach_event_outcomes` ayrı fonksiyon, replay kararına verilmiyor | `book_features.py:45` |
| Eksik ileri ufuk kayıp sayılmıyor | `p >= len(bars)` → NaN, oran dışı | `book_features.py:52` |
| Benchmark | BIST için aynı ufukta XU100 çıkarılıyor | `benchmark()` çağrıları |
| Üst zaman barı | Yalnız **tamamlanmış** üst zaman barı (batch1 bağlamı) | `cilt2-volume-mtf/README.md` |
| Bar içi sıra | `ambiguous` etiketi korunuyor | `risk_outcomes`, `simulate` |
| As-of birleştirme | `backward-asof`, `asof_hour` | `book-batch2`, `tenbar_research.py` |

Bu kısım **literatürde çoğu amatör çalışmadan daha disiplinli**. Korunmalı.

### 6.2 Sapmalar (B)

**(a) Giriş fiyatı = sinyal barının kapanışı.** Üç ayrı yerde aynı kalıp:

```python
entry = close[position]                       # book_features.attach_forward
entry = close[position]                       # attempts.attach_attempt_outcomes
entry = close[pos]                            # structure.attach_event_outcomes
entry = float(bars.iloc[p].close)             # advanced_features.risk_outcomes
```

Sinyal, barın kendi OHLC'sinden üretiliyor; dolayısıyla **o kapanıştan işlem yapıldığı varsayımı** var. Raporda "emir girişi içermez" deniyor ama sayı, "aynı kapanıştan çıkılabilir" varsayımıyla üretiliyor. Sizin kuralınız: *"Sinyal bar kapandıktan sonra biliniyorsa, aynı kapanıştan garantili işlem yapıldığını varsayma."*

Bu sapmanın **büyüklüğünü ölçtüm** (mevcut sonuçlara dokunmadan, sadece teşhis):

| Periyot | Olay | Medyan etki (sonraki açılış − sinyal kapanışı) | Pozitif oran etkisi |
|---|---|---:|---|
| 4h | güçlü boğa kapanışı, 60 bar | **-0,05 puan** | %45,9 → %45,6 |
| 1d | güçlü boğa kapanışı, 20 bar | **-0,13 puan** (ortalama -0,30) | %45,7 → **%44,7** |

Yani 4h'de etki küçük (BIST 4h barları arasında gece boşluğu az), 1d'de **1 puanlık kazanma oranı** kaybı var. Küçük ama sistematik ve tek yönlü. `metal_backtest.simulate` bunu **doğru** yapıyor (sonraki bar açılışı, gap ayrımı) — yani doğru kalıp depoda zaten var, sadece sabit-ufuk modüllerine uygulanmamış.

**(b) `high[p+1:p+horizon+1]` MFE/MAE penceresi doğru** (sinyal barı hariç tutuluyor), ama giriş `close[p]` olduğu için MFE/MAE oranı bir miktar iyimser.

**(c) Havuzlanmış zaman bölmesi** (§5.3).

**(d) "Sinyal barı = olay anı" karışıklığı:** `attach_forward` `position = known_at_position` kullanıyor; bazı olaylarda `known_at_position` = teyit barı, bazılarında = sinyal barı. İkisi aynı şey değil; tablo bunu ayırmıyor.

### 6.3 Aynı barda iki seviyeye temas

`structure_events` bir barda hem `probe_rejection` hem `close_break` üretebiliyor ama **sıra iddia etmiyor** — doğru. Ancak `risk_outcomes` ve `simulate` dışındaki hiçbir modül aynı bar içinde hedef/stop sırası sorununu ele almıyor; sabit-ufuk getirilerinde bu sorun oluşmuyor. Yani bu kural **risk ölçümünde** uygulanmış, **olay ölçümünde** gerekmemiş. Doğru sınır.

### 6.4 OHLCV'den niyet/emir sahibi çıkarma

Kodda "likidite alındı", "kurumsal alım", "akıllı para" gibi bir etiket **yok**. `market-context` README'si de bunu açıkça reddediyor. Temiz.

### 6.5 Sürüm/iz kaydı (eksik)

- Deney kimliği yok: her paketin adı var (`cilt2-single-candles`), ama **sürümü yok** (`v1`, `v2` gibi). Tanım değişirse aynı klasörün üzerine yazılacak — sizin istediğiniz "eski sonucu sessizce değiştirme yerine ayrı sürüm" kuralı bugün **teknik olarak korunmuyor**, çünkü betikler sabit çıktı yolu kullanıyor (`OUT=Path('research/measurements/cilt2-single-candles')`).
- Veri kimliği yok: 28/32 pakette girdi hash'i yok.
- Kod kimliği yok: depo tek commit.

---

## 7. Hacim, seans, kurumsal işlem, düzeltilmiş fiyat, bar hizalama riskleri

### 7.1 Hacim — üç ayrı risk üst üste

1. **Kapsam riski:** Endeks (10), FX (2), DXY/GDAXI/VIX hacimleri **tamamen sıfır**. Bunlarda hacim ölçen her şey anlamsız. Kod bunu **doğru** ayırıyor: `volume_gate.csv` → `bist_equities`, `metals`, `energy` = tested; diğerleri `data_unsuitable`. (`complete_cilt2_p7_p12.py:55`)
2. **Seans riski:** Günün ilk barı (06:30Z = 09:30 İstanbul) **hacimsiz**. Açılış seansındaki gerçek hacim bir sonraki bara kayıyor. RVOL = `volume / rolling(20).median()` olduğundan, ilk bar sistematik olarak "düşük hacim" görünüyor; 2h/4h toplamları da açılış hacmini **içermiyor**.
3. **Tanım riski:** Türetilmiş günlük hacim, native günlük hacimden medyan **%18,6** sapıyor (p90 %62,5). Yani 1h→1d hacim toplamı native ile aynı şey değil (README bunu zaten yazıyor). Hacim ailesi 1d'de **native** kullanmalı, 1h/4h'de türetilmiş.

Ek: `cilt1-volume-profile` bar-içi gerçek hacim dağılımı değil; typical-price × hacim yaklaşımı ve bunu **açıkça** yazıyor. Doğru.

### 7.2 Seans / takvim

- BIST için 9 bar/gün tipik; **yarım günler** var (hisse başına 3 gün 4 bar, 1 gün 7 bar). Resmî takvim doğrulanmadığı için `2h`/`4h` `complete` alanı yalnız "bar sayısı" kontrolü yapıyor.
- ABD endeksleri 4h'de günde 1–2 bar üretiyor; `market-context` README'si "n=0 etkinin yokluğu değil, seans kapsamı sınırlaması" diyerek bunu **doğru** işaretliyor.
- 24 saatlik enstrümanlarda türetilmiş günlük ile native günlük kapanışı **1–2% medyan** farklı (metaller, petrol, VIX). Bu bir kapanış-saati hizalama farkı; "veri hatası" değil ama **aynı seri içinde iki farklı gün tanımı** demek.

### 7.3 Kurumsal işlem ve düzeltilmiş fiyat — en ciddi risk

- `auto_adjust=false` seçilmiş (doğru: ham OHLC korunuyor).
- **Ama** sağlayıcı `1d` serisini geriye dönük split-düzeltilmiş veriyor, `1h` serisini vermiyor. Sonuç: aynı `series_id` altında **iki farklı fiyat ölçeği** (§2.2 tablosu).
- Ölçümler `close` kullanıyor, `adj_close` kullanmıyor. Yani temettü/bedelsiz kaynaklı süreklilik kırılmaları **düzeltilmiyor**.
- `cilt2-robustness/summary.json` içinde `"corporate_action_filter": "extreme daily jumps excluded from tradable claims"` yazıyor. **Kodda böyle bir filtre yok** — yalnız politika cümlesi. `macro-risk-screen` ve `market-context` ise `no_jump10` duyarlılığını **gerçekten** hesaplıyor (`measure_macro_risk.py:30-38`). Yani aynı kural iki farklı düzeyde uygulanmış.
- **Erken sonuç:** 9 hissenin saatlik serisinde -%49…-%95 arası tek bar var. Bu barlar `close_break`, `failure`, `probe_rejection` olayları üretir ve MFE/MAE'yi bozar. Sabit-ufuk 60-bar getirilerinde de bu barlar "gerçek" gibi sayılır.

### 7.4 Bar hizalama

- `event_ts` = barın **başlangıç** damgası (06:30Z). Benchmark birleştirmesi de aynı damga üzerinden → tutarlı.
- `session_date` = takvim günü etiketi (`session_date_basis = exchange_civil_date_unverified`). Yani "işlem günü" doğrulanmış değil; öğle arası varsayımı yok.
- 1h → 4h türetiminde `open=ilk, high=max, low=min, close=son, volume=toplam` ve `complete` bayrağı var. Kısmi barlar (61.973 satır) ölçümde dışlanıyor — doğru.

---

## 8. Mevcut sonuçları **koruyarak** daha düzenli bir araştırma kataloğu nasıl kurulur?

### 8.1 Temel ilke (C)

Bugünkü durum: **sonuçlar var, kimlikleri yok.** Katalog, sonuçları yeniden hesaplamadan onlara **kimlik, köken ve karar** eklemeli. Hiçbir sayı değişmemeli.

### 8.2 Önerilen 5 katmanlı kayıt

```
research/
  catalog/
    studies.json          ← 32 mevcut + yeni paketler: kimlik, sürüm, aile, tanım, kapsam, çıktı yolu
    families.json         ← aile sözlüğü (A1..A15) ve aile içi/tutarlılık kuralları
    decisions.json        ← normalize edilmiş karar sözlüğü (10 terim) + eski 42 etiketin eşlemesi
    data_versions.json    ← veri sürümü kimlikleri (aşağıdaki 8.3)
    runs/                 ← her çalıştırmanın kaydı: run_id, kod sürümü, veri sürümü, parametre, çıktı hash'leri
  measurements/           ← MEVCUT 32 paket AYNEN KALIR (dokunulmaz)
  runs/                   ← yeni çalıştırmalar (eskilerin üzerine yazmaz)
```

Her `studies.json` kaydı şu alanları zorunlu taşır:

| Alan | Örnek |
|---|---|
| `study_id` / `version` | `c2-single-candles` / `v1` (mevcut, dondurulmuş) |
| `family` | `A1_candle_geometry` |
| `definition` | eşikler, toleranslar, teyit kuralı |
| `event_time_rule` | `known_at_position` |
| `entry_model` | `signal_close` (mevcut) / `next_open` (yeni sürüm) |
| `horizons` | 5/20/40/60 |
| `benchmark` | `XU100` / `none` |
| `costs` | 0 / 0,001 / 0,0025 / 0,005 |
| `split_method` | `per_symbol_rank` / `calendar` |
| `data_version` | `dv-2026-11-14-a` |
| `universe` | 125 / 100 hisse / sembol listesi |
| `software_version` | git hash veya `0.1.0` |
| `status` | 10 terimlik sözlükten biri |
| `outputs` | yol + sha256 |

### 8.3 Veri sürümü kimliği

Bugün `data/ohlcv/index.csv` zaten 500 dosyanın SHA-256'sını taşıyor. Yapılması gereken tek şey: bu dosyanın **kendisinin** hash'ini bir kimlik olarak kaydetmek (`dv-2026-11-14-a`) ve her çalıştırmanın bu kimliği taşıması. Böylece "eski sonuç hangi veriyle üretildi" sorusu cevaplanır — veri bugün `.gitignore`'da olduğu için bu **kritik**.

### 8.4 Eski sonuçların statüsü (C)

Bunlar **legacy-v1** olarak dondurulmalı, silinmemeli, yeniden yazılmamalı:

| Paket grubu | Neden dondurulmalı |
|---|---|
| `ohlcv-baseline`, `book-batch1/2`, `attempts` | Temel altyapı ölçümleri; tanım referansı |
| `cilt1-*`, `cilt2-*` | 71 kuralın kanıt tabanı; katalogun omurgası |
| `market-context`, `macro-risk-screen`, `metal-filter-backtest`, `10bar-*` | Girdi hash manifesti olan tek grup; en iyi belgelenmiş |
| `atk-*` | Karar dosyası olan tek grup |

Sonraki sürümler `runs/` altında **yeni kimlikle** üretilmeli; katalog iki sürümü yan yana göstermeli ("`entry_model=signal_close` v1" ve "`entry_model=next_open` v2"), fark tablosu ile.

---

## 9. Önceki internet/BIST araştırmalarıyla karşılaştırma

**Durum: Bu iki dosya depoda YOK ve bana verilmedi.** Karşılaştırma yapamam.

Aradıklarım (sonuç yok):
- `grep -rli "BIST teknik araştırma\|teknik araştırma planı"` → 0 sonuç
- `research/plans/` altında tek dosya var: `genel-baglam-sistemi.md` (bu, sizin "Replay teknik araştırma planı" dediğiniz belge **değil**; endeks/kur/emtia bağlam ekranı planı)
- `research/experiments/` altındaki planlar (ATK/CILT1/CILT2/CONTROLLED_EXECUTION) kitap kapsam planları; dış araştırma değil.

**Ne yapmalıyım:** İki dosyayı yüklerseniz §9'u şu beş etiketle doldurabilirim: `zaten mevcut` / `benzer ama tanım farklı` / `mevcut çalışma genişletilebilir` / `yeni araştırma adayı` / `karar için bilgi-veri eksik`.

Bu arada, bekletmeden söyleyebileceğim tahmin (doğrulanmamış): dış planlarda geçmesi muhtemel harmonik (AB=CD, Bat, Gartley), OBO, üçgen/kama/bayrak, Fibonacci uzantıları ve belki hacim profili konularından **yalnız hacim profili ve Fibonacci** kodda var; diğerleri yeni aday olacak. Ama bu bir tahmin, karşılaştırma değil.

---

## 10. Hazır toplu araştırmalar ile hisseye özel çalıştırma için önerdiğim düzen

### 10.1 Tek kod yolu, iki kapsam (C)

En önemli tasarım kararı: **hisseye özel çalıştırma ayrı bir program olmamalı.** Aynı tanım, aynı kod, yalnız kapsam farklı. Aksi halde "tek hissede gördüğüm şey evrenle karşılaştırılabilir mi?" sorusu cevapsız kalır.

```
python -m replayman.study run \
  --study c2-single-candles@v1 \
  --scope universe            # 125 varlık, mevcut davranış
# veya
  --scope symbols:ASELS,THYAO --start 2025-11-14 --end 2026-11-13
# veya
  --scope benchmark:ASELS     # tek hisse + aynı dönemde evren medyanı yan yana
```

Çıktı her zaman **yeni** bir klasöre:

```
research/runs/2026-12-17T14-22-c2-single-candles-v1-ASELS/
  run.json          ← kimlik, kapsam, veri sürümü, kod sürümü, parametreler
  events.csv        ← olay düzeyi (opsiyonel, büyükse gzip)
  summary.csv       ← sembol satırı
  comparison.csv    ← aynı tanımın evren sonucu (yan yana)
  README.md         ← otomatik üretilen, sınırlamalar dahil
```

### 10.2 Zorunlu alanlar (her iki kapsamda)

| Alan | Toplu | Tek hisse |
|---|---|---|
| `n_events` | ✔ | ✔ |
| `n_assets` | 125 | 1 |
| **`n_benchmark`** (aynı tanımın evren sonucu) | — | **zorunlu** |
| Dönem başlangıç/bitiş | ✔ | ✔ |
| Veri sürümü + kod sürümü | ✔ | ✔ |
| `status` (10 terim) | ✔ | yalnız "tanım aynı" notu ile |
| Sınırlama bayrakları | split kirliliği, hacimsiz bar, yarım seans, düşük n | aynı + "tek sembol, evren kanıtı değil" |

**Kritik kural (sizin şartınız):** Tek hisse raporunda asla "başarı olasılığı" dili kullanılmamalı; "bu sembolde geçmişte n=X kez gözlendi, evren medyanı Y, fark Z" formatı zorunlu olmalı.

### 10.3 Toplu araştırma tarafı

Toplu çalışmalar bugünkü gibi kalır (32 paket). Yeni eklenen: her paketin `studies.json` kaydı ve `run.json`. Böylece "hangi paket en son ne zaman, hangi veriyle koştu" görünür olur.

---

## 11. Ayrı teknik aileler ve anlamlı birleşik araştırmaların sınıflandırılması

### 11.1 Aile sözlüğü (C — mevcut kodun üstüne oturur)

| Kod | Aile | Mevcut durum | Kaynak paket |
|---|---|---|---|
| **A1** | Mum anatomisi (gövde/fitil/kapanış konumu) | **VAR** | `cilt2-single-candles`, `causal_features` |
| **A2** | Kısa mum dizileri (2–3 mum) | **VAR** | `cilt2-multi-candles`, `book-batch1` |
| **A3** | Yön (yeşil/kırmızı, up/down ayrı) | **VAR** | her tabloda `direction` |
| **A4** | Seviye davranışı (yaklaşma/temas/aşma/kapanış/retest) | **VAR** | `ohlcv-baseline`, `cilt2-lifecycle`, `cilt1-level-tools` |
| **A5** | Teyitli tepe/dip ve yapı | **VAR** | `swings`, `cilt2-swing-geometry` |
| **A6** | Hareket kalitesi / baskı kaybı | **VAR** | `cilt2-pressure-quality` |
| **A7** | Sıkışma / genişleme | **VAR** | `cilt2-compression` |
| **A8** | Hacim (kendi geçmişine göre) | **VAR, kapılı** | `cilt1-volume-vwap`, `cilt2-volume-mtf` |
| **A9** | Geçmiş konum / rejim | **VAR** | `cilt2-location-context`, `book_features.regime` |
| **A10** | İndikatör aileleri | **VAR** | `cilt1-*` |
| **A11** | Çizim araçları (kanal/Pitchfork/Gann) | **VAR** | `cilt1-drawing-tools` |
| **A12** | Seans / zaman | **VAR (sınırlı)** | `book-batch2` |
| **A13** | Çapraz piyasa / göreceli güç | **VAR** | `book-batch2`, `market-context`, `macro-risk-screen` |
| **A14** | Formasyon geometrisi (OBO, üçgen, kama) | **KISMİ** (yalnız çift tepe/dip) | `advanced_features.formation_events` |
| **A15** | **Harmonik (AB=CD, Bat, Gartley)** | **YOK** | — |

### 11.2 Birleşik araştırma kuralları (C)

Mevcut altyapı bunu **zaten** destekliyor: `cilt2-decision-chain` (marjinal katkı), `cilt1-information-families` (aile örtüşmesi), `cilt2-robustness/rule_overlap_matrix.csv` (Jaccard). Öneri bunları standart hâle getirmek:

1. **Her birleşim bir `study_id` alır**, örn. `combo-A4xA1-level-candle`.
2. **Ön koşul:** her iki bileşen tek başına A1/A4 olarak kayıtlı olmalı.
3. **Marjinal katkı zorunlu:** `combo` sonucu, `bileşen1`, `bileşen2` ve `rastgele eşleşmiş kontrol` yan yana. Yeni koşul örnek sayısını %70'ten fazla düşürüyorsa "insufficient_sample" etiketi.
4. **Örtüşme matrisi zorunlu:** yeni kural eskilerle Jaccard > 0,8 ise `duplicate_information`.
5. **Niyet dili yasak:** "birlikte görüldü" → "birlikte gözlendi"; "sebep" → "eşzamanlı/ardışık".
6. **Simetri varsayımı yasak:** her birleşim `up`/`down` ayrı raporlanır; asimetri **normal**, simetri **kanıtlanması gereken** şey.

Sizin listelediğiniz dört birleşim için durum:

| İstenen birleşim | Bugün var mı? |
|---|---|
| Seviye + mum davranışı | **Kısmen**: `location-context` rejim/konum bantlarıyla mum olaylarını ayırıyor; ama "seviyeye temas eden barda pin bar" gibi **birebir** kesişim yok |
| Seviye + hacim | **Yok** (hacim ayrı pakette, seviye ayrı) |
| Mum dizisi + geçmiş konum | **Kısmen**: `cilt2-location-context` + `cilt2-multi-candles` ayrı; kesişim tablosu yok |
| Harmonik aday + seviye | **Yok** (harmonik yok) |

Yani dört birleşimden **hiçbiri** tam olarak mevcut değil; ikisi kısmen. Bunu "yazılmış özellik" gibi anlatmamak gerekir.

---

## 12. Sonuçların örnek sayısı, dönem, kapsam, karşı örnek ve sınırlamalarla gösterimi

### 12.1 Bugünkü durum (B)

İyi olan: `observations`, `assets`, `median`, `positive_rate`, `ready_20/40/60` kolonları var; eksik ufuklar paydadan çıkarılıyor; `symbol_results.csv` sembol tutarlılığını veriyor; `time_split` var.

Eksik olan:
- **Olay sayısı ile bağımsız gözlem sayısı ayrımı** yalnız README metninde, tabloda yok.
- **Dönem tarihleri** tabloda yok (yalnız `time_split` etiketi).
- **Karşı örnek sayısı** (kaç olay ters yönde) yok; yalnız oran var.
- **Veri kalitesi bayrağı** tabloda yok (split kirliliği, hacimsiz bar).
- **`n<10` gibi eşikler** bazı yerlerde var (`market-context` risk_flag), bazı yerlerde yok.

### 12.2 Önerilen satır şablonu (C)

Her sonuç satırı en az şu 14 alanı taşımalı:

```
study_id, version, family, event, thesis_direction,
dataset_version, period_start, period_end, interval, entry_model,
n_events, n_assets, n_symbols_with_n_ge_10,
median_return, median_excess, positive_rate,
counter_examples (n negatif), mfe_median, mae_median,
split_method, split_label,
quality_flags (split_contamination | zero_volume_bars | half_session | low_n | overlap_heavy),
status (10 terimden biri), source_ref
```

Örnek okuma (uydurma değil, mevcut sonuçtan alınmış gerçek bir satırın şablona oturtulması):

> `c2-lifecycle / v1 / A4 / acceptance / down / dv-2026-11-14-a / 2025-11-14→2026-11-13 / 4h / signal_close / n=582 (test) / 100 hisse / 60-bar / medyan XU100-aşırı +1,40% / pozitif %54,6 / split_method=per_symbol_rank / quality_flags=split_contamination,overlap_heavy / status=continue_candidate`

Bu format, "hangi sayıya bakıyorum ve ne kadar güvenmeliyim" sorusunu tek satırda cevaplar.

### 12.3 Karşı örnek zorunluluğu

Sizin şartınız: *"çok az örneğe yüzde verme"*. Sayısal kural önerim:

| Durum | Gösterim |
|---|---|
| n < 10 | Yalnız ham sayı: "7 olaydan 3'ü (%43)" — oran olarak **kullanılmaz** |
| 10 ≤ n < 30 | Oran + "düşük örnek" etiketi + güven aralığı |
| n ≥ 30 | Oran + medyan + sembol yaygınlığı + dönem istikrarı |
| Sembol yaygınlığı < %50 | "Sonucu birkaç sembol taşıyor" uyarısı zorunlu |

---

## 13. Kodun mevcut durumuna göre uygulanabilir aşamalar ve bağımlılıklar

Aşamalar **mevcut kodu bozmadan** eklenebilecek şekilde sıralandı. Her aşama tek başına değer üretir.

| Faz | İş | Kod değişikliği | Bağımlılık | Süre tahmini |
|---|---|---|---|---|
| **0** | Katalog iskeleti: `catalog/studies.json` (32 kayıt), `families.json` (A1–A15), `decisions.json` (42→10 eşleme), `data_versions.json` | **Yok** (yalnız JSON/MD) | — | 1–2 gün |
| **0b** | Her mevcut paketin `README`'sine "veri dönemi + veri sürümü + giriş modeli + bölme yöntemi" eklemek | **Yok** (dokümantasyon) | Faz 0 | 1 gün |
| **1** | Veri bütünlüğü **ölçümü** (düzeltme değil): split kirliliği listesi, hacimsiz bar envanteri, yarım seans listesi, 24h hizalama farkı → `catalog/data_quality.json` | Küçük, yeni betik | Faz 0b | 2–3 gün |
| **2** | `entry_model=next_open` **paralel** sürüm: mevcut paketleri bozmadan `runs/` altında v2 üretimi (yalnız seçili 4–5 aile) | Yeni sürüm, eski sabit | Faz 1 | 4–6 gün |
| **3** | `--scope symbols:` CLI + `run.json` + tek hisse raporu | Orta | Faz 0 | 1 hafta |
| **4** | Veri sürümü kimliği ve `run.json` alanlarının tüm araçlara bağlanması | Orta | Faz 0 | 1 hafta |
| **5** | Yeni aile: **harmonik** (AB=CD → Bat → Gartley, sırayla) — önce **tanım + sentetik test**, ölçüm sonra | Yeni modül | Faz 0–1 | 2–3 hafta |
| **6** | Yeni aile: OBO / ters OBO (geometrik parçalar: iki omuz, baş, boyun çizgisi, kırılım anı) | Yeni modül | Faz 5 ile aynı altyapı | 2 hafta |
| **7** | Birleşim araştırmaları (seviye+mum, seviye+hacim, dizi+konum, harmonik+seviye) | Katalog + ölçüm | Faz 5–6 | 2 hafta |

**Bağımlılık uyarısı:** Faz 2, Faz 1 olmadan yapılırsa 9 hissenin split çöküşü yeni sürüme de taşınır. Faz 5/6, Faz 0'daki tanım sözlüğü olmadan yapılırsa 42 etiketli kaosa bir 10 etiket daha eklenir.

---

## 14. Bu planı çürütmeye çalışmak — nerede kırılır?

Kendime karşı en güçlü itirazları sıralıyorum.

### 14.1 Veri

| Risk | Ağırlık | Açıklama |
|---|---|---|
| **1 yıl veri, 251 gün** | **Kritik** | 60 barlık ufuklarda test bölümünde 1–13 geçerli olay kalıyor (LONG_HORIZON bunu **zaten** yazıyor). Katalog bunu düzeltmez. Gerçek çözüm: daha uzun geçmiş (5–10 yıl) veya daha kısa ufuk. |
| **Veri git'te yok (191 MB `.gitignore`)** | **Kritik** | Disk kaybı = tüm sonuçların yeniden üretilemez hâle gelmesi. Katalog **veri yedeği olmadan** yalnız etiket olur. |
| Split kirliliği | Yüksek | 9 hisse, 315 bin saatlik barın içinde. Düzeltilmeden hiçbir 1h/4h sonucu "temiz" sayılamaz. |
| Native/türetilmiş günlük %98,9 uyuşmazlık | Yüksek | Hangisi "doğru" belli değil. 1d araştırmaları native, 1h/4h türetilmiş kullanıyor → aynı sembolde iki farklı gün tanımı. |
| Hacimsiz ilk bar | Orta | Hacim ailesi açılışta sistematik yanlı. |
| Hayatta kalma yanlılığı | Orta | Evren, 2026-11-13 anlık BIST100 listesi; **tarihsel üyelik yok**. "Bugün listede olan 100 hisse" üzerinde ölçüm, o dönem listede olmayanları dışlar. |
| Tek sağlayıcı (Yahoo) | Orta | Doğrulama yok; ikinci kaynakla karşılaştırma yapılmadı. |

### 14.2 Zaman

| Risk | Açıklama |
|---|---|
| **Faz 5–7 tahminleri iyimser** | Harmonik + OBO + 4 birleşim = 6–8 hafta. Tek kişilik kullanımda gerçekçi değil. Öneri: Faz 5'i **tek bir harmonik** (AB=CD) ile sınırlamak. |
| **Bakım yükü** | Bugün 36 araç / 2.585 satır / 32 paket. Her yeni aile ~1 hafta kod + 1 hafta rapor. Katalog bunu **azaltmaz**, artırır (kayıt tutmak iş yüküdür). |
| Yeniden üretim süresi | `cilt2-single-candles` 912 bin olay üretiyor; tek koşu dakikalar-saatler. Her sürüm denemesi bunu tekrarlar. |

### 14.3 İstatistik

| Risk | Açıklama |
|---|---|
| **Çoklu karşılaştırma** | 32 paket × onlarca varyant × 4 periyot × 2 yön × 3 bölme = binlerce test. %54 pozitif oran bu evrende **şansla** üretilebilir. Bonferroni/FDR hiçbir yerde uygulanmamış. |
| **Olay bağımsızlığı** | 1.582.677 "olay" bağımsız gözlem değil. Etkin örneklem belki 1/100'ü. Güven aralıkları bu yüzden yanıltıcı dar. |
| **Havuzlanmış bölme** | Sembol-içi sıralama bölmesi (§5.3) ileri-zaman doğrulaması değil → "doğrulama %50,88" gibi sayılar olduğundan **iyimser**. |
| **Benchmark seçimi** | Yalnız XU100. Sektör nötrleştirmesi yok; sektör etkisi "alfa" gibi görünebilir. |
| **Seçim sonrası anlatı** | Depoda "devam_et" etiketli 2 kural var; bunlar **test dönemine bakılarak** seçildi. Katalog bu seçimi görünür kılmalı ama **düzeltmez**. |
| **Aynı veri, iki kez kullanım** | `cilt1-final-acceptance` "test dönemi daha önce incelendi, el değmemiş bağımsız test değildir" diyor (metal-filter) — doğru ama bu uyarı tüm paketlerde yok. |

### 14.4 Bakım / mühendislik

| Risk | Açıklama |
|---|---|
| **Tek commit** | Kod sürümü izlenemiyor. Katalog `software_version` alanını dolduramaz; git geçmişi düzleştirilmiş. |
| **Sabit çıktı yolları** | Betikler `OUT=Path(...)` sabit; v2 üretmek **mevcut sonucun üzerine yazar**. Faz 2 bu yüzden riskli; önce tüm betiklere `--output` zorunlu hâle getirilmeli. |
| **Büyük dosyalar git dışında** | 288 MB ölçüm + 191 MB veri. Katalog "kimlik" verir, "içerik" vermez. |
| **Sözlük borcu** | 42 etiket → 10. Bu eşleme **yorum** gerektirir; yanlış eşleme kararları bozar. Her eşleme için kaynak kanıtı (README cümlesi) tutulmalı. |

### 14.5 Kullanıcı açısından

| Risk | Açıklama |
|---|---|
| **Katalog güveni artırır** | Düzenli görünen bir katalog, zayıf sonuçları "onaylanmış" gibi gösterebilir. Bu projenin en büyük riski. Çözüm: `status` alanı **zorunlu** ve varsayılanı `unverified`. |
| **Tek hisse raporu yanlış okunur** | "ASELS'te %70" cümlesi, evren %52 iken bile "bu hissede avantaj var" sanılır. Çözüm: tek hisse raporunda **evren satırı zorunlu** ve **üstte**. |
| **İş yükü** | Faz 0–4 toplam ~4–5 hafta, hiç yeni araştırma üretmeden. Kullanıcı "yeni sonuç" bekliyorsa hayal kırıklığı. |
| **Ölçüm değişirse eski kararlar** | Giriş modeli `next_open`'a geçince bazı "devam_et" kararları düşebilir. Bu **iyi** ama moral bozucu; önceden söylenmeli. |

### 14.6 Planın en zayıf halkası

Dürüst cevap: **veri uzunluğu ve split kirliliği**. Katalog, sözlük, şablon, CLI — hepsi doğru işler, ama 1 yıllık kirli veriyle üretilmiş sonuçların **istatistiksel gücünü artırmaz**. Katalog yalnız "ne kadar güvenmeliyim" sorusunu dürüstçe cevaplar. Gerçek sıçrama için 5–10 yıllık temiz veri ve split düzeltmesi şart. Bunu Faz 1'e koymamın nedeni bu.

---

## 15. Sizden netleştirmemi istediğim kritik sorular

1. **Hacim kapsam dışı mı, kapsam içi mi?** Depoda iki yerde "kullanıcı tercihiyle hacim kapsam dışı" yazıyor; yeni istekte hacim araştırma kapsamında. Hangisi geçerli? (Kapsam içiyse: endeks/FX hacmi %100 sıfır olduğu için yalnız hisse + metal + enerji kalır.)

2. **Veri geçmişi uzatılacak mı?** Bugün ~1 yıl (251 gün). 60-bar ufuklar test bölümünde 1–13 olaya düşüyor. 5 yıl çekilebilir mi (Yahoo saatlik için pratik sınır ~2 yıl; günlük için 20+ yıl)? Saatlik mi günlük mü öncelikli?

3. **Fiyat politikası ne olacak?** (a) ham fiyat (bugünkü), (b) split-düzeltilmiş, (c) split+temettü düzeltilmiş. Bugün 1d split-düzeltilmiş, 1h ham — bu tutarsızlık hangi yönde çözülsün?

4. **Eski sonuçlar dondurulsun mu, doğrulansın mı?** `legacy-v1` olarak dondurup yeni sürümleri yanına mı yazayım, yoksa önce "aynı veriyle aynı sayı çıkıyor mu" yeniden üretim denetimi mi yapayım? (İkincisi bulguların üzerine yazma riski taşır; bu yüzden tek başına yapmadım.)

5. **Tek hisse çıktısı ne olacak?** (a) sayı tablosu, (b) grafik/replay ekranı, (c) ikisi. Not: "Replay-Man'i risk ekranına indirgeme" dediğiniz için (a) muhtemelen yetersiz; ama (b) bu incelemenin kapsamı dışındaydı.

6. **Harmonik önceliği ne?** AB=CD tek başına mı, Bat ve Gartley birlikte mi ilk sürümde? Ben AB=CD'yi tek başına öneriyorum (tanımı en az yoruma açık olan).

7. **İki dış araştırma dosyası (Replay teknik araştırma planı + BIST teknik araştırması) yüklenecek mi?** Depoda yok; §9 bu yüzden boş.

8. **Formation-Bot sınırı teyit edilsin mi?** Anladığım: Replay-Man yalnız kendi OHLCV'siyle çalışır, Formation çıktısı almaz, Formation'ın domain replay'leriyle birleşmez. Bu doğruysa katalogda "dış bağımlılık yok" alanı sabitlenir.

---

## Ek A — Bu incelemede fiilen çalıştırdığım komutlar

```bash
git branch --show-current                      # arena/a0d74b53-replay-man
git log --oneline                              # tek commit: b66a544
python3 -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q                  # 98 passed in 3.56s
```

Ayrıca (salt-okuma, çıktı `/tmp`'ye veya ekrana):
- `index.csv` üzerinden 500 dosyanın satır/tarih/partial dağılımı
- `daily_comparison.csv` × 125 dosya → 29.194 gün karşılaştırması
- 100 hisse × 1h → seans başına bar sayısı ve sıfır hacim oranı
- 9 hissede tek-bar çöküş taraması ve 1h/1d seviye oranı
- `attach_forward` giriş modeli farkı (4h ve 1d, "güçlü boğa kapanışı" ailesi) — **mevcut sonuçlara yazılmadı**

## Ek B — Doğrulanamayan maddeler (özet liste)

1. Canlı Yahoo erişimi ve veri uygunluğu (README kendi de reddediyor)
2. Eski sonuçların birebir yeniden üretilebilirliği (denenmedi, üzerine yazma riski)
3. Kod sürümü / commit kimliği (git geçmişi tek commit)
4. 28 paketin girdi veri kimliği (manifest yok)
5. İki dış araştırma belgesiyle karşılaştırma (dosyalar yok)
6. Resmî BIST seans takvimi / yarım gün doğrulaması (E03/E04 açık)
7. Sektör nötrleştirmesi (sektör üyeliği verisi yok)
8. Kurumsal işlem filtresinin gerçekten uygulandığı (yalnız politika metni var)
9. `2,228 atomik iddia`nın içerik doğruluğu (yalnız defter denetimi geçti)
10. Veri yedeği / ikinci sağlayıcı karşılaştırması
