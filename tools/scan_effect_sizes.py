"""Etki büyüklüğü taraması — bantsız, tam kapsam.

Y1 "bant × teknik" der; bu araç bandı kaldırır ve daha temel soruyu sorar:

    "Bu teknik tek başına, bulunduğu bağlamdan BAĞIMSIZ olarak
     sonucu değiştiriyor mu?"

Her (periyot, indikatör, teknik) üçlüsü için bant içi karşılaştırma yapılır:
aynı indikatör bandındaki barlar arasında teknik VAR / YOK farkı. Böylece
indikatörün kendi etkisi çıkarılır, geriye tekniğin marjinal katkısı kalır.

  delta  = P(pozitif | bant ∧ teknik) − P(pozitif | bant ∧ ¬teknik)
  p      = iki oranlı z testi (havuzlanmış)
  assoc  = teknik oluşumu ile indikatör bandı ilişkili mi (χ², Cramér's V)
  direnç = kaç indikatörde aynı yön (0-17) — sağlamlık göstergesi
  yön    = bull/bear karşıtı ile karşılaştırma sonucu
  güç    = tespit edilebilir en küçük delta

Ayrıca her periyot için "en iyi delta" tablosu ve FDR'lı özet üretir.

Kullanım:
    .venv/bin/python -m tools.scan_effect_sizes --intervals 1h,2h,4h,1d
"""

from __future__ import annotations

import argparse
import glob
import json
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ROOT / "research" / "features"
OUT = ROOT / "research" / "measurements" / "research"

HORIZON = {"1h": 60, "2h": 60, "4h": 60, "1d": 40}

# Ölçekten bağımsız: deciles ile 5 kova. Sabit bant yok.
N_BUCKETS = 5
MIN_BAND_BARS = 200
MIN_CELL = 30

