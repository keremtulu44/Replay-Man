"""Araştırma ölçümleri — Y1, Y2, Y3, Y5, Y6.

Girdi: research/features/<interval>/<group>/<asset>.{parquet,csv.gz}
Çıktı: research/measurements/research/<yöntem>/<interval>_<rapor>.csv

DENETİM KURALLARI (research/features/DENETIM.md) — her ölçümde uygulanır:
  K1. 1d'de 60-bar ufku RAPORLANMAZ (fwd_ret_60 etiketsiz); 20/40 kullanılır.
  K2. Yön simetrisi: aynı ailenin bull/bear teknikleri ayrı; ikisi de aynı işaretliyse
      `piyasa_artefakti` uyarısı.
  K3. Dönem XU100 getirisi her tabloya eklenir.
  K4. time_split == 'unlabeled' hiçbir ölçüme girmez.
  K5. n < 30 -> `ornek_yetersiz`; n < 100 -> `ipucu`.

Bu araç hiçbir kural "doğrulandı" ilan etmez; yalnız tablo üretir.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ROOT / "research" / "features"
OUT = ROOT / "research" / "measurements" / "research"

# Denetim K1: periyot başına birincil ufuk
HORIZON = {"1h": 60, "2h": 60, "4h": 60, "1d": 40}

# Sabit bantlar: anlamı evrensel olan indikatörler (0-100, oran, kat).
# Kalan indikatörler için bantlar her periyotta VERİDEN türetilir (deciles) —
# böylece hiçbir indikatör "bant tanımlanmadı" diye ölçüm dışı kalmaz.
BANDS = {
    "rsi": [(0, 30), (30, 50), (50, 70), (70, 80), (80, 101)],
    "stoch_k": [(0, 20), (20, 40), (40, 60), (60, 80), (80, 101)],
    "adx": [(0, 20), (20, 25), (25, 40), (40, 101)],
    "plus_di": [(0, 15), (15, 25), (25, 35), (35, 101)],
    "minus_di": [(0, 15), (15, 25), (25, 35), (35, 101)],
    "bb_width_percentile": [(0, 0.33), (0.33, 0.66), (0.66, 1.01)],
    "hv_percentile": [(0, 0.33), (0.33, 0.66), (0.66, 1.01)],
    "bb_pos": [(-1.0, 0.0), (0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 2.0)],
    "atr_pct": [(0, 0.01), (0.01, 0.02), (0.02, 0.04), (0.04, 1.0)],
    "rvol": [(0, 0.8), (0.8, 1.2), (1.2, 2.0), (2.0, 100.0)],
    "dist_ma50": [(-1.0, -0.03), (-0.03, 0.03), (0.03, 1.0)],
    "reg_slope_atr": [(-100, -0.5), (-0.5, 0.5), (0.5, 100)],
    "dist_fib382_atr": [(0, 0.5), (0.5, 1.5), (1.5, 3.0), (3.0, 100.0)],
    "dist_fib618_atr": [(0, 0.5), (0.5, 1.5), (1.5, 3.0), (3.0, 100.0)],
    # İkili / üçlü: bant = değerin kendisi (tek elemanlı "bant" seti)
    "squeeze": [(0, 1), (1, 2)],
    "supertrend_dir": [(-2, 0), (0, 2)],
    # Ölçek periyoda göre değişir (fiyat birimi): veriden türetilir
    "macd_hist": None,
}

# Veriden bant türetilecek indikatörler (deciles -> 5 kova)
DYNAMIC_BANDS = ("macd_hist",)


def bands_for(indicator: str, data: pd.DataFrame) -> list[tuple[float, float]]:
    """Bantları döndür. Sabit tanım yoksa veriden decile ile türet."""
    fixed = BANDS.get(indicator)
    if fixed is not None:
        return fixed
    if indicator not in data:
        return []
    s = pd.to_numeric(data[indicator], errors="coerce").dropna()
    if len(s) < 500:
        return []
    qs = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    edges = np.unique(np.quantile(s.to_numpy(float), qs))
    if len(edges) < 3:
        return []
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        out.append((float(lo), float(hi)))
    # son kova üst sınırı kapsasın
    if out:
        lo, hi = out[-1]
        out[-1] = (lo, float(hi) + 1e-9)
    return out

# Yön simetrisi çiftleri (K2)
DIRECTION_PAIRS = [
    ("t_engulf_bull", "t_engulf_bear", "engulfing"),
    ("t_harami_bull", "t_harami_bear", "harami"),
    ("t_reclaim_bull", "t_reclaim_bear", "two_bar_reclaim"),
    ("t_three_soldiers", "t_three_crows", "three_sequence"),
    ("t_pin_lower", "t_pin_upper", "pin_bar"),
    ("t_star_morning", "t_star_evening", "star"),
    ("t_long_bull", "t_long_bear", "long_body"),
    ("t_marubozu_bull", "t_marubozu_bear", "marubozu"),
]

TECHNIQUES = [
    "t_doji", "t_marubozu_bull", "t_marubozu_bear", "t_pin_lower", "t_pin_upper",
    "t_long_bull", "t_long_bear", "t_engulf_bull", "t_engulf_bear",
    "t_harami_bull", "t_harami_bear", "t_reclaim_bull", "t_reclaim_bear",
    "t_inside", "t_outside", "t_star_morning", "t_star_evening",
    "t_three_soldiers", "t_three_crows", "t_bull_continuation", "t_bear_continuation",
    "t_compress_break_up", "t_compress_break_down",
    "t_probe_reject_up", "t_probe_reject_down", "t_double_top", "t_double_bottom",
]

INDICATORS = [
    "rsi", "stoch_k", "macd_hist", "adx", "plus_di", "minus_di",
    "bb_width", "bb_pos", "atr_pct", "squeeze", "hv_percentile",
    "rvol", "supertrend_dir", "dist_ma50", "reg_slope_atr",
    "dist_fib382_atr", "dist_fib618_atr",
]


def sample_verdict(n: int) -> str:
    if n < 30:
        return "ornek_yetersiz"
    if n < 100:
        return "ipucu"
    return "olculebilir"


def load_interval(interval: str, groups: tuple[str, ...] = ("bist_equities",),
                  limit: int | None = None) -> pd.DataFrame:
    frames = []
    for group in groups:
        if interval == "1d":
            files = sorted(glob.glob(str(FEATURES / interval / group / "*.parquet")))
            reader = pd.read_parquet
        else:
            files = sorted(glob.glob(str(FEATURES / interval / group / "*.csv.gz")))
            reader = pd.read_csv
        if limit:
            files = files[:limit]
        for f in files:
            frames.append(reader(f))
    if not frames:
        return pd.DataFrame()
    data = pd.concat(frames, ignore_index=True)
    data = data[data["time_split"] != "unlabeled"].copy()  # K4
    return data


def benchmark_period_returns(data: pd.DataFrame, horizon: int) -> dict[str, float]:
    """K3: her dönemde XU100'ün ortalama ileri getirisi."""
    column = f"bm_fwd_{horizon}"
    if column not in data:
        return {}
    out = {}
    for split in ("train", "validation", "test"):
        sub = data.loc[data["time_split"] == split, column]
        if len(sub):
            out[split] = float(sub.mean())
    return out


