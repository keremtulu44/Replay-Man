# Bağlam-Öncelikli ATK Sistemi — plan

**Tarih:** 12 Aralık 2026
**Durum:** S0, S1, S2, S3, S4 tamamlandı (13 Aralık 2026). Sonuç: iki olay
tablosunda da `validated` hücre **yok**; kart üretilmedi; birincil çıktı
bağlam/risk ekranıdır. Veri sözleşmesi E03–E12 denetimi de kapatıldı
(E09 veri günceliği açık sınır; canlı indirme bu ortamda yok).
**Girdi:** `research/KULLANIM_YONU.md` §3'teki bulgular; ATK tamamlanma planı
(`research/experiments/ANA_TRADING_KITABI_COMPLETION_PLAN.md`); ATK strateji kartı
şeması (`research/specs/atk-strategy-card.schema.json`); süreç sözleşmeleri
(`research/specs/atk-process-contracts.json`).

> Bu bir araştırma/ürün tasarım planıdır; işlem kararı ve al/sat tavsiyesi
> üretmez. `execution: research_only` varsayılıyor.

---

## 1. Amacı ve sınırı

**Amaç:** "Hangi teknik/indikatör sabit olarak çalışıyor?" sorusunu
**"Hangi olay, hangi bağlamda, hangi ufukta, ne kadar örnekte fark yaratıyor?"**
sorusuna dönüştürmek. Teknik tek başına ikincil, bağlam birincil olur.

**Sınır:**

- Yeni bir kural üretme vaadi yok; `validated / context_required / chance_like /
  negative / insufficient_sample` **disposition** üretilir.
- Otomatik işlem, emir, portföy tahsisi ve kâr garantisi yok
  (`deferred_execution_portfolio`).
- OB/FVG yeni ana sistem kurulmadan `deferred_ob_fvg` kalır.
- Harici veri gerektiren iddialar `external_data_required` olur.

---

## 2. Bulgular → tasarım ilkeleri

| # | Bulgu (kaynak) | İlke |
|---|---|---|
| 1 | K2: 4h/1d'de 8 ailenin 8'i bull/bear'da aynı işaretli (`research/measurements/research/README.md`) | **Yön simetrisi kapısı zorunlu.** Geçemeyen hücre `market_artifact` sayılır. |
| 2 | Aynı teknik bir ortamda +10 pp, diğerinde −10 pp (`AILELER.md` §4, `BAGLAMLAR.md`) | **Bağlam birincil eksen.** Birim, (bağlam × olay × ufuk) hücresidir. |
| 3 | `time_split` sembol sırasına göre; train +%30/test −%11 (`regime-conditioning`) | **Ortak takvim zorunlu.** Tek kesim tarihi, önceden dondurulur. |
| 4 | Ufuk değiştirince sonuç dönüyor; 4h'de 5 bar 60 bardan verimli (`NET_BULGULAR.md`) | **Ufuk serbest; komşuluk zorunlu.** En iyi hücre seçilmez. |
| 5 | `hv_percentile` üç yoldan en tutarlı (`RAPOR.md` §10) | **Volatilite rejimi birinci eksen**; tanım önceden dondurulur. |
| 6 | 4h acceptance 60 bar: test %1,4 brüt, maliyetsiz (`LONG_HORIZON_RESULTS.md`) | **Maliyet + kurumsal işlem** sonrası net sonuç raporlanır. |
| 7 | Metal filtre denemesi: filtre zararı güvenilir azaltmıyor (`metal-filter-backtest`) | **Marjinal katkı yan yana ölçülür**, filtrenin kendi etkisi ayrı. |

---

## 3. Sistem mimarisi

```text
L0 Veri     OHLCV (558k bar) + bağlam kaynakları (XU100, endeks, FX, emtia)
L1 Bağlam   Context registry: as-of rejim etiketleri (trend/vol/momentum/konum/piyasa/hacim/seans)
L2 Olay     ATK 71 kural + yapı olayları (structure, attempts, lifecycle)
L3 Ölçüm     (bağlam × olay × ufuk) hücreleri → FDR, null, küme, K2, güç
L4 Karar    Disposition ledger: her hücre bir sınıf alır
L5 Kart     ATK strateji kartı (common_calendar, maliyet, MFE/MAE)
L6 Replay   Replay protokolü + bağlam/risk ekranı prototipi
```

