"""Bağlam laboratuvarı — 70+ bağlam üret ve hepsini test et.

Bağlam = "piyasanın o anki hâli". Bir teknik bağlama göre ters yönde
çalışabiliyorsa, ortalamaya bakmak anlamsızdır.

İki tür bağlam üretilir:

  TEKİL (atomic)   : tek indikatörün bir bandı          ~50 adet
  BİLEŞİK (2'li)   : iki bağlamın kesişimi              ~35 adet

Örnek bileşik: "yükseliş trendi ∧ yüksek volatilite ∧ sıkışma var"

Her (bağlam × teknik) için:
  lift = P(pozitif | bağlam ∧ teknik) − P(pozitif | bağlam)
  p    = iki oranlı z testi
  q    = BH-FDR (tüm hücreler tek havuzda)
  null = etiket blok-permutasyonu → gürültüde kaç bulgu çıkardı?

Kullanım:
    .venv/bin/python -m tools.context_lab --intervals 1h,2h,4h,1d
    .venv/bin/python -m tools.context_lab --min-contexts 70
"""

from __future__ import annotations

import argparse
import glob
import itertools
import json
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FEATURES = ROOT / "research" / "features"
OUT = ROOT / "research" / "measurements" / "research"

HORIZON = {"1h": 60, "2h": 60, "4h": 60, "1d": 40}
MIN_CONTEXT_BARS = 300   # bağlamın kendisi en az bu kadar bar olmalı
MIN_CELL = 100           # K5: bağlam içinde teknik en az bu kadar olmalı

TECHNIQUES = [
    "t_doji", "t_marubozu_bull", "t_marubozu_bear", "t_pin_lower", "t_pin_upper",
    "t_long_bull", "t_long_bear", "t_engulf_bull", "t_engulf_bear",
    "t_harami_bull", "t_harami_bear", "t_reclaim_bull", "t_reclaim_bear",
    "t_inside", "t_outside", "t_star_morning", "t_star_evening",
    "t_three_soldiers", "t_three_crows", "t_bull_continuation", "t_bear_continuation",
    "t_compress_break_up", "t_compress_break_down",
    "t_probe_reject_up", "t_probe_reject_down", "t_double_top", "t_double_bottom",
]

TECH_NAME = {
    "t_doji": "Doji", "t_marubozu_bull": "Boğa marubozu", "t_marubozu_bear": "Ayı marubozu",
    "t_pin_lower": "Çekiç", "t_pin_upper": "Kayan yıldız",
    "t_long_bull": "Uzun yeşil", "t_long_bear": "Uzun kırmızı",
    "t_engulf_bull": "Yutan boğa", "t_engulf_bear": "Yutan ayı",
    "t_harami_bull": "Boğa harami", "t_harami_bear": "Ayı harami",
    "t_inside": "İç bar", "t_outside": "Dış bar",
    "t_star_morning": "Sabah yıldızı", "t_star_evening": "Akşam yıldızı",
    "t_three_soldiers": "Üç beyaz asker", "t_three_crows": "Üç siyah karga",
    "t_bull_continuation": "3 yeşil mum", "t_bear_continuation": "3 kırmızı mum",
    "t_compress_break_up": "Sıkışma kırılım ↑", "t_compress_break_down": "Sıkışma kırılım ↓",
    "t_probe_reject_up": "Üst sonda reddi", "t_probe_reject_down": "Alt sonda reddi",
    "t_double_top": "İkili tepe", "t_double_bottom": "İkili dip",
    "t_reclaim_bull": "Geri alım ↑", "t_reclaim_bear": "Geri alım ↓",
}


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


