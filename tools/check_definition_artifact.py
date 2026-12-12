"""Tanım artefaktı & momentum kontrolü — "bulgu gerçek mi, tanım mı?"

Bir mum tekniği, tanımı gereği kendi sonucunu mekanik olarak seçebilir:

  t_doji           = |gövde|/|aralık| ~ 0  -> o bar nötr, kapanış ortada
  t_marubozu_bull  = kapanış tepede       -> aşağı yer kalmamış
  t_bull_continuation = 3 ardışık yeşil   -> sadece momentum mu?

Bu araç her aday tekniği üç testten geçirir:

  T1. TANIM: tekniğin barlarında `close_location` (0=dipte, 1=tepede)
      aşırı mı? Aşırıysa sonuç mekanik olarak etkileniyor olabilir.
  T2. EŞLEŞTİRME: aynı `close_location` diliminde teknik VAR / YOK
      karşılaştırması. Fark dilim içinde kalıyorsa etki tanımdan değil.
  T3. MOMENTUM: "son N bar yükseldi" kontrol grubu ile karşılaştırma.
      Teknik ek bir şey katmıyorsa yalnız trend takibi.

Kullanım:
    .venv/bin/python -m tools.check_definition_artifact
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

# (periyot, ufuk, teknik) — doğrulanacak adaylar
CANDIDATES = [
    ("1h", 5, "t_bull_continuation"),
    ("1h", 20, "t_bull_continuation"),
    ("1h", 60, "t_bull_continuation"),
    ("2h", 5, "t_bull_continuation"),
    ("2h", 60, "t_bull_continuation"),
    ("1h", 5, "t_bear_continuation"),
    ("1h", 60, "t_marubozu_bull"),
    ("4h", 60, "t_three_soldiers"),
    ("1h", 40, "t_doji"),
]

OPPOSITE = {
    "t_bull_continuation": "t_bear_continuation",
    "t_bear_continuation": "t_bull_continuation",
    "t_marubozu_bull": "t_marubozu_bear",
    "t_three_soldiers": "t_three_crows",
    "t_doji": None,
}


def norm_sf(z):
    z = np.asarray(z, float)
    return 0.5 * (1.0 - np.vectorize(erf)(z / sqrt(2.0)))


def two_prop(k1, n1, k2, n2):
    if n1 <= 0 or n2 <= 0:
        return np.nan, np.nan
    p1, p2 = k1 / n1, k2 / n2
    pool = (k1 + k2) / (n1 + n2)
    se = sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
    if se <= 0:
        return np.nan, np.nan
    z = (p1 - p2) / se
    return float(2 * norm_sf(abs(z))), (p1 - p2) * 100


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
        parts.append(d[keep].loc[:, lambda x: ~x.columns.duplicated()])
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def check(interval: str, horizon: int, tech: str) -> dict:
    L = f"fwd_excess_{horizon}"
    cols = ["time_split", "asset_id", "close", "close_location", L, tech]
    opp = OPPOSITE.get(tech)
    if opp:
        cols.append(opp)
    D = load(interval, cols)
    if L not in D or tech not in D:
        return {"error": "kolon yok"}

    res = {"periyot": interval, "ufuk": horizon, "teknik": tech}
    T = D[(D["time_split"] == "test") & D[L].notna()]

    # ---- T1: tanım — kapanış konumu
    cl_tech = float(T.loc[T[tech] == 1, "close_location"].median()) if "close_location" in T else np.nan
    cl_all = float(T["close_location"].median()) if "close_location" in T else np.nan
    res["T1_close_loc_teknik"] = round(cl_tech, 3) if np.isfinite(cl_tech) else None
    res["T1_close_loc_taban"] = round(cl_all, 3) if np.isfinite(cl_all) else None
    res["T1_asan"] = bool(np.isfinite(cl_tech) and (cl_tech > 0.65 or cl_tech < 0.35))

    # ---- T2: aynı kapanış konumu diliminde VAR / YOK
    t2 = []
    if "close_location" in T:
        bins = [-0.01, 0.2, 0.4, 0.6, 0.8, 1.01]
        labels = ["0-.2", ".2-.4", ".4-.6", ".6-.8", ".8-1"]
        T2 = T.copy()
        T2["_bin"] = pd.cut(T2["close_location"], bins, labels=labels)
        for b, g in T2.groupby("_bin", observed=True):
            a = g[g[tech] == 1]
            o = g[g[tech] != 1]
            if len(a) < 30 or len(o) < 100:
                continue
            p, d = two_prop(int((a[L] > 0).sum()), len(a), int((o[L] > 0).sum()), len(o))
            t2.append({"dilim": str(b), "n_var": len(a), "n_yok": len(o),
                       "p_var": round(float((a[L] > 0).mean()) * 100, 1),
                       "p_yok": round(float((o[L] > 0).mean()) * 100, 1),
                       "fark_pp": round(float(d), 2) if np.isfinite(d) else None,
                       "p": round(float(p), 4) if np.isfinite(p) else None})
    res["T2_dilim"] = t2
    if t2:
        same_sign = sum(1 for r in t2 if r["fark_pp"] is not None
                        and np.sign(r["fark_pp"]) == np.sign(res.get("_main_sign", 1) or 1))
        farklar = [r["fark_pp"] for r in t2 if r["fark_pp"] is not None]
        res["T2_dilim_sayisi"] = len(t2)
        res["T2_ayni_yon_dilim"] = sum(
            1 for r in t2 if r["fark_pp"] is not None and r["fark_pp"] > 0)
        res["T2_ort_fark"] = round(float(np.mean(farklar)), 2) if farklar else None
        res["T2_gt0_dilim"] = int(sum(1 for f in farklar if f > 0))

    # ---- T3: momentum kontrolü
    if "close" in D and "asset_id" in D:
        S = D[D[L].notna()].copy().sort_values(["asset_id", "time_split"])
        # 3 barlık getiri (teknik tanımıyla aynı pencere)
        S["_ret3"] = S.groupby("asset_id")["close"].transform(lambda s: s / s.shift(3) - 1)
        Ts = S[S["time_split"] == "test"]
        a = Ts[Ts[tech] == 1]
        # kontrol: teknik YOK ama aynı 3-bar hareketi aynı yönde
        want_up = tech not in ("t_bear_continuation", "t_marubozu_bear", "t_three_crows", "t_doji")
        ctrl = Ts[(Ts[tech] != 1) & ((Ts["_ret3"] > 0) if want_up else (Ts["_ret3"] < 0))]
        if len(a) >= 100 and len(ctrl) >= 100:
            p, d = two_prop(int((a[L] > 0).sum()), len(a),
                            int((ctrl[L] > 0).sum()), len(ctrl))
            res["T3_momentum_p"] = round(float(p), 4) if np.isfinite(p) else None
            res["T3_fark_pp"] = round(float(d), 2) if np.isfinite(d) else None
            res["T3_mum_ekliyor"] = bool(np.isfinite(p) and p < 0.05 and abs(d) > 1.0)
            res["T3_kontrol"] = "ret3>0" if want_up else "ret3<0"
            res["T3_n_kontrol"] = len(ctrl)

    # ---- K2: yön simetrisi
    if opp and opp in D:
        a = T[T[tech] == 1]
        b = T[T[opp] == 1]
        if len(a) >= 50 and len(b) >= 50:
            p, d = two_prop(int((a[L] > 0).sum()), len(a), int((b[L] > 0).sum()), len(b))
            res["K2_fark_pp"] = round(float(d), 2) if np.isfinite(d) else None
            res["K2_p"] = round(float(p), 4) if np.isfinite(p) else None
            res["K2_gecer"] = bool(np.isfinite(p) and p < 0.05 and d > 0)
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    results = []
    for iv, hz, tech in CANDIDATES:
        print(f"[{iv} {hz}b {tech}] denetleniyor...", flush=True)
        r = check(iv, hz, tech)
        if "error" in r:
            print(f"  atlandı: {r['error']}")
            continue
        results.append(r)
        print(f"  T1 close_loc: {r.get('T1_close_loc_teknik')} (taban {r.get('T1_close_loc_taban')})"
              f"{' ⚠️ AŞIRI' if r.get('T1_asan') else ''}")
        if r.get("T2_dilim"):
            print(f"  T2 dilim: {r['T2_gt0_dilim']}/{r['T2_dilim_sayisi']} dilimde pozitif fark, "
                  f"ort {r['T2_ort_fark']:+.2f}pp")
        if "T3_momentum_p" in r:
            print(f"  T3 momentum: fark {r['T3_fark_pp']:+.2f}pp p={r['T3_momentum_p']} "
                  f"{'✅ mum ekliyor' if r['T3_mum_ekliyor'] else '❌ sadece momentum'}")
        if "K2_p" in r:
            print(f"  K2 simetri: {r['K2_fark_pp']:+.2f}pp p={r['K2_p']} "
                  f"{'✅' if r['K2_gecer'] else '❌'}")

    pd.DataFrame(results).to_csv(outdir / "TANIM_denetimi.csv", index=False)
    (outdir / "TANIM_denetimi.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=str))

    # ---- özet karar
    print("\n" + "=" * 100)
    print("KARAR — hangi aday tanım artefaktı DEĞİL?")
    print("=" * 100)
    print(f"{'periyot':8s} {'ufuk':5s} {'teknik':22s} {'T1':4s} {'T2':10s} {'T3':16s} {'K2':4s}")
    for r in results:
        t1 = "⚠️" if r.get("T1_asan") else "ok"
        t2 = (f"{r.get('T2_gt0_dilim')}/{r.get('T2_dilim_sayisi')}"
              if r.get("T2_dilim_sayisi") else "—")
        t3 = ("mum+" if r.get("T3_mum_ekliyor") else "momentum") if "T3_mum_ekliyor" in r else "—"
        k2 = ("✅" if r.get("K2_gecer") else "❌") if "K2_gecer" in r else "—"
        print(f"{r['periyot']:8s} {r['ufuk']:<5d} {r['technique'] if 'technique' in r else r['teknik']:22s} "
              f"{t1:4s} {t2:10s} {t3:16s} {k2:4s}")

    saglam = [r for r in results
              if not r.get("T1_asan") and (r.get("T2_gt0_dilim") or 0) >= 3
              and r.get("T3_mum_ekliyor") and r.get("K2_gecer", True)]
    print(f"\n>>> Tüm testleri geçen: {len(saglam)}")
    for r in saglam:
        print(f"    {r['periyot']} {r['ufuk']}b {r['teknik']}")
    print(f"\n-> {outdir / 'TANIM_denetimi.csv'}")


if __name__ == "__main__":
    main()