### L1 — Bağlam kayıt defteri (yeni)

Her bağlam: `id`, `tanım (formül)`, `parametreler`, `known_at`
(`bar_close` / `confirmed_pivot` / `completed_higher_timeframe`), `kaynak`,
`dondurma tarihi`. Mevcut `regime_trend`, `regime_vol`, `regime_ma`,
`bm_xu100_*`, `hv_percentile`, `atr_pct`, `bb_width` kolonları bu kayda bağlanır.
Bağlam **son kapanmış bara** göre as-of bağlanır; ileri veri girmez.

**Öncelikli eksenler (dondurulmuş):**

| Eksen | Değişken | Bantlar (önceden sabit) |
|---|---|---|
| Volatilite rejimi | `hv_percentile`, `atr_pct` | düşük / normal / yüksek |
| Piyasa yönü | `bm_xu100_ret20`, `dist_ma50` | yukarı / yatay / aşağı |
| Trend gücü | `adx` | zayıf / orta / güçlü |
| Konum | `bb_pos`, `dist_ma50` | alt / civar / üst |
| Momentum | `rsi`, `macd_hist` | düşük / nötr / yüksek |
| Seans | `dow`, `hour` | (E03/E04 sonrası açılır) |

### L2 — Olay kayıt defteri

ATK'nın 71 kuralı + mevcut yapı olayları (`close_break`, `acceptance`,
`follow_through`, `retest_hold`, `probe_rejection`, `failure`, attempts,
lifecycle). Her olay: `known_at`, hipotez yönü, varsayımsal setup/invalidation.

### L3 — Koşullu ölçüm

Birim = **(bağlam, olay, ufuk)**. Çıktı: ham getiri, XU100-aşırı medyan,
pozitif oran, MFE/MAE, sembol yaygınlığı, hafta dağılımı.

**Her hücrede zorunlu denetimler:**

1. n≥100 (n<100 `ipucu`, n<30 `örnek_yetersiz`).
2. Havuzlanmış **FDR q<0,05**.
3. **Sıfır simülasyonu** (blok permütasyon, taban her null'da yeniden).
4. **K2 yön simetrisi**.
5. **Küme testi** (hisse + hafta).
6. **Güç analizi** (MDE; "kanıt yok" ≠ "etki yok").
7. **Parametre komşuluğu**.
8. **Maliyet basamağı** (0 / 0,001 / 0,0025 / 0,005) ve **kurumsal işlem** filtresi.

### L4 — Karar ledger

Her hücre şu sınıflardan birine girer:

| Sınıf | Anlam |
|---|---|
| `validated` | Tüm kapıları geçer (şu ana kadar hiç yok) |
| `context_required` | Yalnız belirli bağlamda ve ufukta anlamlı; koşul zorunlu |
| `chance_like` | FDR geçemez / null içinde |
| `negative` | Tutarlı ama ters işaret |
| `insufficient_sample` | n veya güç yetersiz |
| `data_unsuitable` | Veri sözleşmesi karşılanamaz |

**Ledger, sinyal üretmez.** "Bu bağlamda bu olay, bu ufukta, bu denetimlerle
fark yarattı denebilir" demekle yetinir; al/sat kararı ayrı ve ertelenmiştir.

### L5 — ATK strateji kartı

`atk-strategy-card.schema.json` zaten `common_calendar`, `costs`, `mfe_mae`,
`minimum_symbols`, `parameter_neighbourhood` istiyor. Eksik olan şey
`common_calendar`'nin **doğrulanması**. Plan: `strategy_schema.py`'ye ek:

- `common_calendar == true` zorunlu.
- `split_dates` (takvim sabitli) alanı; `[0.6,0.2,0.2]` sırası denetimi.
- `horizons` yerine `horizon_profile` (tüm ufaklar + en iyi + komşu).
- `direction_symmetry_passed` alanı.
- `cost_adjusted_result` alanı.

### L6 — Replay + ekran

- `data_replay_contract` (closed bars only, confirmed pivots, HTF last completed
  bar as-of) korunur.
- Ekran: hisse + periyot seçimi → her bağlam kaynağı için "sonraki N mumda
  düşen/n + baz oran + dönem + n + veri yaşı". (`genel-baglam-sistemi.md`
  aşama 5.)