# ---------------------------------------------------------------- bağlam kütüphanesi
def build_contexts(D: pd.DataFrame) -> list[dict]:
    """Tekil + bileşik bağlam listesi. Her biri: ad, maske."""
    n = len(D)
    lib: list[dict] = []

    def add(name: str, family: str, mask: np.ndarray):
        if mask.sum() < MIN_CONTEXT_BARS:
            return
        lib.append({"name": name, "family": family, "mask": mask})

    def col(name):
        return pd.to_numeric(D[name], errors="coerce").to_numpy() if name in D else None

    # ---- rejim kolonları (hazır, -1/0/1)
    for c, label, fam in [
        ("regime_trend", ("Düşüş trendi", "Yatay trend", "Yükseliş trendi"), "Trend"),
        ("regime_vol", ("Düşük volatilite", "Normal volatilite", "Yüksek volatilite"), "Volatilite"),
        ("regime_ma", ("MA altı", "MA civarı", "MA üstü"), "MA konumu"),
    ]:
        v = col(c)
        if v is None:
            continue
        vals = [x for x in (-1, 0, 1)]
        names = label
        for val, nm in zip(vals, names):
            add(nm, fam, np.nan_to_num(v, nan=-99) == val)

    # ---- piyasa (XU100) konumu
    v = col("bm_xu100_dist_ma50")
    if v is not None:
        add("XU100 MA altı", "Piyasa", np.nan_to_num(v, nan=0) < -0.02)
        add("XU100 MA civarı", "Piyasa", (v >= -0.02) & (v <= 0.02))
        add("XU100 MA üstü", "Piyasa", v > 0.02)
    v = col("bm_xu100_ret20")
    if v is not None:
        add("XU100 20bar yükseliş", "Piyasa", v > 0.02)
        add("XU100 20bar düşüş", "Piyasa", v < -0.02)

    # ---- sıkışma / supertrend
    v = col("squeeze")
    if v is not None:
        add("Sıkışma var", "Sıkışma", np.nan_to_num(v, nan=0) == 1)
        add("Sıkışma yok", "Sıkışma", np.nan_to_num(v, nan=0) == 0)
    v = col("supertrend_dir")
    if v is not None:
        add("Supertrend ↑", "Supertrend", np.nan_to_num(v, nan=0) == 1)
        add("Supertrend ↓", "Supertrend", np.nan_to_num(v, nan=0) == -1)

    # ---- indikatör bantları (her periyotta kendi dağılımından)
    def quantile_bands(name: str, labels: tuple[str, ...], fam: str,
                       cuts: tuple[float, ...] = (0.33, 0.67)):
        v = col(name)
        if v is None:
            return
        ok = np.isfinite(v)
        if ok.sum() < MIN_CONTEXT_BARS:
            return
        qs = np.nanquantile(v[ok], cuts)
        edges = [-np.inf, *qs, np.inf]
        for i, nm in enumerate(labels):
            lo, hi = edges[i], edges[i + 1]
            add(f"{nm}", fam, ok & (v >= lo) & (v < hi))

    quantile_bands("rsi", ("RSI düşük", "RSI orta", "RSI yüksek"), "Momentum")
    quantile_bands("stoch_k", ("Stoch düşük", "Stoch orta", "Stoch yüksek"), "Momentum")
    quantile_bands("adx", ("ADX zayıf", "ADX orta", "ADX güçlü"), "Trend gücü")
    quantile_bands("atr_pct", ("ATR düşük", "ATR orta", "ATR yüksek"), "Volatilite")
    quantile_bands("hv_percentile", ("HV düşük", "HV orta", "HV yüksek"), "Volatilite")
    quantile_bands("rvol", ("Hacim düşük", "Hacim orta", "Hacim yüksek"), "Hacim")
    quantile_bands("bb_pos", ("BB alt", "BB orta", "BB üst"), "Konum")
    quantile_bands("dist_ma50", ("MA50 altı", "MA50 civarı", "MA50 üstü"), "Konum")

    v = col("macd_hist")
    if v is not None:
        add("MACD pozitif", "Momentum", v > 0)
        add("MACD negatif", "Momentum", v < 0)

    # ---- BİLEŞİK bağlamlar (2'li kesişim)
    tm = col("regime_trend")
    vm = col("regime_vol")
    sq = col("squeeze")
    ad = col("adx")
    if tm is not None and vm is not None:
        for tv, tn in ((-1, "düşüş"), (1, "yükseliş")):
            for vv, vn in ((-1, "düşük vol"), (1, "yüksek vol")):
                add(f"{tn} ∧ {vn}", "Bileşik: trend×vol",
                    (np.nan_to_num(tm, nan=-99) == tv) & (np.nan_to_num(vm, nan=-99) == vv))
    if tm is not None and sq is not None:
        for tv, tn in ((-1, "düşüş"), (1, "yükseliş")):
            for sv, sn in ((1, "sıkışma var"), (0, "sıkışma yok")):
                add(f"{tn} ∧ {sn}", "Bileşik: trend×sıkışma",
                    (np.nan_to_num(tm, nan=-99) == tv) & (np.nan_to_num(sq, nan=-99) == sv))
    if ad is not None and vm is not None:
        ok = np.isfinite(ad)
        if ok.sum() > MIN_CONTEXT_BARS:
            med = np.nanmedian(ad[ok])
            for g, gn in ((ad >= med, "ADX güçlü"), (ad < med, "ADX zayıf")):
                for vv, vn in ((-1, "düşük vol"), (1, "yüksek vol")):
                    add(f"{gn} ∧ {vn}", "Bileşik: ADX×vol",
                        g & (np.nan_to_num(vm, nan=-99) == vv))
    mv = col("bm_xu100_dist_ma50")
    if tm is not None and mv is not None:
        for tv, tn in ((-1, "düşüş"), (1, "yükseliş")):
            for mv_, mn in ((mv < -0.02, "XU100 altı"), (mv > 0.02, "XU100 üstü")):
                add(f"{tn} ∧ {mn}", "Bileşik: trend×piyasa",
                    (np.nan_to_num(tm, nan=-99) == tv) & mv_)

    return lib


