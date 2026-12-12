"""Çoklu karşılaştırma denetimi — "kaç bulgu gerçekten ayakta kalıyor?"

tools/measure_research.py'nin ürettiği Y1 tablolarını alır ve şu soruları
sırayla sorar:

  1. Hücre sayısı ve ham p<0.05 sayısı ne? (çoklu karşılaştırma ölçeği)
  2. BH-FDR sonrası kaç hücre ayakta? (istatistiksel eşik)
  3. Sıfır simülasyonu: etiketleri barlar hâlinde blok-permüte et,
     aynı boru hattını çalıştır → "gerçek" sayı gürültüden ayrışıyor mu?
  4. Ayakta kalanların yön simetrisi geçiyor mu? (denetim K2)
  5. Küme bazlı test: bar sayısı değil, hisse/hafta sayısı bağımsız birim.

Kullanım:
    .venv/bin/python -m tools.audit_multiple_testing
    .venv/bin/python -m tools.audit_multiple_testing --nulls 40
"""
from __future__ import annotations

import argparse
import glob
import json
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

MEAS = Path("research/measurements/research")
FEATURES = Path("research/features")

TECHNIQUES = [
    "t_doji", "t_marubozu_bull", "t_marubozu_bear", "t_pin_upper", "t_pin_lower",
    "t_engulf_bull", "t_engulf_bear", "t_harami_bull", "t_harami_bear",
    "t_inside", "t_outside", "t_three_soldiers", "t_three_crows",
    "t_star_morning", "t_star_evening", "t_long_bull", "t_long_bear",
    "t_probe_reject_up", "t_probe_reject_down", "t_compress_break_up",
    "t_compress_break_down", "t_bull_continuation", "t_bear_continuation",
    "t_reclaim_bull", "t_reclaim_bear", "t_double_top", "t_double_bottom",
]

BANDS = {
    "rsi": [(0, 30), (30, 50), (50, 70), (70, 80), (80, 101)],
    "adx": [(0, 20), (20, 25), (25, 40), (40, 101)],
    "rvol": [(0, 0.8), (0.8, 1.2), (1.2, 2), (2, 100)],
    "hv_percentile": [(0, 0.33), (0.33, 0.66), (0.66, 1.01)],
    "bb_width_percentile": [(0, 0.33), (0.33, 0.66), (0.66, 1.01)],
    "dist_ma50": [(-1, -0.03), (-0.03, 0.03), (0.03, 1)],
}

OPPOSITE = {
    "t_marubozu_bull": "t_marubozu_bear",
    "t_marubozu_bear": "t_marubozu_bull",
    "t_bear_continuation": "t_bull_continuation",
    "t_bull_continuation": "t_bear_continuation",
    "t_engulf_bull": "t_engulf_bear",
    "t_engulf_bear": "t_engulf_bull",
    "t_harami_bull": "t_harami_bear",
    "t_harami_bear": "t_harami_bull",
    "t_pin_upper": "t_pin_lower",
    "t_pin_lower": "t_pin_upper",
    "t_three_soldiers": "t_three_crows",
    "t_three_crows": "t_three_soldiers",
    "t_star_morning": "t_star_evening",
    "t_star_evening": "t_star_morning",
    "t_long_bull": "t_long_bear",
    "t_long_bear": "t_long_bull",
    "t_reclaim_bull": "t_reclaim_bear",
    "t_reclaim_bear": "t_reclaim_bull",
    "t_double_top": "t_double_bottom",
    "t_double_bottom": "t_double_top",
    "t_compress_break_up": "t_compress_break_down",
    "t_compress_break_down": "t_compress_break_up",
    "t_probe_reject_up": "t_probe_reject_down",
    "t_probe_reject_down": "t_probe_reject_up",
    "t_bull_continuation": "t_bear_continuation",
}

HORIZON = {"1h": 60, "4h": 60, "1d": 40}