---

## 4. Zorunlu metodoloji düzeltmeler (ön koşul)

Bu üç düzeltme yapılmadan yeni ölçümün hiçbir sonucu "karşılaştırılabilir"
sayılmaz. `regime-conditioning` bunu kanıtladı.

### D1 — Ortak takvim kesimi

- Tek `train_end`, `validation_end`, `test_end` **takvim tarihi** her sembol için
  aynıdır (örn. 2026-07-01 / 2026-09-01 / veri sonu).
- `time_split` artık sembol sırasına göre rank **değil**, `ts_utc` ile belirtilir.
- Ölçüm çıktılarına `split_dates` ve `split_method=calendar` yazılır.
- `strategy_schema.py` bunu doğrular; sembol-bazlı bölme reddedilir.

### D2 — Maliyet ve kurumsal işlem

- Maliyet basamağı: `0 / 0.001 / 0.0025 / 0.005` (atk-process-contracts'tan).
- Bölünme/bölünme-sonrası sıçrama filtresi (`corporate_action_jump`).
- Brüt medyan yanında **net medyan** zorunlu.

### D3 — Yön simetrisi + küme + güç

- K2 geçemeyen aday raporlanmaz; `market_artifact` etiketi korunur.
- Hisse ve hafta küme testi zorunlu (bar sayısı bağımsızlık sayılmaz).
- Güç tablosu: "4h/1d'de etki yok" değil, "MDE X pp; daha küçüğü göremeziz".

---

## 5. Aşamalar, teslimler, kapılar

### S0 — Altyapı düzeltmeleri (ön koşul, 1 tur)

| Yapıt | Komut / dosya |
|---|---|
| Takvim kesimli yeniden bölme | `tools/measure_*` çıktılarında `split_method=calendar` |
| Maliyet + kurumsal işlem | `replayman/strategy_schema.py` + `tools/measure_*` |
| E03–E12 veri sözleşmesi | `tools/audit_data_contract` + `research/specs/data-contract.md` (E09 hariç kapatıldı; E09 veri günceliği sınırı) |

**Kabul:** en az bir ölçüm (örn. `cilt2` veya `research`) takvim kesimiyle
yeniden çalıştırılır ve "dönemler arası ters dönüşün artefakt olduğu" doğrulanır.

### S1 — Bağlam kayıt defteri

| Yapıt | Yol |
|---|---|
| Bağlam tanımları (dondurulmuş) | `research/specs/context-registry.json` |
| As-of etiketleme kodu | `replayman/context_labels.py` |
| Testler | `tests/test_context_labels.py` |

**Kabul:** her bağlam `known_at` doğrulanır; gelecek bara erişim testi geçer.

### S2 — Koşullu ölçüm v2

| Yapıt | Yol |
|---|---|
| Ölçüm aracı | `tools/measure_conditional.py` |
| Ham hücreler | `research/measurements/conditional/cells.csv.gz` |
| Denetim raporu | `.../conditional/audit.json` (FDR/null/küme/K2/güç) |

**Kabul:** Tüm hücreler L3'teki 8 denetimi geçer; `chance_like` oranı açıkça
raporlanır.

### S3 — Karar ledger + strateji kartları

| Yapıt | Yol |
|---|---|
| Disposition ledger | `research/measurements/conditional/decision-ledger.csv` |
| ATK kartları (adaylar) | `research/experiments/atk-rule-results/BR-ATK-xxx/` |
| Özet | `research/measurements/conditional/OZET.md` |

**Kabul:** Yalnız kapıları geçenler karta alınır; `context_required` ayrı
etiketlenir; hiçbir kart `validated` ilan edilmez (yoksa açıkça yazılır).

### S4 — Replay + ekran prototipi

| Yapıt | Yol |
|---|---|
| Replay protokolü | `replayman/replay.py` (mevcut) + yeni sözleşme doğrulayıcı |
| Ekran prototipi | `genel-baglam-sistemi.md` aşama 5 |

**Kabul:** `same` vs `post_open`, n, baz, dönem, veri yaşı ayrı görünür; tek
güven puanı yok.

---

## 6. ATK paketleriyle ilişki

| Plan aşaması | ATK paketi | Ne hızlandırır |
|---|---|---|
| S1 bağlam kayıt defteri | **P13** (döngü, çapraz piyasa, seans) | Rejim döngüsü ve XU100/GSPC/USDTRY/altın/Brent bağlamı |
| S2 koşullu ölçüm | **P16** (bütünleşik karar, sağlamlık) | Parametre komşuluğu, ortak takvim, sembol tutarlılığı |
| S3 karar ledger + kart | **P8** (strateji kartı), **P9** (risk/MFE-MAE) | `common_calendar`, `cost_stress`, `same_bar_ambiguity` |
| S4 replay/ekran | **P11** (replay/altyapı), **P12** (AI yetki) | Geleceği göstermeyen replay; AI sınırı |

---

## 7. Bu sistemin üretebileceği somut çıktılar

1. **Bağlam kartları:** "Bu hisse için volatilite rejimi düşükken X olayı sonrası
   N mumda XU100'aşırı medyan +x pp (n=…, net)." — sinyal değil, koşullu davranış.
2. **Aday ledger'ı:** hangi (bağlam, olay, ufuk) üçlüsünün hangi kapıları
   geçtiği; şu an için muhtemelen çoğu `chance_like`/`context_required`.
3. **Risk ekranı:** uzun pozisyon öncesi tarihsel bağlam (mevcut emtia/endeks
   veri setlerinin S1 etiketleriyle yeniden düzenlenmiş hâli).
4. **Yöntem düzeltmesi:** takvim kesimi sayesinde "dönem artefaktı" ile "gerçek
   etki" ayrılır — bu, tek başına projenin en değerli çıktısı olabilir.

---

## 8. Riskler ve sınırlar

- **Bağlam sonradan seçilme:** L1'de eksenler önceden dondurulur; ancak tam
  bağlam uzayı önceden dondurulamayacak kadar geniş. Açıkça keşifsel kalır.
- **Güç:** 1 yıllık arşivde 4h/1d'de MDE yüksek; "etki yok" iddia edilmez.
- **Kullanılmayan veri:** tahvil/faiz, temel, opsiyon, emir defteri →
  `external_data_required`.
- **Ürün zamanı:** ekran "tarihsel risk bağlamı"dır; gerçek zamanlı veri akışı
  ayrı aşama.

---

## 9. İlk adım (tek adım)

**S0/D1'i uygula:** `time_split`'i takvim kesimine çevir ve **tek bir ölçüm**
(örnek olarak `tools/measure_cilt2_multi_candles.py`) ile eski sembol-bazlı
bölmeyi yan yana koy. Çıktı: aynı hücrelerin iki bölme altındaki işaret/kararlılık
tablosu. Bu, "bağlamsallık gerçek mi, bölme artefaktı mı?" sorusunu tek turda
cevaplar ve sonraki tüm adımların güvenilirliğini belirler.

```bash
# mevcut (sembol-bazlı) — karşılaştırma için
.venv/bin/python -m tools.measure_cilt2_multi_candles --intervals 4h
# yeni (takvim) — D1 sonrası aynı komut, split_method=calendar
```

### S0 ilk sonuç (12 Aralık 2026)

Uygulandı: `replayman/time_split.py` + `tools/compare_time_splits.py`.
Karşılaştırma `attempts` ölçümü (112.790 olay) üzerinde:

| Ölçüm | Değer |
|---|---:|
| Hücre | 60 |
| Test işareti rank ≠ calendar | **19 / 60 = %31,7** |
| Rank kararlı (train→test) | 12 / 60 = %20 |
| Calendar kararlı | 9 / 60 = %15 |
| Rank kararlı, calendar kararsız | 7 |

**Okuma:** bölme yöntemi 60 hücrenin 19'unda test işaretini değiştiriyor; rank'ın
"kararlılığı" kısmen artefakt. Takvim düzeltmesi kararlılık üretmiyor ( %15 vs %20)
— etki gerçekten kararsız/rejim-güdümlü. Bu, bağlam-öncelikli sistemin gereklilik
gerekçesini doğrular. Ayrıntı:
[`research/measurements/time-split-comparison/README.md`](../measurements/time-split-comparison/README.md).

`strategy_schema.py` artık `common_calendar == true`, `split_dates` ve
`parameter_neighbourhood` doğruluyor.

### S1 sonuç (12 Aralık 2026)

- `research/specs/context-registry.json` — 10 bağlam, 8'i aktif; her biri
  dondurulmuş kaynak/bant/`known_at`. `session` (E03/E04) ve `htf_trend` (P7)
  `deferred`.
- `replayman/context_labels.py` — kayıt defterini yükler/çoaltır; as-of
  etiketleme; HTF için "tamamlanmış son bar" as-of.
- `tools/build_context_labels.py` — sembol/periyot etiket çıktısı.
- Test: 7 yeni test; toplam **123 test geçiyor**.

Örnek (BIST_ASELS 4h, 498 bar): `vol_regime` high=213 / normal=126 / low=80;
`market_dir` up=194 / down=159 / flat=125; `trend_strength` medium=197 /
weak=171 / strong=104. Çıktı:
`research/measurements/context-labels/BIST_ASELS_4h_labels.csv`.

### S2 sonuç (13 Aralık 2026)

Ön kayıt donduruldu: `research/specs/conditional-measurement-plan.json`
(birim: `bağlam × bant × olay × tez yönü × ufuk`, 8 bağlam, maliyet
`0/0.001/0.0025/0.005`). Araç: `tools/measure_conditional.py`.

İki olay tablosu, iki periyot kümesi, 100 hisse, 20 null permütasyon:

| Veri seti | Hücre | n≥100 | bar FDR q<0,05 | küme FDR q<0,05 | null bar (medyan/maks) | null küme (medyan/maks) |
|---|---:|---:|---:|---:|---:|---:|
| `book-batch1` (1h,4h) | 4.170 | 3.476 | **54** | 853 | 2.780 / 2.828 | 1.634 / 1.716 |
| `attempts` (1h,2h,4h,1d) | 5.192 | 3.394 | **0** | 680 | 2.471 / 2.526 | 1.061 / 1.144 |

Taban, olayların kendisi değil; aynı (periyot, bağlam, bant, dönem)
içindeki **olay olmayan barların** tez yönüne göre pozitif oranıdır
(`build_base_bars`). Bar testi, olay-oranı − taban-oranı; küme testi hisse
bazında aynı farkın t-testi + BH-FDR.

Bulgu: bar testinde gözlenen anlamlılık, null simülasyonundan **çok daha az**
(54 vs 2.780; 0 vs 2.471). Yani bu olay tablolarında "bağlam bandı içinde
olayın ayırt ediciliği" yok; daha önceki kitap-tablosu FDR bulguları, olaylar
arası yön ayrımına dayanıyordu. Küme testi hâlâ rastgeleliğin üstünde
değil (853/1.634; 680/1.061) ama hisse-bazında taban zayıf olduğu için
tek başına kapı sayılmaz.

Çıktılar: `research/measurements/conditional/` ve
`research/measurements/conditional-attempts/`.

### S3 sonuç (13 Aralık 2026)

Ledger: `tools/build_decision_ledger.py`; kapılar n≥100, küme≥10, küme
FDR q<0,05, maliyet 0,0025, K2 yön simetrisi; `validated` ek olarak
train/validation/test işaret tutarlılığı + ufuk komşuluğu.

| Veri seti | validated | context_required | chance_like | negative | örnek yetersiz |
|---|---:|---:|---:|---:|---:|
| `book-batch1` | **0** | 143 | 2.618 | 101 | 1.308 |
| `attempts` | **0** | 291 | 1.670 | 299 | 2.932 |

`context_required` hücrelerinin tamamı **test döneminde**; aynı hücrelerin
train/validation olanları `chance_like` veya `negative`. Yani tutarlılık
kapısı hiçbir hücreyi geçirmiyor. Kural gereği **kart üretilmedi**; kart
sözleşmesi (`research/specs/atk-strategy-card.schema.json`) ve replay
denetimleri (`replayman/replay_contract.py`, 8 test) hazır bekliyor.

### S4 sonuç (13 Aralık 2026)

- `replayman/replay_contract.py`: `closed_bars_only`, `confirmed_pivot`,
  HTF "tamamlanmış son bar", kimlik sütunları; kart doğrulayıcıları.
  `tests/test_replay_contract.py` — topllam **131 test geçiyor**.
- Ekran: `tools/build_context_screen.py` →
  `research/measurements/context-labels/<sembol>_<periyot>_screen.html`.
  Bağlam dağılımları + ledger özeti + son olaylar (same kapanış vs
  post_open sonraki açılış) + veri yaşı ayrı görünür; tek güven puanı yok,
  al/sat ifadesi yok.

### S5 — Veri sözleşmesi E03–E12 (13 Aralık 2026)

`tools/audit_data_contract.py` → `data/ohlcv/data_contract_audit.json` +
`research/specs/data-contract.md`. E09/E10 tanımsız kaldığı için veri
günceliğine ve vadeli rollover'a atandı.

| Madde | Durum | Özet |
|---|---|---|
| E03 seans takvimi | `pass` | 09:30–17:30 damgalı 9 saat, ardışık; öğle arası yok |
| E04 yarım gün/vadeli | `pass` | 4 bar: 19 Mar / 26 May / 28 Eki 2026; 7 bar: 20 Nis |
| E05 açık bar | `pass` | 2s/4s son bar partial bilinçli; 1s/native'de partial yok |
| E06 günlük karşılaştırma | `pass` | OHLC + eksik gün + split uyarlaması; split'siz BIST p95 ≈ %0,6; 7 split'li hisse uyarlama farkı |
| E07 kuyruk izolasyonu | `pass` | scope bazlı testler |
| E08 kalıcı erişim engeli | `pass` | `access_blocked_until` kaydı; yeni çalıştırma saygı gösteriyor |
| E09 veri günceliği | `warn` | son bar 13 Kasım 2026 (29 gün); canlı indirme bu ortamda yok |
| E10 vadeli rollover | `pass` | %5 eşikli sıçrama tespiti (Brent/WTI adayları) |
| E11 POINTS birimi | `pass` | endeks puanı; para birimi değil |
| E12 rapor garantisi | `pass` | atomik rapor yazımı (`os.replace`) |

Kod değişiklikleri: `replayman/report.py` (atomik yazım), `replayman/runner.py`
(kalıcı erişim engeli), `replayman/resample.py` (`daily_comparison` artık OHLC
+ eksik gün içeriyor). Test: **143 geçiyor** (`tests/test_data_contract.py`,
`tests/test_runner.py`, `tests/test_normalize_resample.py`).

---

## 10. Karar özeti

| Soru | Karar |
|---|---|
| Sistem birincil birim nedir? | (bağlam × olay × ufuk) hücresi |
| Zorunlu kapılar | ortak takvim, K2, küme, FDR, null, maliyet, komşuluk |
| Çıktı | Disposition ledger + bağlam ekranı (sinyal değil) |
| Ön koşul | S0 (takvim + maliyet + sözleşme) |
| İlk adım | Tek ölçümde iki bölmeyi yan yana çalıştırmak |
| Kapsam dışı | İşlem, emir, portföy, OB/FVG ana sistem, harici veri iddiaları |