INDICATORS = [
    "rsi", "stoch_k", "macd_hist", "adx", "plus_di", "minus_di",
    "bb_width", "bb_width_percentile", "bb_pos", "atr_pct", "squeeze",
    "hv_percentile", "rvol", "supertrend_dir", "dist_ma50",
    "reg_slope_atr", "dist_fib382_atr", "dist_fib618_atr",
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

OPPOSITE = {
    "t_marubozu_bull": "t_marubozu_bear", "t_marubozu_bear": "t_marubozu_bull",
    "t_bull_continuation": "t_bear_continuation", "t_bear_continuation": "t_bull_continuation",
    "t_engulf_bull": "t_engulf_bear", "t_engulf_bear": "t_engulf_bull",
    "t_harami_bull": "t_harami_bear", "t_harami_bear": "t_harami_bull",
    "t_pin_upper": "t_pin_lower", "t_pin_lower": "t_pin_upper",
    "t_three_soldiers": "t_three_crows", "t_three_crows": "t_three_soldiers",
    "t_star_morning": "t_star_evening", "t_star_evening": "t_star_morning",
    "t_long_bull": "t_long_bear", "t_long_bear": "t_long_bull",
    "t_reclaim_bull": "t_reclaim_bear", "t_reclaim_bear": "t_reclaim_bull",
    "t_double_top": "t_double_bottom", "t_double_bottom": "t_double_top",
    "t_compress_break_up": "t_compress_break_down", "t_compress_break_down": "t_compress_break_up",
    "t_probe_reject_up": "t_probe_reject_down", "t_probe_reject_down": "t_probe_reject_up",
}


def norm_sf(z):
    z = np.asarray(z, float)
    return 0.5 * (1.0 - np.vectorize(erf)(z / sqrt(2.0)))


def bh_fdr(p):
    p = np.asarray(p, float)
    m = len(p)
    if m == 0:
        return p
    order = np.argsort(p)
    q = np.empty(m)
    prev = 1.0
    for i in range(m - 1, -1, -1):
        prev = min(prev, p[order[i]] * m / (i + 1))
        q[order[i]] = prev
    return q


def two_prop_z(k1, n1, k2, n2):
    """İki oran z testi (havuzlanmış)."""
    if n1 <= 0 or n2 <= 0:
        return np.nan
    p1 = k1 / n1
    p2 = k2 / n2
    pool = (k1 + k2) / (n1 + n2)
    se = sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
    if se <= 0:
        return np.nan
    return (p1 - p2) / se


def mde_two_prop(p0, n1, n2):
    """Tespit edilebilir en küçük oran farkı (pp), %80 güç."""
    if n1 <= 0 or n2 <= 0:
        return np.nan
    return (1.959964 + 0.841621) * sqrt(p0 * (1 - p0) * (1 / n1 + 1 / n2)) * 100


def cramers_v(table: np.ndarray) -> float:
    """χ²'ye dayalı Cramér's V (2×k). Bağımsızlık: 0."""
    table = np.asarray(table, float)
    total = table.sum()
    if total <= 0:
        return np.nan
    row = table.sum(axis=1, keepdims=True)
    col = table.sum(axis=0, keepdims=True)
    expected = row @ col / total
    with np.errstate(divide="ignore", invalid="ignore"):
        chi2 = np.nansum(np.where(expected > 0, (table - expected) ** 2 / expected, 0.0))
    k = min(table.shape) - 1
    if k <= 0:
        return np.nan
    return float(sqrt(chi2 / (total * k)))


def load_interval(interval: str, columns: list[str]) -> pd.DataFrame:
    if interval == "1d":
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.parquet")))
        reader = pd.read_parquet
    else:
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.csv.gz")))
        reader = pd.read_csv
    frames = []
    for f in files:
        d = reader(f)
        keep = [c for c in columns if c in d.columns]
        d = d[keep].loc[:, lambda x: ~x.columns.duplicated()]
        d = d[d["time_split"] != "unlabeled"]  # K4
        frames.append(d)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def scan(interval: str) -> tuple[pd.DataFrame, dict]:
    horizon = HORIZON[interval]
    label = f"fwd_excess_{horizon}"
    columns = ["time_split", "asset_id", label] + INDICATORS + TECHNIQUES
    D = load_interval(interval, columns)
    if not len(D):
        return pd.DataFrame(), {}
    D = D[D[label].notna()].reset_index(drop=True)

    info = {
        "interval": interval,
        "horizon": horizon,
        "bars": int(len(D)),
        "assets": int(D["asset_id"].nunique()) if "asset_id" in D else 0,
        "splits": {k: int(v) for k, v in D["time_split"].value_counts().items()},
    }

    rows = []
    for split in ("train", "validation", "test"):
        S = D[D["time_split"] == split]
        if len(S) < 500:
            continue
        base = float((S[label] > 0).mean())

        for ind in INDICATORS:
            if ind not in S.columns:
                continue
            col = pd.to_numeric(S[ind], errors="coerce")
            if col.notna().sum() < MIN_BAND_BARS:
                continue
            edges = np.unique(np.quantile(col.dropna().to_numpy(float),
                                          np.linspace(0, 1, N_BUCKETS + 1)))
            if len(edges) < 3:
                continue

            for bi in range(len(edges) - 1):
                lo, hi = float(edges[bi]), float(edges[bi + 1])
                # son kova üst sınırı kapsasın
                bmask = (col >= lo) & ((col <= hi) if bi == len(edges) - 2 else (col < hi))
                nb = int(bmask.sum())
                if nb < MIN_BAND_BARS:
                    continue
                bl = S.loc[bmask, label]
                if len(bl) < MIN_BAND_BARS:
                    continue
                band_base = float((bl > 0).mean())

                for tech in TECHNIQUES:
                    if tech not in S.columns:
                        continue
                    tm = S[tech] == 1
                    with_t = int((bmask & tm).sum())
                    without_t = int((bmask & ~tm).sum())
                    if with_t < MIN_CELL or without_t < MIN_CELL:
                        continue

                    k1 = int(((S.loc[bmask & tm, label] > 0)).sum())
                    k2 = int(((S.loc[bmask & ~tm, label] > 0)).sum())
                    z = two_prop_z(k1, with_t, k2, without_t)
                    if not np.isfinite(z):
                        continue

                    # teknik oluşumu band ile ilişkili mi?
                    tab = np.array([[with_t, without_t],
                                    [int((~bmask & tm).sum()), int((~bmask & ~tm).sum())]], float)
                    assoc = cramers_v(tab)

                    rows.append({
                        "interval": interval,
                        "split": split,
                        "indicator": ind,
                        "bucket": f"{lo:.4g}-{hi:.4g}",
                        "band_bars": nb,
                        "technique": tech,
                        "n_with": with_t,
                        "n_without": without_t,
                        "p_with": round(k1 / with_t, 4),
                        "p_without": round(k2 / without_t, 4),
                        "delta_pp": round((k1 / with_t - k2 / without_t) * 100, 2),
                        "z": round(float(z), 3),
                        "p": float(2 * norm_sf(abs(z))),
                        "assoc_v": round(float(assoc), 4) if np.isfinite(assoc) else np.nan,
                        "mde_pp": round(mde_two_prop(band_base, with_t, without_t), 2),
                        "band_base": round(band_base, 4),
                        "base": round(base, 4),
                    })

    R = pd.DataFrame(rows)
    if len(R):
        R["q"] = bh_fdr(R["p"].to_numpy())
        # K5: n<30 ornek_yetersiz (tarama MIN_CELL=30 oldugu icin olusmaz),
        #     n<100 ipucu, ustu olculebilir
        R["sample"] = np.where(R["n_with"] < 100, "ipucu", "olculebilir")
    info["cells"] = int(len(R))
    return R, info, D


def robustness(R: pd.DataFrame) -> pd.DataFrame:
    """Teknik bazında: kaç indikatörde aynı yön + kaç hücre FDR'yi geçti."""
    if not len(R):
        return pd.DataFrame()
    out = []
    for (iv, tech), g in R.groupby(["interval", "technique"]):
        t = g[g["split"] == "test"]
        if not len(t):
            continue
        sgn = np.sign(t["delta_pp"])
        if not len(sgn):
            continue
        # yön tutarlılığı: en sık görülen işaretin payı
        share = max((sgn > 0).mean(), (sgn < 0).mean())
        main_sign = 1 if (sgn > 0).mean() >= (sgn < 0).mean() else -1
        same = int((sgn == main_sign).sum())
        out.append({
            "interval": iv,
            "technique": tech,
            "hucre": int(len(t)),
            "ayni_yon": same,
            "yol_share": round(float(share), 3),
            "ort_delta": round(float(t["delta_pp"].mean()), 2),
            "medyan_delta": round(float(t["delta_pp"].median()), 2),
            "q05": int((t["q"] < 0.05).sum()),
            "q05_n100": int(((t["q"] < 0.05) & (t["n_with"] >= 100)).sum()),
            "n_with_toplam": int(t["n_with"].sum()),
            "karsit": OPPOSITE.get(tech, ""),
        })
    return pd.DataFrame(out).sort_values(["interval", "q05", "ayni_yon"], ascending=[True, False, False])


# ---------------------------------------------------------------- sıfır simülasyonu
def null_counts(D: pd.DataFrame, interval: str, n_iter: int = 10) -> dict:
    """Etiketleri barlar hâlinde blok-permüte et, aynı taramayı çalıştır.

    Maske yapısı (hangi bar hangi bantta, hangi teknik var) korunur; yalnız
    sonuç etiketi karıştırılır. Böylece "teknik ile sonuç ilişkisi yok"
    dünyasında kaç hücrenin FDR'yi geçtiği ölçülür.
    """
    label = f"fwd_excess_{HORIZON[interval]}"
    if label not in D:
        return {}
    y = D[label].to_numpy(float)
    N = len(y)

    # hücreleri önceden kur
    cells = []
    for split in ("test",):
        S = D[D["time_split"] == split]
        if len(S) < 500:
            continue
        for ind in INDICATORS:
            if ind not in S.columns:
                continue
            col = pd.to_numeric(S[ind], errors="coerce")
            if col.notna().sum() < MIN_BAND_BARS:
                continue
            edges = np.unique(np.quantile(col.dropna().to_numpy(float),
                                          np.linspace(0, 1, N_BUCKETS + 1)))
            if len(edges) < 3:
                continue
            for bi in range(len(edges) - 1):
                lo, hi = float(edges[bi]), float(edges[bi + 1])
                bmask = (col >= lo) & ((col <= hi) if bi == len(edges) - 2 else (col < hi))
                nb = int(bmask.sum())
                if nb < MIN_BAND_BARS:
                    continue
                for tech in TECHNIQUES:
                    if tech not in S.columns:
                        continue
                    with_t = int((bmask & (S[tech] == 1)).sum())
                    without_t = int((bmask & ~(S[tech] == 1)).sum())
                    if with_t < MIN_CELL or without_t < MIN_CELL:
                        continue
                    cells.append((S.index[bmask & (S[tech] == 1)].to_numpy(),
                                  S.index[bmask & ~(S[tech] == 1)].to_numpy()))
    if not cells:
        return {}

    def count(ys: np.ndarray) -> int:
        ps = []
        for idx1, idx2 in cells:
            k1 = int((ys[idx1] > 0).sum())
            k2 = int((ys[idx2] > 0).sum())
            z = two_prop_z(k1, len(idx1), k2, len(idx2))
            ps.append(1.0 if not np.isfinite(z) else float(2 * norm_sf(abs(z))))
        ps = np.asarray(ps)
        return int((bh_fdr(ps) < 0.05).sum())

    obs = count(y)
    rng = np.random.default_rng(42)
    block = 60 if interval != "1d" else 20
    nulls = []
    for _ in range(n_iter):
        nb = (N + block - 1) // block
        order = rng.permutation(nb)
        perm = np.concatenate([np.arange(i * block, min((i + 1) * block, N)) for i in order])
        nulls.append(count(y[perm]))
    nulls = np.asarray(nulls)
    return {
        "interval": interval,
        "cells": len(cells),
        "observed_q05": obs,
        "null_median": float(np.median(nulls)),
        "null_max": int(nulls.max()),
        "iterations": n_iter,
        "signal_detected": bool(obs > nulls.max()),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--intervals", default="1h,2h,4h,1d")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--null-iters", type=int, default=10)
    args = ap.parse_args()
    null_iters = args.null_iters

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    intervals = [x.strip() for x in args.intervals.split(",") if x.strip()]

    allR, allinfo, frames = [], {}, {}
    for iv in intervals:
        print(f"[{iv}] taranıyor...", flush=True)
        R, info, D = scan(iv)
        if len(R):
            allR.append(R)
            allinfo[iv] = info
            frames[iv] = D
            print(f"  {info['bars']:,} bar · {info['assets']} hisse · {info['cells']:,} hücre", flush=True)
        else:
            print("  veri yok / hücre üretilemedi", flush=True)

    if not allR:
        print("Tarama boş.")
        return

    R = pd.concat(allR, ignore_index=True)
    R.to_csv(outdir / "ETKI_tarama.csv", index=False)
    print(f"\nToplam {len(R):,} hücre -> ETKI_tarama.csv")

    rb = robustness(R)
    if len(rb):
        rb.to_csv(outdir / "ETKI_saglamlik.csv", index=False)
        print("\n" + "=" * 96)
        print("SAĞLAMLIK — teknik bazında, test dönemi")
        print("=" * 96)
        for iv in intervals:
            g = rb[(rb["interval"] == iv) & (rb["q05"] > 0)].head(8)
            if not len(g):
                s = rb[rb["interval"] == iv].head(5)
                print(f"\n[{iv}] FDR geçen yok. En tutarlı yön:")
                if len(s):
                    print(s[["technique", "hucre", "ayni_yon", "ort_delta", "q05"]]
                          .to_string(index=False))
                continue
            print(f"\n[{iv}] FDR q<0,05 geçen teknikler:")
            print(g[["technique", "hucre", "ayni_yon", "ort_delta", "q05", "n_with_toplam"]]
                  .to_string(index=False))

        print("\n" + "=" * 96)
        print("TEST DÖNEMİ — FDR q<0,05, |delta| en büyük 15")
        print("=" * 96)
        sig = R[(R["split"] == "test") & (R["q"] < 0.05)].copy()
        sig["absd"] = sig["delta_pp"].abs()
        if len(sig):
            top = sig.sort_values("absd", ascending=False).head(15)
            print(top[["interval", "indicator", "bucket", "technique", "n_with",
                       "delta_pp", "q", "mde_pp", "assoc_v", "sample"]].round(3).to_string(index=False))
        else:
            print("  (yok)")
        print(f"\nTEST'te FDR q<0,05: {len(sig)} / {len(R[R['split'] == 'test'])} hücre")
        print(f"Beklenen saf şans: ~0")

    # sıfır simülasyonu — bulgular gürültüden ayrışıyor mu?
    print("\n" + "=" * 96)
    print("SIFIR SİMÜLASYONU (etiket blok-permütasyonu, tarama maskeleri sabit)")
    print("=" * 96)
    nulllist = []
    for iv in intervals:
        if iv not in frames:
            continue
        r = null_counts(frames[iv], iv, n_iter=null_iters)
        if r:
            nulllist.append(r)
            flag = "SİNYAL VAR" if r["signal_detected"] else "GÜRÜLTÜ ARALIĞINDA"
            print(f"  {iv}: gerçek q<0,05={r['observed_q05']:3d} | null medyan={r['null_median']:.0f} "
                  f"(maks {r['null_max']}) | {flag}")
    if nulllist:
        (outdir / "ETKI_sifir.json").write_text(
            json.dumps(nulllist, indent=2, ensure_ascii=False))
        print("  -> ETKI_sifir.json")

    (outdir / "ETKI_manifest.json").write_text(
        json.dumps(allinfo, indent=2, ensure_ascii=False))
    print(f"\nETKI_manifest.json yazıldı ({len(allinfo)} periyot)")


if __name__ == "__main__":
    main()