# ---------------------------------------------------------------- tarama
def scan_interval(interval: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    h = HORIZON[interval]
    L = f"fwd_excess_{h}"
    if interval == "1d":
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.parquet")))
        reader = pd.read_parquet
    else:
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.csv.gz")))
        reader = pd.read_csv

    keep = (["time_split", "asset_id", L, "regime_trend", "regime_vol", "regime_ma",
             "bm_xu100_dist_ma50", "bm_xu100_ret20", "squeeze", "supertrend_dir",
             "rsi", "stoch_k", "adx", "atr_pct", "hv_percentile", "rvol",
             "bb_pos", "dist_ma50", "macd_hist"] + TECHNIQUES)
    parts = []
    for f in files:
        d = reader(f)
        c = [x for x in keep if x in d.columns]
        d = d[c].loc[:, lambda x: ~x.columns.duplicated()]
        parts.append(d[d["time_split"] != "unlabeled"])
    D = pd.concat(parts, ignore_index=True)
    D = D[D[L].notna()].reset_index(drop=True)
    if len(D) < 2000:
        return pd.DataFrame(), pd.DataFrame(), {}

    lib = build_contexts(D)
    y = (D[L].to_numpy(float) > 0)

    rows = []
    ctx_rows = []
    for ctx in lib:
        m = ctx["mask"]
        nb = int(m.sum())
        if nb < MIN_CONTEXT_BARS:
            continue
        base = float(y[m].mean())
        ctx_rows.append({"interval": interval, "context": ctx["name"],
                         "family": ctx["family"], "bars": nb,
                         "base_rate": round(base, 4)})
        for tech in TECHNIQUES:
            if tech not in D:
                continue
            tm = (D[tech].to_numpy() == 1)
            sel = m & tm
            n1 = int(sel.sum())
            n0 = nb - n1
            if n1 < MIN_CELL or n0 < MIN_CELL:
                continue
            k1 = int(y[sel].sum())
            k0 = int(y[m & ~tm].sum())
            p1, p0 = k1 / n1, k0 / n0
            pool = (k1 + k0) / (n1 + n0)
            se = sqrt(pool * (1 - pool) * (1 / n1 + 1 / n0))
            if se <= 0:
                continue
            z = (p1 - p0) / se
            rows.append({
                "interval": interval, "context": ctx["name"], "family": ctx["family"],
                "technique": tech, "tech_name": TECH_NAME.get(tech, tech),
                "context_bars": nb, "n_with": n1, "n_without": n0,
                "ctx_base": round(float(p0), 4), "with_rate": round(float(p1), 4),
                "lift_pp": round((p1 - p0) * 100, 2),
                "z": round(float(z), 2),
                "p": float(2 * norm_sf(abs(z))),
            })

    R = pd.DataFrame(rows)
    C = pd.DataFrame(ctx_rows)
    info = {"interval": interval, "bars": len(D), "contexts": len(C),
            "cells": len(R), "assets": int(D["asset_id"].nunique())}
    return R, C, info


def null_sim(interval: str, n_iter: int = 15) -> dict:
    """Aynı boru hattı, etiketler blok-permüte."""
    h = HORIZON[interval]
    L = f"fwd_excess_{h}"
    if interval == "1d":
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.parquet")))
        reader = pd.read_parquet
    else:
        files = sorted(glob.glob(str(FEATURES / interval / "bist_equities" / "*.csv.gz")))
        reader = pd.read_csv
    keep = (["time_split", L, "regime_trend", "regime_vol", "regime_ma",
             "bm_xu100_dist_ma50", "bm_xu100_ret20", "squeeze", "supertrend_dir",
             "rsi", "stoch_k", "adx", "atr_pct", "hv_percentile", "rvol",
             "bb_pos", "dist_ma50", "macd_hist"] + TECHNIQUES)
    parts = []
    for f in files:
        d = reader(f)
        c = [x for x in keep if x in d.columns]
        d = d[c].loc[:, lambda x: ~x.columns.duplicated()]
        parts.append(d[d["time_split"] != "unlabeled"])
    D = pd.concat(parts, ignore_index=True)
    D = D[D[L].notna()].reset_index(drop=True)
    if len(D) < 2000:
        return {}

    lib = build_contexts(D)
    # maskeleri + tekniği donduk
    cells = []
    for ctx in lib:
        m = ctx["mask"]
        nb = int(m.sum())
        if nb < MIN_CONTEXT_BARS:
            continue
        for tech in TECHNIQUES:
            if tech not in D:
                continue
            tm = (D[tech].to_numpy() == 1)
            sel = m & tm
            n1 = int(sel.sum())
            n0 = nb - n1
            if n1 < MIN_CELL or n0 < MIN_CELL:
                continue
            cells.append((m, tm, n1, n0))

    def count(y):
        ps = []
        for m, tm, n1, n0 in cells:
            sel = m & tm
            k1 = int(y[sel].sum())
            k0 = int(y[m & ~tm].sum())
            p1, p0 = k1 / n1, k0 / n0
            pool = (k1 + k0) / (n1 + n0)
            se = sqrt(pool * (1 - pool) * (1 / n1 + 1 / n0))
            ps.append(1.0 if se <= 0 else float(2 * norm_sf(abs((p1 - p0) / se))))
        ps = np.asarray(ps)
        return int((ps < 0.05).sum()), int((bh_fdr(ps) < 0.05).sum())

    y = (D[L].to_numpy(float) > 0)
    obs_p, obs_q = count(y)
    rng = np.random.default_rng(11)
    N = len(y)
    block = 60 if interval != "1d" else 20
    qs, ps = [], []
    for _ in range(n_iter):
        nb = (N + block - 1) // block
        order = rng.permutation(nb)
        perm = np.concatenate([np.arange(i * block, min((i + 1) * block, N)) for i in order])
        p5, q5 = count(y[perm])
        ps.append(p5)
        qs.append(q5)
    qs = np.asarray(qs)
    return {
        "interval": interval, "cells": len(cells),
        "observed_p05": obs_p, "observed_q05": obs_q,
        "null_p05_median": float(np.median(ps)),
        "null_q05_median": float(np.median(qs)),
        "null_q05_max": int(qs.max()),
        "signal_detected": bool(obs_q > qs.max()),
        "iterations": n_iter,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--intervals", default="1h,2h,4h,1d")
    ap.add_argument("--nulls", type=int, default=15)
    ap.add_argument("--min-contexts", type=int, default=0,
                    help="en az bu kadar bağlam üretilmiş olmalı (kontrol)")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    intervals = [x.strip() for x in args.intervals.split(",") if x.strip()]

    allR, allC, infos = [], [], {}
    for iv in intervals:
        print(f"[{iv}] bağlamlar üretiliyor ve test ediliyor...", flush=True)
        R, C, info = scan_interval(iv)
        if not len(R):
            print("  veri yok")
            continue
        allR.append(R)
        allC.append(C)
        infos[iv] = info
        print(f"  {info['contexts']} bağlam · {info['cells']:,} hücre · "
              f"{info['bars']:,} bar · {info['assets']} hisse", flush=True)

    if not allR:
        print("boş")
        return

    R = pd.concat(allR, ignore_index=True)
    C = pd.concat(allC, ignore_index=True)
    R["q"] = bh_fdr(R["p"].to_numpy())

    total_ctx = C[["interval", "context"]].drop_duplicates().shape[0]
    print(f"\n{'=' * 100}")
    print(f"TOPLAM: {total_ctx} farklı bağlam · {len(R):,} test hücresi")
    print("=" * 100)

    # bağlam ailesi özeti
    fam = (C.groupby("family")
           .agg(baglam=("context", "nunique"), bar=("bars", "sum"))
           .sort_values("baglam", ascending=False))
    print("\nBAĞLAM AİLELERİ")
    for f_, r_ in fam.iterrows():
        print(f"  {f_:26s} {int(r_['baglam']):3d} bağlam · {int(r_['bar']):>9,} bar-gözlem")

    sig = R[R["q"] < 0.05].copy()
    print(f"\nHam p<0,05: {(R['p'] < 0.05).sum():,} | FDR q<0,05: {len(sig):,}")

    # sıfır simülasyonu
    print("\n" + "=" * 100)
    print("SIFIR SİMÜLASYONU — gürültüde kaç bulgu çıkardı?")
    print("=" * 100)
    nulls = []
    for iv in intervals:
        r = null_sim(iv, args.nulls)
        if r:
            nulls.append(r)
            print(f"  {iv}: gerçek q<0,05={r['observed_q05']:4d} | null medyan={r['null_q05_median']:.0f} "
                  f"(maks {r['null_q05_max']}) | "
                  f"{'✅ sinyal var' if r['signal_detected'] else '❌ ayırt edilemez'}")

    if sig.empty:
        print("\nFDR'yi geçen hücre yok. Bağlamlar etkiyi açıklamıyor.")
    else:
        sig["abs_lift"] = sig["lift_pp"].abs()
        print("\n" + "=" * 100)
        print("EN GÜÇLÜ 30 BULGU (FDR q<0,05)")
        print("=" * 100)
        top = sig.sort_values("abs_lift", ascending=False).head(30)
        print(top[["interval", "context", "tech_name", "n_with",
                   "lift_pp", "q"]].to_string(index=False))

        # en iyi bağlam: kaç FDR bulgusu veriyor
        print("\n" + "=" * 100)
        print("HANGİ BAĞLAM EN ÇOK BULGU VERİYOR?")
        print("=" * 100)
        ctx_rank = (sig.groupby(["family", "context"])
                    .agg(bulgu=("technique", "size"),
                         ort_lift=("lift_pp", "mean"),
                         max_lift=("abs_lift", "max"))
                    .sort_values("bulgu", ascending=False).head(15))
        print(ctx_rank.round(2).to_string())

        # teknik bazında bağlam duyarlılığı
        print("\n" + "=" * 100)
        print("TEKNİK BAĞLAM DUYARLILIĞI — aynı teknik bağlama göre ne kadar değişiyor?")
        print("=" * 100)
        sens = (R.groupby(["interval", "tech_name"])
                .agg(min_lift=("lift_pp", "min"), max_lift=("lift_pp", "max"),
                     hucre=("lift_pp", "size"), baglam=("context", "nunique"))
                .reset_index())
        sens["aciklik"] = sens["max_lift"] - sens["min_lift"]
        sens = sens[(sens["hucre"] >= 20) & (sens["baglam"] >= 8)]
        sens = sens.sort_values("aciklik", ascending=False).head(15)
        print(sens.round(2).to_string(index=False))

        sig.to_csv(outdir / "BAGLAM_bulgular.csv", index=False)

    R.to_csv(outdir / "BAGLAM_tarama.csv", index=False)
    C.to_csv(outdir / "BAGLAM_liste.csv", index=False)
    (outdir / "BAGLAM_sifir.json").write_text(
        json.dumps(nulls, indent=2, ensure_ascii=False))
    (outdir / "BAGLAM_manifest.json").write_text(
        json.dumps(infos, indent=2, ensure_ascii=False))
    print(f"\n-> BAGLAM_tarama.csv ({len(R):,} satır)")
    print(f"-> BAGLAM_bulgular.csv ({len(sig):,} satır)")
    print(f"-> BAGLAM_liste.csv ({len(C)} bağlam)")


if __name__ == "__main__":
    main()