# ---------------------------------------------------------------- istatistik
def norm_sf(z):
    z = np.asarray(z, dtype=float)
    return 0.5 * (1.0 - np.vectorize(erf)(z / sqrt(2.0)))


def bh_fdr(p: np.ndarray) -> np.ndarray:
    """Benjamini–Hochberg q değerleri."""
    p = np.asarray(p, dtype=float)
    m = len(p)
    if m == 0:
        return p
    order = np.argsort(p)
    q = np.empty(m)
    prev = 1.0
    for i in range(m - 1, -1, -1):
        val = p[order[i]] * m / (i + 1)
        prev = min(prev, val)
        q[order[i]] = prev
    return q


def two_sided_p(pos: float, n: int, p0: float) -> float:
    if n <= 0 or not (0.0 < p0 < 1.0):
        return 1.0
    se = sqrt(p0 * (1.0 - p0) / n)
    if se <= 0:
        return 1.0
    return float(2.0 * norm_sf(abs((pos - p0) / se)))


def min_detectable_effect(p0: float, n: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """Tespit edilebilir en küçük lift (yüzde puan)."""
    z_a = 1.959964
    z_b = 0.841621
    return (z_a + z_b) * sqrt(p0 * (1.0 - p0) / max(n, 1)) * 100.0


# ---------------------------------------------------------------- 1) FDR
def fdr_on_y1() -> pd.DataFrame:
    rows = []
    for iv in HORIZON:
        path = MEAS / f"Y1_bant_teknik_{iv}.csv"
        if not path.exists():
            continue
        t = pd.read_csv(path)
        t = t[t["split"] == "test"].copy()
        if not len(t):
            continue
        t["p"] = [
            two_sided_p(float(pr), int(n), float(p0))
            for pr, n, p0 in zip(t["positive_rate"], t["n"], t["band_positive_rate"])
        ]
        t["periyot"] = iv
        rows.append(t)
    if not rows:
        return pd.DataFrame()
    A = pd.concat(rows, ignore_index=True)
    A["q"] = bh_fdr(A["p"].to_numpy())
    return A


# ---------------------------------------------------------------- 2) sıfır simülasyonu
def load_1h_test() -> pd.DataFrame:
    cols = ["time_split", "ts_utc", "asset_id", "fwd_excess_60"] + list(BANDS) + TECHNIQUES
    parts = []
    for f in sorted(glob.glob(str(FEATURES / "1h" / "bist_equities" / "*.csv.gz"))):
        d = pd.read_csv(f)
        keep = [c for c in cols if c in d.columns]
        d = d[keep].loc[:, lambda x: ~x.columns.duplicated()]
        parts.append(d[d["time_split"] == "test"])
    if not parts:
        return pd.DataFrame()
    D = pd.concat(parts, ignore_index=True)
    return D[D["fwd_excess_60"].notna()].reset_index(drop=True)


def build_cells(D: pd.DataFrame):
    cells = []
    for ind, bands in BANDS.items():
        if ind not in D.columns:
            continue
        for lo, hi in bands:
            bm = ((D[ind] >= lo) & (D[ind] < hi)).to_numpy()
            if bm.sum() < 50:
                continue
            for tech in TECHNIQUES:
                if tech not in D.columns:
                    continue
                m = bm & (D[tech] == 1).to_numpy()
                n = int(m.sum())
                if n < 50:
                    continue
                cells.append((bm, m, n, ind, f"{lo:g}-{hi:g}", tech))
    return cells


def score_cells(cells, y: np.ndarray) -> tuple[int, int]:
    ps = []
    for bm, m, n, *_ in cells:
        p0 = float((y[bm] > 0).mean())
        pos = float((y[m] > 0).mean())
        ps.append(two_sided_p(pos, n, p0))
    ps = np.asarray(ps)
    q = bh_fdr(ps)
    return int((ps < 0.05).sum()), int((q < 0.05).sum())


def null_simulation(D: pd.DataFrame, n_iter: int, block: int = 60) -> dict:
    cells = build_cells(D)
    y = D["fwd_excess_60"].to_numpy(float)
    obs_p, obs_q = score_cells(cells, y)
    rng = np.random.default_rng(7)
    N = len(y)
    qs, ps = [], []
    for _ in range(n_iter):
        nb = (N + block - 1) // block
        order = rng.permutation(nb)
        idx = np.concatenate([np.arange(i * block, min((i + 1) * block, N)) for i in order])
        p5, q5 = score_cells(cells, y[idx])
        ps.append(p5)
        qs.append(q5)
    qs = np.asarray(qs)
    ps = np.asarray(ps)
    return {
        "cells": len(cells),
        "bars": int(N),
        "observed_p05": obs_p,
        "observed_q05": obs_q,
        "null_q05_median": float(np.median(qs)),
        "null_q05_max": int(qs.max()),
        "null_p05_median": float(np.median(ps)),
        "null_p05_max": int(ps.max()),
        "signal_detected": bool(obs_q > qs.max()),
        "iterations": n_iter,
    }


# ---------------------------------------------------------------- 3) küme testi
def cluster_lift(df: pd.DataFrame, tech: str, label: str = "fwd_excess_60", min_events: int = 5):
    per = []
    for _, g in df.groupby("asset_id"):
        base = float((g[label] > 0).mean())
        m = g[g[tech] == 1]
        if len(m) < min_events:
            continue
        per.append(float((m[label] > 0).mean()) - base)
    per = np.asarray(per)
    if len(per) < 10:
        return None
    t = per.mean() / (per.std(ddof=1) / sqrt(len(per)))
    return {
        "kume": int(len(per)),
        "ort_lift_pp": round(float(per.mean()) * 100, 2),
        "sd_pp": round(float(per.std(ddof=1)) * 100, 2),
        "p": round(float(2.0 * norm_sf(abs(t))), 4),
        "pozitif_kume": int((per > 0).sum()),
    }


def weekly_lift(df: pd.DataFrame, tech: str, label: str = "fwd_excess_60", min_events: int = 15):
    T = df.copy()
    T["hafta"] = pd.to_datetime(T["ts_utc"], errors="coerce", utc=True).dt.tz_localize(None).dt.to_period("W")
    per = []
    for _, g in T.groupby("hafta"):
        base = float((g[label] > 0).mean())
        m = g[g[tech] == 1]
        if len(m) < min_events:
            continue
        per.append((float((m[label] > 0).mean()) - base) * 100.0)
    per = np.asarray(per)
    if len(per) < 5:
        return None
    t = per.mean() / (per.std(ddof=1) / sqrt(len(per)))
    return {
        "hafta": int(len(per)),
        "ort_lift_pp": round(float(per.mean()), 2),
        "sd_pp": round(float(per.std(ddof=1)), 2),
        "p": round(float(2.0 * norm_sf(abs(t))), 4),
        "negatif_hafta": int((per < 0).sum()),
        "degerler": [round(float(v), 1) for v in per],
    }


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nulls", type=int, default=20)
    ap.add_argument("--out", default=str(MEAS / "denetim_coklu_karsilastirma.json"))
    args = ap.parse_args()

    result: dict = {}

    print("=" * 96)
    print("1) HAM HÜCRE SAYISI ve FDR")
    print("=" * 96)
    A = fdr_on_y1()
    if len(A):
        sig = A[A["q"] < 0.05]
        print(f"  test edilen hücre      : {len(A)}")
        print(f"  ham p<0.05             : {(A['p'] < 0.05).sum()}  (saf şans beklentisi ~{len(A) * 0.05:.0f})")
        print(f"  FDR sonrası q<0.05     : {len(sig)}")
        print(f"  FDR sonrası q<0.10     : {(A['q'] < 0.10).sum()}")
        if len(sig):
            print("\n  AYAKTA KALANLAR:")
            s = sig.reindex(sig["lift_pp"].abs().sort_values(ascending=False).index)
            for _, r in s.iterrows():
                print(f"    {r['periyot']:3s} {r['indicator']:20s} {r['band']:11s} "
                      f"{r['technique']:22s} n={int(r['n']):5d} lift={r['lift_pp']:+6.2f}pp q={r['q']:.4f}")
        result["fdr"] = {
            "cells_tested": int(len(A)),
            "p05_raw": int((A["p"] < 0.05).sum()),
            "q05": int(len(sig)),
            "q10": int((A["q"] < 0.10).sum()),
            "survivors": s[["periyot", "indicator", "band", "technique", "n", "lift_pp", "q"]]
            .round(4).to_dict(orient="records") if len(sig) else [],
        }

    print()
    print("=" * 96)
    print("2) SIFIR SİMÜLASYONU (etiket blok-permütasyonu)")
    print("=" * 96)
    D = load_1h_test()
    if len(D):
        ns = null_simulation(D, args.nulls)
        print(f"  1h test: {ns['bars']} bar, {ns['cells']} hücre")
        print(f"  gerçek  : p<0.05={ns['observed_p05']:4d}  q<0.05={ns['observed_q05']:4d}")
        print(f"  null    : p<0.05 medyan={ns['null_p05_median']:.0f} (maks {ns['null_p05_max']})  "
              f"q<0.05 medyan={ns['null_q05_median']:.0f} (maks {ns['null_q05_max']})")
        print(f"  >>> sinyal: {'VAR' if ns['signal_detected'] else 'AYIRT EDILEMEZ'}")
        result["null_simulation"] = ns

        print()
        print("=" * 96)
        print("3) KÜME BAZLI TEST (tek bağımsız birim = hisse)")
        print("=" * 96)
        vals = {}
        for tech in ("t_marubozu_bull", "t_marubozu_bear",
                     "t_bear_continuation", "t_bull_continuation"):
            r = cluster_lift(D, tech)
            if r:
                vals[tech] = r
                print(f"  {tech:22s}: {r['kume']:3d} hisse | ort lift {r['ort_lift_pp']:+6.2f}pp | "
                      f"sd {r['sd_pp']:5.2f} | p={r['p']:.4f} | pozitif {r['pozitif_kume']}/{r['kume']}")
        result["cluster_asset"] = vals

        print()
        print("=" * 96)
        print("4) HAFTA KÜMESİ (test dönemi)")
        print("=" * 96)
        wv = {}
        for tech in ("t_marubozu_bull", "t_marubozu_bear"):
            r = weekly_lift(D, tech)
            if r:
                wv[tech] = r
                print(f"  {tech:22s}: {r['hafta']} hafta | ort {r['ort_lift_pp']:+6.2f}pp | "
                      f"sd {r['sd_pp']:5.2f} | p={r['p']:.4f} | negatif {r['negatif_hafta']}/{r['hafta']}")
                print(f"    haftalık: {r['degerler']}")
        result["cluster_week"] = wv

    print()
    print("=" * 96)
    print("5) GÜÇ ANALİZİ — 'bulgu yok' mu, 'güç yok' mu?")
    print("=" * 96)
    power = {}
    for iv in HORIZON:
        path = MEAS / f"Y1_bant_teknik_{iv}.csv"
        if not path.exists():
            continue
        t = pd.read_csv(path)
        t = t[t["split"] == "test"]
        t = t[t["n"] >= 100]
        if not len(t):
            continue
        p0 = float(t["band_positive_rate"].median())
        mde = float(np.median([min_detectable_effect(p0, int(n)) for n in t["n"]]))
        power[iv] = {"median_base": round(p0, 4), "median_n": int(t["n"].median()), "mde_pp": round(mde, 2)}
        print(f"  {iv}: medyan taban %{p0 * 100:.1f} | medyan n={int(t['n'].median()):5d} | "
              f"tespit edilebilir en küçük lift = {mde:5.1f}pp (n>=100 hücreler)")
    result["power"] = power

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"\nJSON: {out}")


if __name__ == "__main__":
    main()
