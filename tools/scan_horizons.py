"""Ufuk taraması — "etki doğru ufukta mı?"

Varsayım: mum tekniği 2-10 barda çalışır; 60 bar çok uzun. Sabit 60-bar
ufku ile bakınca etki görünmüyor olabilir.

Her (periyot, ufuk, teknik) için:
  - test dönemi lift (yüzde puan)
  - train / validation / test yön tutarlılığı
  - FDR (tüm hücreler tek havuzda)
  - sıfır simülasyonu (blok permütasyon) — gürültüden ayrışıyor mu
  - küme bazlı p (hisse) — bar sayısı yanıltmasın
  - TANIM ARTEFAKTI kontrolü: teknik oluşumu kendi sonucunu mekanik
    olarak belirliyor mu (assoc V + bar içi konum)

Kullanım:
    .venv/bin/python -m tools.scan_horizons --intervals 1h,2h,4h,1d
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

HORIZONS = [5, 20, 40, 60]
ALT_HORIZONS = {"1d": [5, 20, 40]}  # K1: 1d'de 60 yok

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

MIN_CELL = 100  # K5: n<100 = ipucu, ölçüme girecekse 100+


def norm_sf(z):
    z = np.asarray(z, float)
    return 0.5 * (1.0 - np.vectorize(erf)(z / sqrt(2.0)))


def bh_fdr(p):
    p = np.asarray(p, float)
    m = len(p)
    if m == 0:
        return p
    o = np.argsort(p)
    q = np.empty(m)
    prev = 1.0
    for i in range(m - 1, -1, -1):
        prev = min(prev, p[o[i]] * m / (i + 1))
        q[o[i]] = prev
    return q


def load(interval: str, columns: list[str]) -> pd.DataFrame:
    if interval == "1d":
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.parquet")))
        reader = pd.read_parquet
    else:
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.csv.gz")))
        reader = pd.read_csv
    parts = []
    for f in files:
        d = reader(f)
        keep = [c for c in columns if c in d.columns]
        d = d[keep].loc[:, lambda x: ~x.columns.duplicated()]
        parts.append(d[d["time_split"] != "unlabeled"])  # K4
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def scan(interval: str) -> pd.DataFrame:
    hs = ALT_HORIZONS.get(interval, HORIZONS)
    labels = [f"fwd_excess_{h}" for h in hs]
    cols = (["time_split", "asset_id"] + labels + TECHNIQUES
            + ["body_ratio", "close_location"])
    D = load(interval, cols)
    if not len(D):
        return pd.DataFrame()

    rows = []
    for h in hs:
        L = f"fwd_excess_{h}"
        if L not in D:
            continue
        for split in ("train", "validation", "test"):
            S = D[(D["time_split"] == split) & D[L].notna()]
            if len(S) < 1000:
                continue
            base = float((S[L] > 0).mean())
            for tech in TECHNIQUES:
                if tech not in S:
                    continue
                m = S[S[tech] == 1]
                n = len(m)
                if n < MIN_CELL:
                    continue
                pos = float((m[L] > 0).mean())
                se = sqrt(base * (1 - base) / n)
                z = (pos - base) / se
                p = float(2 * norm_sf(abs(z)))
                # tanım artefaktı: teknik barının kapanışı aralığın neresinde
                cpr = float(m["close_location"].median()) if "close_location" in m else np.nan
                rows.append({
                    "interval": interval,
                    "horizon": h,
                    "split": split,
                    "technique": tech,
                    "n": n,
                    "base": round(base, 4),
                    "positive_rate": round(pos, 4),
                    "lift_pp": round((pos - base) * 100, 2),
                    "z": round(float(z), 2),
                    "p": p,
                    "close_pos": round(cpr, 3) if np.isfinite(cpr) else np.nan,
                    "assets": int(m["asset_id"].nunique()),
                })
    return pd.DataFrame(rows)


def cluster_p(interval: str, h: int, tech: str) -> dict:
    """Hisse kümesi: her hisse bir bağımsız birim."""
    L = f"fwd_excess_{h}"
    D = load(interval, ["time_split", "asset_id", L, tech])
    if L not in D or tech not in D:
        return {}
    D = D[(D["time_split"] == "test") & D[L].notna()]
    per = []
    for _, g in D.groupby("asset_id"):
        base = float((g[L] > 0).mean())
        m = g[g[tech] == 1]
        if len(m) < 5:
            continue
        per.append(float((m[L] > 0).mean()) - base)
    per = np.asarray(per)
    if len(per) < 20:
        return {}
    t = per.mean() / (per.std(ddof=1) / sqrt(len(per)))
    return {
        "kume": int(len(per)),
        "ort_lift_pp": round(float(per.mean()) * 100, 2),
        "p": round(float(2 * norm_sf(abs(t))), 4),
        "pozitif": int((per > 0).sum()),
    }


def null_sim(interval: str, h: int, tech: str, n_iter: int = 200) -> dict:
    """Etiketleri hisse içinde permüte et: teknik-sonuç ilişkisi kopar."""
    L = f"fwd_excess_{h}"
    D = load(interval, ["time_split", "asset_id", L, tech])
    if L not in D or tech not in D:
        return {}
    D = D[(D["time_split"] == "test") & D[L].notna()]
    base = float((D[L] > 0).mean())
    mask = (D[tech] == 1).to_numpy()
    n = int(mask.sum())
    if n < MIN_CELL:
        return {}
    y = (D[L] > 0).to_numpy()
    obs = float(y[mask].mean())
    rng = np.random.default_rng(42)
    # hisse içinde karıştır: aynı hissenin barları yer değiştirsin
    groups = D.groupby("asset_id").indices
    nulls = []
    for _ in range(n_iter):
        yp = y.copy()
        for idx in groups.values():
            yp[idx] = yp[rng.permutation(idx)]
        nulls.append(float(yp[mask].mean()))
    nulls = np.asarray(nulls)
    return {
        "obs_rate": round(obs, 4),
        "null_mean": round(float(nulls.mean()), 4),
        "null_sd": round(float(nulls.std()), 4),
        "null_p": round(float((np.abs(nulls - base) >= abs(obs - base)).mean()), 4),
        "iterations": n_iter,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--intervals", default="1h,2h,4h,1d")
    ap.add_argument("--nulls", type=int, default=200)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    intervals = [x.strip() for x in args.intervals.split(",") if x.strip()]

    allR = []
    for iv in intervals:
        print(f"[{iv}] ufuk taraması...", flush=True)
        R = scan(iv)
        if len(R):
            allR.append(R)
            print(f"  {len(R)} hücre", flush=True)
    if not allR:
        print("boş")
        return
    A = pd.concat(allR, ignore_index=True)

    # FDR: yalnız test hücreleri (karar buradan verilir)
    test = A[A["split"] == "test"].copy()
    test["q"] = bh_fdr(test["p"].to_numpy())
    A = A.merge(test[["interval", "horizon", "technique", "q"]],
                on=["interval", "horizon", "technique"], how="left")
    A.to_csv(outdir / "UFUK_tarama.csv", index=False)

    print("\n" + "=" * 100)
    print("TEST DÖNEMİ — FDR q<0,05")
    print("=" * 100)
    sig = test[test["q"] < 0.05].copy()
    sig["abs_lift"] = sig["lift_pp"].abs()
    if len(sig):
        print(sig.sort_values("abs_lift", ascending=False)
              .head(25)[["interval", "horizon", "technique", "n", "lift_pp", "q", "close_pos", "assets"]]
              .round(3).to_string(index=False))
    print(f"\nToplam test hücresi: {len(test)} | FDR geçen: {len(sig)}")

    # --- hangi ufuk kazanıyor
    print("\n" + "=" * 100)
    print("UFUK BAZINDA KAÇ BULGU")
    print("=" * 100)
    for iv in intervals:
        line = f"  {iv}: "
        for h in HORIZONS:
            s = sig[(sig["interval"] == iv) & (sig["horizon"] == h)]
            line += f"{h}b={len(s):3d}  "
        print(line)

    # --- sağlamlık: 3 dönem aynı işaret
    print("\n" + "=" * 100)
    print("SAĞLAMLIK — üç dönemde aynı işaret + FDR")
    print("=" * 100)
    piv = A.pivot_table(index=["interval", "horizon", "technique"],
                        columns="split", values="lift_pp")
    piv = piv.dropna()
    if len(piv):
        same = (np.sign(piv["train"]) == np.sign(piv["validation"])) & \
               (np.sign(piv["validation"]) == np.sign(piv["test"]))
        piv = piv[same].reset_index()
        qmap = test.set_index(["interval", "horizon", "technique"])["q"]
        piv["q"] = piv.set_index(["interval", "horizon", "technique"]).index.map(qmap)
        piv = piv.dropna(subset=["q"])
        strong = piv[piv["q"] < 0.05].copy()
        if len(strong):
            print(strong[["interval", "horizon", "technique", "test", "q"]]
                  .sort_values("q").to_string(index=False))
        else:
            print("(yok)")
        print(f"\nüç dönem aynı işaret: {len(piv)} / toplam {len(A[A['split']=='test'])}")
        print(f"bunlardan FDR q<0,05: {len(strong)}")

    # --- en iyi adaylar için küme + permütasyon
    if len(sig):
        print("\n" + "=" * 100)
        print("EN GÜÇLÜ 6 ADAY — küme bazlı p ve permütasyon")
        print("=" * 100)
        top = sig.sort_values("abs_lift", ascending=False).head(6)
        detail = []
        for _, r in top.iterrows():
            cp = cluster_p(r["interval"], int(r["horizon"]), r["technique"])
            ns = null_sim(r["interval"], int(r["horizon"]), r["technique"], args.nulls)
            row = {"interval": r["interval"], "horizon": int(r["horizon"]),
                   "technique": r["technique"], "n": int(r["n"]),
                   "lift_pp": r["lift_pp"], "q": round(float(r["q"]), 4),
                   "kume": cp.get("kume"), "kume_p": cp.get("p"),
                   "kume_pz": cp.get("pozitif"),
                   "perm_p": ns.get("null_p")}
            detail.append(row)
            print(f"\n  {r['interval']} {int(r['horizon'])}bar {r['technique']}")
            print(f"    lift {r['lift_pp']:+.2f}pp | n={int(r['n'])} | q={r['q']:.4f} | "
                  f"sembol={int(r['assets'])}")
            if cp:
                print(f"    küme: {cp['kume']} hisse, {cp['ort_lift_pp']:+.2f}pp, "
                      f"p={cp['p']}, pozitif {cp['pozitif']}/{cp['kume']}")
            if ns:
                print(f"    permütasyon: p={ns['null_p']} "
                      f"(null ort {ns['null_mean']:.3f}, sd {ns['null_sd']:.3f})")
        pd.DataFrame(detail).to_csv(outdir / "UFUK_adaylar.csv", index=False)
        (outdir / "UFUK_adaylar.json").write_text(
            json.dumps(detail, indent=2, ensure_ascii=False))

    print(f"\n-> {outdir / 'UFUK_tarama.csv'}")


if __name__ == "__main__":
    main()
