# Feature matrisi — toplu replay veri katmanı

**Durum: altyapı. Hiçbir ölçüm sonucu değildir. Bu dizindeki `.parquet` / `.csv.gz` dosyaları
git'e girmez (yeniden üretilebilir, ~460 MB). `manifest.json` sürümlüdür.**

Bu katman, `research/specs/indicator-technique-inventory.md` belgesindeki envanterin
**veri karşılığıdır**. Ölçüm (Y1/Y2/Y3/Y5/Y6) bu matrisin üzerinde yapılır; ölçüm kodu
matris üretildikten sonra yazılacaktır.

## Mevcut durum

| Periyot | Seri | Bar | Hacimli seri |
|---|---:|---:|---:|
| 1h | 125 | 379.861 | 110 |
| 2h | 125 | 94.123 | 110 |
| 4h | 125 | 54.281 | 110 |
| 1d | 125 | 29.856 | 107 |
| **Toplam** | **500** | **558.121** | — |

Kolon sayısı: **155** (1d prova), 1h/2h/4h aynı şema.

## Üretim

```bash
python3 -m venv .venv
.venv/bin/pip install pandas numpy pyarrow

# prova (yazmadan)
.venv/bin/python -m tools.build_feature_matrix --intervals 1d --dry-run --limit 3

# periyot periyot (manifest birleşir)
.venv/bin/python -m tools.build_feature_matrix --intervals 1d
.venv/bin/python -m tools.build_feature_matrix --intervals 1h,2h,4h --no-parquet
```

Süre: 1d ≈ 25 sn, 1h+2h+4h ≈ 7 dk.

## Kolon grupları

| Grup | Sayı | Örnek |
|---|---:|---|
| Ham fiyat | 5 | `open high low close volume` |
| Momentum | 8 | `rsi stoch_k stoch_d macd macd_hist rsi_divergence_bull/bear` |
| Trend | 14 | `sma20/50/200 ema20/50/200 adx plus_di minus_di supertrend tenkan kijun senkou_a/b` |
| Volatilite | 14 | `atr atr_pct bb_upper/lower/width/pos keltner_* squeeze hv20 hv_percentile` |
| Konum | 6 | `reg_slope_atr fib_382 fib_618 dist_fib382_atr` |
| Hacim | 5 | `rvol vwap avwap poc volume_available` |
| **Teknik** | **27** | `t_doji t_marubozu_* t_pin_* t_engulf_* t_harami_* t_star_* t_three_* t_compress_* t_probe_reject_* t_double_top/bottom` |
| Bağlam (rejim) | 7 | `regime_trend regime_ma regime_vol r20 dist_ma50 dow hour` |
| Bağlam (çapraz) | 24 | `bm_xu100_ret1/5/20/60 dist_ma50`, aynısı `brent`, `usdtry`, `xauusd` |
| Cilt 2 özellikleri | ~25 | `path_efficiency mean_overlap body_decay_ratio range_atr ...` |
| **Sonuç (etiket)** | **16** | `fwd_ret_5/20/40/60 fwd_mfe_* fwd_mae_* bm_fwd_* fwd_excess_*` |
| Kimlik | 5 | `group asset_id interval ts_utc time_split` |

## Sözleşmeler (test ile doğrulandı)

`tests/test_research_features.py` — 8 test:

1. **`fwd_*` sütunu feature matrisinde YOK** — sızıntı koruması
2. Yinelenen kolon yok
3. **Nedensellik:** seri 250. barda kesilip yeniden hesaplandığında ilk 250 barın
   feature'ları bit bit aynı. Yani hiçbir feature gelecek barı kullanmıyor.
4. `fwd_*` yalnız etiket: son bar NaN, ilk bar tanımlı
5. Hacimsiz seride `volume_available=0` ve `rvol` tamamen NaN
6. **`time_split` takvim bazlı** — train bitişi < validation bitişi
7. 3 barlı seri çökmüyor
8. Tüm `t_*` teknik sütunları ikili (0/1)

## Bilinen sınırlar

- **`time_split` artık takvim bazlı.** Eski ölçümlerdeki (ör. `cilt2-multi-candles`)
  sembol-sırası bölmesi kullanılmıyor. Bkz. `../measurements/regime-conditioning/`.
  Eski ve yeni sonuçlar doğrudan karşılaştırılamaz.
- **2h ve 4h, 1h'den türetilmiştir.** Dört periyotta aynı sonuç, dört bağımsız doğrulama
  değildir.
- **Hacim 110 seride** (bist_equities 100 + metals 5 + energy 2 + 3 diğer). Endeks (10),
  FX (2), global endeks (6) gruplarında `volume=0`, `volume_available=0`, `data_unsuitable`.
- **OB/FVG yok** (`deferred_ob_fvg`).
- `fib_*` ve `t_double_*` yalnız teyitli swing varsa hesaplanır; swing yoksa NaN/0.
- `bm_*` çapraz piyasa sütunları **as-of** birleştirilir (o anki son kapanış, ileri veri yok).
- 1h'de 379.861 bar × 155 kolon ≈ 254 MB (csv.gz). Tamamı yeniden üretilebilir.

## Denetim

Uçuş öncesi denetim: [`DENETIM.md`](DENETIM.md) — 7 denetim, 1 kritik hata bulundu ve
düzeltildi (horizon test dönemini yutuyordu; 1d'de test %100 etiketsizdi).

## Sıradaki adım (henüz yapılmadı)

Bu matris üzerinde **Y1, Y2, Y3, Y5, Y6** ölçümleri. Henüz hiçbir ölçüm çalıştırılmadı;
bu dizin sadece veri katmanıdır.