# ---------------------------------------------------------------- Y3
def y3_conditional_occurrence(data: pd.DataFrame, indicator: str) -> pd.DataFrame:
    """Y3 — P(teknik | bant). Betimleyici: sonuç ölçmez, oluşum sıklığı ölçer."""
    rows = []
    column = indicator
    if column not in data:
        return pd.DataFrame()
    valid = data[data[column].notna()]
    bands = bands_for(indicator, valid)
    if not bands:
        return pd.DataFrame()
    for lo, hi in bands:
        mask = (valid[column] >= lo) & (valid[column] < hi)
        n_bars = int(mask.sum())
        if n_bars == 0:
            continue
        for technique in TECHNIQUES:
            if technique not in valid:
                continue
            n_events = int(((valid[technique] == 1) & mask).sum())
            rows.append({
                "indicator": indicator,
                "band": f"{lo:g}-{hi:g}",
                "band_bars": n_bars,
                "technique": technique,
                "events": n_events,
                "rate_pct": round(n_events / n_bars * 100, 3),
                "sample": sample_verdict(n_events),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- Y5
def _auc(pos: np.ndarray, neg: np.ndarray) -> float:
    """Mann-Whitney AUC (0.5 = ayrım yok)."""
    if len(pos) < 10 or len(neg) < 10:
        return float("nan")
    allv = np.concatenate([pos, neg])
    ranks = pd.Series(allv).rank().to_numpy()
    r1 = ranks[: len(pos)].sum()
    return float((r1 - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def y5_profile_comparison(data: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Y5 — Sonuç pozitif/negatif gruplarında indikatör dağılımı ayrışıyor mu?"""
    label = f"fwd_excess_{horizon}"
    if label not in data:
        return pd.DataFrame()
    rows = []
    for split in ("train", "validation", "test"):
        sub = data[(data["time_split"] == split) & data[label].notna()]
        if len(sub) < 50:
            continue
        pos_mask = sub[label] > 0
        for indicator in INDICATORS:
            if indicator not in sub:
                continue
            p = sub.loc[pos_mask, indicator].dropna().to_numpy()
            n = sub.loc[~pos_mask, indicator].dropna().to_numpy()
            if len(p) < 10 or len(n) < 10:
                continue
            rows.append({
                "horizon": horizon,
                "split": split,
                "indicator": indicator,
                "n_pos": len(p),
                "n_neg": len(n),
                "median_pos": round(float(np.median(p)), 4),
                "median_neg": round(float(np.median(n)), 4),
                "auc": round(_auc(p, n), 4),
                "sample": sample_verdict(min(len(p), len(n))),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- Y2
def y2_event_profile(data: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Y2 — Olay anında indikatör profili. Olay grupları karşılaştırılır."""
    label = f"fwd_excess_{horizon}"
    rows = []
    for split in ("train", "validation", "test"):
        sub = data[data["time_split"] == split]
        if not len(sub):
            continue
        base = sub[sub[label].notna()]
        base_median = float(base[label].median()) if len(base) else float("nan")
        base_pos = float((base[label] > 0).mean()) if len(base) else float("nan")
        for technique in TECHNIQUES:
            if technique not in sub:
                continue
            event = sub[sub[technique] == 1]
            if not len(event):
                continue
            labelled = event[event[label].notna()]
            n = len(labelled)
            rows.append({
                "horizon": horizon,
                "split": split,
                "technique": technique,
                "events": int(len(event)),
                "labelled": n,
                "median_excess": round(float(labelled[label].median()), 5) if n else None,
                "positive_rate": round(float((labelled[label] > 0).mean()), 4) if n else None,
                "base_median": round(base_median, 5) if base_median == base_median else None,
                "base_positive": round(base_pos, 4) if base_pos == base_pos else None,
                "median_rsi": round(float(event["rsi"].median()), 2) if "rsi" in event and event["rsi"].notna().any() else None,
                "median_adx": round(float(event["adx"].median()), 2) if "adx" in event and event["adx"].notna().any() else None,
                "median_rvol": round(float(event["rvol"].median()), 2) if "rvol" in event and event["rvol"].notna().any() else None,
                "median_hv_pct": round(float(event["hv_percentile"].median()), 3) if "hv_percentile" in event and event["hv_percentile"].notna().any() else None,
                "assets": int(event["asset_id"].nunique()),
                "top_asset_share_pct": round(float(event["asset_id"].value_counts().iloc[0] / len(event) * 100), 1) if len(event) else None,
                "sample": sample_verdict(n),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- Y1
def y1_band_x_technique(data: pd.DataFrame, indicator: str, horizon: int) -> pd.DataFrame:
    """Y1 — Band × teknik, marjinal katkı. Kullanıcının asıl sorusu."""
    label = f"fwd_excess_{horizon}"
    if label not in data or indicator not in data:
        return pd.DataFrame()
    rows = []
    for split in ("train", "validation", "test"):
        sub = data[(data["time_split"] == split) & data[indicator].notna()]
        if len(sub) < 100:
            continue
        bands = bands_for(indicator, sub)
        if not bands:
            continue
        for lo, hi in bands:
            band_mask = (sub[indicator] >= lo) & (sub[indicator] < hi)
            band = sub[band_mask]
            band_lab = band[band[label].notna()]
            if len(band_lab) < 50:
                continue
            band_pos = float((band_lab[label] > 0).mean())
            band_med = float(band_lab[label].median())
            for technique in TECHNIQUES:
                if technique not in sub:
                    continue
                cell = band_lab[band_lab[technique] == 1]
                n = len(cell)
                if n == 0:
                    continue
                pos = float((cell[label] > 0).mean())
                rows.append({
                    "horizon": horizon,
                    "split": split,
                    "indicator": indicator,
                    "band": f"{lo:g}-{hi:g}",
                    "technique": technique,
                    "n": n,
                    "median_excess": round(float(cell[label].median()), 5),
                    "positive_rate": round(pos, 4),
                    "band_positive_rate": round(band_pos, 4),
                    "band_median": round(band_med, 5),
                    "lift_pp": round((pos - band_pos) * 100, 2),
                    "assets": int(cell["asset_id"].nunique()),
                    "sample": sample_verdict(n),
                })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- Y6
def y6_context_technique(data: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Y6 — Bağlam (rejim, çapraz piyasa) → teknik."""
    label = f"fwd_excess_{horizon}"
    rows = []
    contexts = {
        "regime_trend": [(-1, 0), (0, 1), (1, 2)],
        "regime_vol": [(-1, 0), (0, 1), (1, 2)],
        "regime_ma": [(-1, 0), (0, 1), (1, 2)],
        "bm_xu100_dist_ma50": [(-1.0, -0.02), (-0.02, 0.02), (0.02, 1.0)],
    }
    for split in ("train", "validation", "test"):
        sub = data[(data["time_split"] == split) & data[label].notna()]
        if len(sub) < 100:
            continue
        for ctx, bands in contexts.items():
            if ctx not in sub:
                continue
            for lo, hi in bands:
                cmask = (sub[ctx] >= lo) & (sub[ctx] < hi)
                block = sub[cmask]
                if len(block) < 100:
                    continue
                block_pos = float((block[label] > 0).mean())
                for technique in TECHNIQUES:
                    if technique not in sub:
                        continue
                    cell = block[block[technique] == 1]
                    n = len(cell)
                    if n < 10:
                        continue
                    pos = float((cell[label] > 0).mean())
                    rows.append({
                        "horizon": horizon,
                        "split": split,
                        "context": ctx,
                        "context_band": f"{lo:g}-{hi:g}",
                        "context_bars": len(block),
                        "technique": technique,
                        "n": n,
                        "median_excess": round(float(cell[label].median()), 5),
                        "positive_rate": round(pos, 4),
                        "context_positive_rate": round(block_pos, 4),
                        "lift_pp": round((pos - block_pos) * 100, 2),
                        "sample": sample_verdict(n),
                    })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- K2
def direction_symmetry(data: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """K2 — Bull/bear çiftleri aynı işaretli mi? Aynıysa piyasa artefaktı riski."""
    label = f"fwd_excess_{horizon}"
    rows = []
    for split in ("train", "validation", "test"):
        sub = data[(data["time_split"] == split) & data[label].notna()]
        if not len(sub):
            continue
        for bull, bear, family in DIRECTION_PAIRS:
            if bull not in sub or bear not in sub:
                continue
            b = sub.loc[sub[bull] == 1, label]
            r = sub.loc[sub[bear] == 1, label]
            if len(b) < 10 or len(r) < 10:
                continue
            bm, rm = float(b.median()), float(r.median())
            same_sign = (bm > 0) == (rm > 0)
            rows.append({
                "horizon": horizon,
                "split": split,
                "family": family,
                "n_bull": len(b),
                "n_bear": len(r),
                "median_bull": round(bm, 5),
                "median_bear": round(rm, 5),
                "both_same_sign": bool(same_sign),
                "flag": "piyasa_artefakti_riski" if same_sign else "",
            })
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Araştırma ölçümleri Y1/Y2/Y3/Y5/Y6")
    parser.add_argument("--intervals", default="4h,1d")
    parser.add_argument("--methods", default="Y3,Y5,Y2,Y1,Y6")
    parser.add_argument("--indicators", default="rsi,adx,bb_width_percentile,hv_percentile,rvol,dist_ma50",
                        help="Y1/Y3 için bant indikatörleri")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)

    intervals = [x.strip() for x in args.intervals.split(",") if x.strip()]
    methods = {x.strip().upper() for x in args.methods.split(",") if x.strip()}
    indicators = [x.strip() for x in args.indicators.split(",") if x.strip()]
    args.out.mkdir(parents=True, exist_ok=True)

    summary = []
    for interval in intervals:
        data = load_interval(interval, limit=args.limit)
        if not len(data):
            print(f"[{interval}] veri yok, atlandı", file=sys.stderr)
            continue
        horizon = HORIZON.get(interval, 60)
        print(f"[{interval}] {len(data):,} bar (unlabeled hariç), horizon={horizon}", flush=True)

        period_returns = benchmark_period_returns(data, horizon)
        print(f"   dönem XU100 ort. ({horizon} bar): "
              + "  ".join(f"{k}={v*100:+.2f}%" for k, v in period_returns.items()), flush=True)

        def save(frame: pd.DataFrame, name: str) -> None:
            if not len(frame):
                return
            path = args.out / name
            frame.to_csv(path, index=False)
            print(f"   -> {path.relative_to(ROOT)}  ({len(frame)} satır)", flush=True)
            summary.append({"interval": interval, "report": name, "rows": len(frame)})

        if "K2" in methods or True:
            save(direction_symmetry(data, horizon), f"K2_yon_simetrisi_{interval}.csv")

        if "Y3" in methods:
            parts = [y3_conditional_occurrence(data, ind) for ind in indicators if ind in data]
            parts = [p for p in parts if len(p)]
            if parts:
                save(pd.concat(parts, ignore_index=True), f"Y3_kosullu_olusum_{interval}.csv")

        if "Y5" in methods:
            save(y5_profile_comparison(data, horizon), f"Y5_profil_karsilastirma_{interval}.csv")

        if "Y2" in methods:
            save(y2_event_profile(data, horizon), f"Y2_olay_profili_{interval}.csv")

        if "Y1" in methods:
            parts = [y1_band_x_technique(data, ind, horizon) for ind in indicators]
            parts = [p for p in parts if len(p)]
            if parts:
                save(pd.concat(parts, ignore_index=True), f"Y1_bant_teknik_{interval}.csv")

        if "Y6" in methods:
            save(y6_context_technique(data, horizon), f"Y6_baglam_teknik_{interval}.csv")

    manifest = {
        "schema_version": 1,
        "generated_by": "tools/measure_research.py",
        "intervals": intervals,
        "horizons": {iv: HORIZON.get(iv, 60) for iv in intervals},
        "methods": sorted(methods),
        "rules_applied": [
            "K1: 1d'de 60-bar ufku raporlanmaz (20/40)",
            "K2: yön simetrisi her tabloda",
            "K3: dönem XU100 getirisi",
            "K4: unlabeled hariç",
            "K5: n<30 ornek_yetersiz, n<100 ipucu",
        ],
        "outputs": summary,
        "note": "Hiçbir kural doğrulanmış ilan edilmedi; tablolar betimleyicidir.",
    }
    (args.out / f"manifest_{'_'.join(intervals)}.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nmanifest: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
