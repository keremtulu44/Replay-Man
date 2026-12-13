"""Koşullu ölçüm (S2): (bağlam × olay × ufuk) hücreleri ve kapılar.

Ön kayıt: research/specs/conditional-measurement-plan.json (dondurulmuş).

Birim: (bağlam, bant, olay, tez yönü, ufuk). Her hücre için n, XU100-aşırı
medyan, pozitif oran, taban oranı, sembol yaygınlığı, hafta dağılımı, FDR q,
yön simetrisi, küme testi, maliyet ve güç (MDE) hesaplanır.

Kullanım:
    .venv/bin/python -m tools.measure_conditional \
        --events research/measurements/book-batch1/events.csv.gz \
        --intervals 1h,4h --groups bist_equities

Çıktı: research/measurements/conditional/{cells.csv.gz,findings.csv,audit.json,summary.json}

Bu araç sinyal üretmez; disposition için S3 ledger'ına besleme üretir.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from replayman.context_labels import compute_context_labels, load_registry
from replayman.replay import load_bars
from replayman.time_split import calendar_time_split
from tools.audit_multiple_testing import bh_fdr, min_detectable_effect, two_sided_p

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ohlcv"
OUT = ROOT / "research" / "measurements" / "conditional"
CACHE = ROOT / "research" / "measurements" / "context-labels" / "cache"

CONTEXTS = ["vol_regime", "market_dir", "trend_strength", "location",
            "momentum", "ma_regime", "squeeze", "volume_regime"]
HORIZONS = {"1h": (5, 20, 40, 60), "2h": (5, 20, 40, 60), "4h": (5, 20, 40, 60), "1d": (5, 20, 40)}
MIN_N = 100
HINT_N = 30
COSTS = (0.0, 0.001, 0.0025, 0.005)


def find_bars(root: Path, asset_id: str, interval: str) -> Path:
    matches = sorted(root.glob(f"*/{asset_id}/*/bars/{interval}.csv"))
    if not matches:
        raise FileNotFoundError(f"{asset_id} {interval}")
    return matches[0]


def bars_per_day(root: Path, interval: str, symbol: str = "BIST_ASELS") -> float | None:
    try:
        path = find_bars(root, symbol, interval)
    except FileNotFoundError:
        return None
    b = pd.read_csv(path, usecols=["ts_utc"])
    ts = pd.to_datetime(b["ts_utc"], utc=True)
    days = max((ts.max() - ts.min()).days, 1)
    return len(ts) / days


def load_labels(asset_id: str, interval: str, root: Path, benchmarks: dict,
                cache: Path, force: bool = False) -> pd.DataFrame:
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"{asset_id}_{interval}_labels.csv"
    if target.exists() and not force:
        return pd.read_csv(target, parse_dates=["ts_utc"])
    bars = load_bars(find_bars(root, asset_id, interval))
    labels = compute_context_labels(bars, benchmarks=benchmarks)
    out = pd.concat([bars[["ts_utc"]].reset_index(drop=True),
                     labels.reset_index(drop=True)], axis=1)
    out.to_csv(target, index=False)
    return out


def excess_column(horizon: int, df: pd.DataFrame) -> str | None:
    for name in (f"directional_excess_{horizon}", f"excess_{horizon}"):
        if name in df.columns:
            return name
    return None


def build_merged(events: pd.DataFrame, root: Path, contexts: list[str], intervals: list[str],
                 groups: list[str], cache: Path, limit_series: int | None,
                 force: bool = False, horizons: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Olayları bağlam etiketleri ve takvim bölmeyle as-of hizalar."""
    bench_cache: dict[str, pd.DataFrame] = {}
    benchmarks = {}
    for iv in intervals:
        m = sorted((root / "bist_indices" / "IDX_XU100").glob(f"*/bars/{iv}.csv"))
        if m:
            bench_cache[iv] = load_bars(m[0])
            benchmarks[iv] = {"XU100": bench_cache[iv]}

    bpd = {iv: bars_per_day(root, iv) for iv in intervals}
    parts = []
    base_parts = []
    series_count = 0
    for (asset_id, iv), g in events.groupby(["asset_id", "interval"], observed=True):
        if iv not in intervals or g["group"].iloc[0] not in groups:
            continue
        if limit_series is not None and series_count >= limit_series:
            break
        series_count += 1
        lab = load_labels(str(asset_id), str(iv), root, benchmarks.get(str(iv), {}), cache, force)
        # takvim bölmeyi bar etiketleri üzerine kur (60 bar kadar geri kaydır)
        split, _ = calendar_time_split(lab, ts_col="ts_utc", horizon_bars=60,
                                       bars_per_day=bpd.get(str(iv)))
        lab = lab.copy()
        lab["split"] = split
        keep = ["ts_utc", "split"] + [c for c in contexts if c in lab.columns]
        ev = g.sort_values("event_ts")
        merged = pd.merge_asof(ev, lab[keep].sort_values("ts_utc"),
                               left_on="event_ts", right_on="ts_utc", direction="backward")
        merged["asset_id"] = asset_id
        merged["interval"] = iv
        # Bu hisse/periyot için olayların varlığı: aynı (asset, ts) tekrar eder
        merged["_event_flag"] = 1
        parts.append(merged)
        # taban tablosu: bu hisse/periyot için TÜM barlar ve onların ham aşırı
        # getirisi. Olay olmayan barlar, hücreyle aynı ölçekte taban sağlar.
        base_parts.append(build_base_bars(root, str(asset_id), str(iv), horizons, benchmarks,
                                          lab, split))
    if not parts:
        return pd.DataFrame(), {"series": 0, "bars_per_day": bpd}
    out = pd.concat(parts, ignore_index=True)
    base = pd.concat(base_parts, ignore_index=True)
    # taban tablosunda olay barlarını işaretle (küme lift: olay hisse/bant
    # oranı - o hissenin o banttaki olay-olmayan taban oranı)
    ev_ts = out[["asset_id", "interval", "ts_utc"]].drop_duplicates()
    ev_ts["_event_flag"] = 1
    base = base.merge(ev_ts, on=["asset_id", "interval", "ts_utc"], how="left")
    base["_event_flag"] = base["_event_flag"].fillna(0).astype(int)
    return out, {"series": series_count, "bars_per_day": bpd, "base": base}


def build_base_bars(root: Path, asset_id: str, interval: str, horizons: dict,
                    benchmarks: dict, labels: pd.DataFrame, split: pd.Series) -> pd.DataFrame:
    """Bir (hisse, periyot) serisinin tüm barları + ham aşırı getiri tabanı.

    `signed_up_h` = o barın aşırı getirisi (up tezi varsayımı),
    `signed_down_h` = -aşırı getiri (down tezi varsayımı). Bu iki sütun,
    tez yönüne bağlı taban oranını verir.
    """
    bars = load_bars(find_bars(root, asset_id, interval)).copy()
    bars["ts_utc"] = pd.to_datetime(bars["ts_utc"], utc=True)
    bench = benchmarks.get(interval, {}).get("XU100")
    if bench is not None:
        bench = bench[["ts_utc"]].copy()
        bench["ts_utc"] = pd.to_datetime(bench["ts_utc"], utc=True)
        bench["_bench_close"] = load_bars(find_bars(root, "IDX_XU100", interval))["close"].to_numpy()
        bars = bars.merge(bench[["ts_utc", "_bench_close"]], on="ts_utc", how="left")
    else:
        bars["_bench_close"] = np.nan
    for h in horizons.get(interval, ()):
        own = bars["close"].shift(-h) / bars["close"] - 1.0
        ref = bars["_bench_close"].shift(-h) / bars["_bench_close"] - 1.0
        bars[f"signed_up_{h}"] = own - ref
        bars[f"signed_down_{h}"] = -(own - ref)
    out = labels[["ts_utc"] + [c for c in labels.columns if c not in ("ts_utc",)]].copy()
    out["split"] = split.to_numpy()
    extra = bars[["ts_utc"] + [f"signed_{d}_{h}" for h in horizons.get(interval, ())
                               for d in ("up", "down")]]
    out = out.merge(extra, on="ts_utc", how="left")
    warm = out[[c for c in labels.columns if c != "ts_utc"]].notna().any(axis=1)
    out = out[warm]
    return out.assign(asset_id=asset_id, interval=interval)


def base_rates(base: pd.DataFrame, contexts: list[str], horizons: dict) -> pd.DataFrame:
    """Olay olmayan barların (periyot, bağlam, bant, ufuk, dönem, yön) taban oranı.

    Taban, olayların kendisi değil; aynı banttaki tüm barların tez yönü
    varsayımına göre pozitif olma oranıdır.
    """
    rows = []
    if not len(base):
        return pd.DataFrame()
    for iv, hz_list in horizons.items():
        sub = base[base["interval"] == iv]
        if not len(sub):
            continue
        for h in hz_list:
            for ctx in contexts:
                if ctx not in sub.columns:
                    continue
                d = sub[sub[ctx].notna()]
                if not len(d):
                    continue
                d = d[d["_event_flag"] == 0]
                for direction, col in (("up", f"signed_up_{h}"), ("down", f"signed_down_{h}")):
                    if col not in d.columns:
                        continue
                    for (band, split), g in d.groupby([ctx, "split"], observed=True):
                        vals = g[col].dropna()
                        if not len(vals):
                            continue
                        rows.append({
                            "interval": iv, "horizon": h, "context": ctx, "band": str(band),
                            "split": split, "thesis_direction": direction, "n": int(len(vals)),
                            "base_positive_rate": float((vals > 0).mean()),
                        })
    return pd.DataFrame(rows)


def build_cells(merged: pd.DataFrame, contexts: list[str], horizons: dict,
                base: pd.DataFrame | None = None) -> tuple[pd.DataFrame, list[dict]]:
    """(bağlam, bant, olay, tez yönü, ufuk, dönem) hücrelerini üretir.

    Taban `band_positive_rate`, `base` tablosundaki **olay olmayan** barlardan
    (tezin yönüne göre) hesaplanır; böylece "olayın bağlam bandı içinde
    ayırt ediciliği" ölçülür. `base` yoksa taban olayların kendisine döner.
    """
    br = base_rates(base, contexts, horizons) if base is not None else pd.DataFrame()
    rows = []
    for iv, hz_list in horizons.items():
        sub = merged[merged["interval"] == iv]
        if not len(sub):
            continue
        for h in hz_list:
            col = excess_column(h, sub)
            if col is None:
                continue
            d = sub[sub[col].notna()].copy()
            if not len(d):
                continue
            for ctx in contexts:
                if ctx not in sub.columns:
                    continue
                dctx = d[d[ctx].notna()].copy()
                if not len(dctx):
                    continue
                if len(br):
                    bsub = br[(br["interval"] == iv) & (br["horizon"] == h) & (br["context"] == ctx)]
                    base_rate = {(str(r["band"]), r["thesis_direction"], r["split"]): r["base_positive_rate"]
                                 for _, r in bsub.iterrows()}
                else:
                    base_rate = {}
                fallback = dctx.groupby(ctx)[col].apply(lambda x: float((x > 0).mean()))
                for (band, event, direction, split), g in dctx.groupby(
                    [ctx, "event", "thesis_direction", "split"], observed=True
                ):
                    x = g[col].to_numpy(float)
                    n = int(len(x))
                    if n == 0:
                        continue
                    sym = g.groupby("asset_id")[col].median()
                    b = base_rate.get((str(band), direction, split),
                                      float(fallback.loc[band]) if band in fallback.index else np.nan)
                    rows.append({
                        "interval": iv, "horizon": h, "context": ctx, "band": str(band),
                        "event": event, "thesis_direction": direction, "split": split,
                        "n": n, "assets": int(g["asset_id"].nunique()),
                        "median_excess": float(np.median(x)),
                        "positive_rate": float((x > 0).mean()),
                        "band_positive_rate": b,
                        "positive_symbol_rate": float((sym > 0).mean()) if len(sym) else np.nan,
                    })
    cells = pd.DataFrame(rows)
    return cells, []


def apply_gates(cells: pd.DataFrame, merged: pd.DataFrame, horizons: dict,
                null_iterations: int, seed: int = 7) -> tuple[pd.DataFrame, dict]:
    """FDR, güç, maliyet ve taban farkı ekler; null simülasyonu özet üretir."""
    cells = cells.copy()
    cells["lift_pp"] = (cells["positive_rate"] - cells["band_positive_rate"]) * 100.0
    cells["p"] = [two_sided_p(float(p), int(n), float(p0))
                  for p, n, p0 in zip(cells["positive_rate"], cells["n"], cells["band_positive_rate"])]
    cells["q"] = bh_fdr(cells["p"].to_numpy())
    cells["mde_pp"] = [min_detectable_effect(float(p0), int(n)) if 0 < p0 < 1 else np.nan
                       for p0, n in zip(cells["band_positive_rate"], cells["n"])]
    cells["net_median_0.0025"] = cells["median_excess"] - 0.0025
    cells["sample_verdict"] = np.where(
        cells["n"] >= MIN_N, "yeterli", np.where(cells["n"] >= HINT_N, "ipucu", "ornek_yetersiz"))
    return cells, {}


def null_summary(merged: pd.DataFrame, cells: pd.DataFrame, contexts: list[str],
                 horizons: dict, iterations: int, seed: int = 7,
                 base: pd.DataFrame | None = None) -> dict:
    """Sıfır simülasyonu.

    Hipotez: bir olay, bağlam bandı içinde sonucu ayırt etmiyor. Buna karşılık
    gelen sıfır model: sonuç etiketi, aynı (periyot, bağlam, bant) grubu içinde
    permüte edilir. Taban oranı (olay olmayan barlar) sabit kalır; olay-sonuç
    ilişkisi kopar. Aynı boru hattı (hücre + bar FDR + küme FDR) her
    permütasyonda yeniden çalışır.
    """
    if not len(cells) or not len(merged):
        return {}
    rng = np.random.default_rng(seed)
    obs_q = int((cells["q"] < 0.05).sum())
    obs_cq = int((cells["cluster_q"] < 0.05).sum()) if "cluster_q" in cells else None
    null_qs, null_cqs = [], []
    for _ in range(iterations):
        perm = merged.copy()
        for ctx in contexts:
            if ctx not in perm.columns:
                continue
            for (iv, _band), idx in perm.groupby(["interval", ctx], observed=True).indices.items():
                idx = np.asarray(idx)
                for h in horizons.get(iv, ()):
                    col = excess_column(h, perm)
                    if col is None:
                        continue
                    vals = perm.loc[idx, col].to_numpy(float)
                    perm.loc[idx, col] = vals[rng.permutation(len(idx))]
        pcs, _ = build_cells(perm, contexts, horizons, base=base)
        if len(pcs):
            pcs["p"] = [two_sided_p(float(p), int(n), float(p0))
                        for p, n, p0 in zip(pcs["positive_rate"], pcs["n"], pcs["band_positive_rate"])]
            pcs["q"] = bh_fdr(pcs["p"].to_numpy())
            null_qs.append(int((pcs["q"] < 0.05).sum()))
            pcs["lift_pp"] = (pcs["positive_rate"] - pcs["band_positive_rate"]) * 100.0
            pcl = cluster_stats(perm, contexts, horizons, base=base)
            if len(pcl):
                pcl["cluster_q"] = bh_fdr(pcl["cluster_p"].to_numpy())
                null_cqs.append(int((pcl["cluster_q"] < 0.05).sum()))
    null_qs = np.asarray(null_qs)
    null_cqs = np.asarray(null_cqs)
    out = {
        "observed_q05": obs_q,
        "null_q05_median": float(np.median(null_qs)) if len(null_qs) else None,
        "null_q05_max": int(null_qs.max()) if len(null_qs) else None,
        "iterations": iterations,
    }
    if obs_cq is not None:
        out["observed_cluster_q05"] = obs_cq
        out["null_cluster_q05_median"] = float(np.median(null_cqs)) if len(null_cqs) else None
        out["null_cluster_q05_max"] = int(null_cqs.max()) if len(null_cqs) else None
    return out
    null_qs = np.asarray(null_qs)
    return {
        "observed_q05": obs_q,
        "null_q05_median": float(np.median(null_qs)) if len(null_qs) else None,
        "null_q05_max": int(null_qs.max()) if len(null_qs) else None,
        "iterations": iterations,
    }


def cluster_stats(merged: pd.DataFrame, contexts: list[str], horizons: dict,
                  base: pd.DataFrame | None = None,
                  min_events: int = 5, min_symbols: int = 5) -> pd.DataFrame:
    """Küme (hisse) bazlı lift ve p-değeri.

    Bar sayısı değil, hisse sayısı bağımsız birim. Her hisse için
    `olay pozitif oranı - o hissenin aynı bağlam bandındaki taban oranı` lift'i
    alınır; hücre p-değeri bu liftlerin t-testi ile bulunur. Bu, üst üste binen
    barların aşırı önemliliğini engeller.

    `base` verilirse taban, olay olmayan barlardan alınır; verilmezse olay
    tablosundaki aynı hisse/bant barları (mevcut davranış).
    """
    from tools.audit_multiple_testing import norm_sf
    rows = []
    for iv, hz_list in horizons.items():
        for h in hz_list:
            col = excess_column(h, merged)
            if col is None:
                continue
            dsub = merged[(merged["interval"] == iv) & merged[col].notna()]
            if not len(dsub):
                continue
            for ctx in contexts:
                if ctx not in dsub.columns:
                    continue
                dctx = dsub[dsub[ctx].notna()]
                if not len(dctx):
                    continue
                if base is not None and len(base) and f"signed_up_{h}" in base.columns:
                    bsub = base[(base["interval"] == iv) & base[ctx].notna()]
                    bsub = bsub[bsub["_event_flag"] == 0]
                    parts = []
                    for d in ("up", "down"):
                        b = bsub[bsub[f"signed_{d}_{h}"].notna()]
                        if not len(b):
                            continue
                        g = (b.groupby(["asset_id", ctx], observed=True)[f"signed_{d}_{h}"]
                             .agg(base_n="size", base_pos=lambda x: float((x > 0).mean()))
                             .reset_index())
                        g["thesis_direction"] = d
                        parts.append(g.set_index(["asset_id", ctx, "thesis_direction"]))
                    base_agg = pd.concat(parts) if parts else pd.DataFrame()
                else:
                    base_agg = (dctx.groupby(["asset_id", ctx, "thesis_direction"], observed=True)[col]
                                .agg(base_n="size", base_pos=lambda x: float((x > 0).mean())))
                cell = (dctx.groupby(["asset_id", ctx, "event", "thesis_direction", "split"], observed=True)[col]
                        .agg(n="size", pos=lambda x: float((x > 0).mean())))
                if not len(base_agg):
                    base_agg = (dctx.groupby(["asset_id", ctx, "thesis_direction"], observed=True)[col]
                                .agg(base_n="size", base_pos=lambda x: float((x > 0).mean())))
                j = cell.join(base_agg, on=["asset_id", ctx, "thesis_direction"]).reset_index()
                j = j[j["n"] >= min_events]
                if not len(j):
                    continue
                for (band, event, direction, split), g in j.groupby(
                    [ctx, "event", "thesis_direction", "split"], observed=True
                ):
                    lifts = (g["pos"] - g["base_pos"]).to_numpy(float) * 100.0
                    k = len(lifts)
                    if k < min_symbols:
                        continue
                    mean = float(lifts.mean())
                    sd = float(lifts.std(ddof=1)) if k > 1 else 0.0
                    t = mean / (sd / np.sqrt(k)) if sd > 0 else (np.inf if mean != 0 else 0.0)
                    p = float(2.0 * norm_sf(abs(t))) if np.isfinite(t) else 0.0
                    rows.append({
                        "interval": iv, "horizon": h, "context": ctx, "band": str(band),
                        "event": event, "thesis_direction": direction, "split": split,
                        "clusters": k, "cluster_mean_lift_pp": mean,
                        "cluster_sd_pp": sd, "cluster_p": p,
                        "positive_clusters": int((lifts > 0).sum()),
                    })
    return pd.DataFrame(rows)


def direction_symmetry(cells: pd.DataFrame) -> pd.DataFrame:
    """Aynı (periyot, ufuk, bağlam, bant, olay) için up/down ayrışıyor mu?"""
    rows = []
    keys = ["interval", "horizon", "context", "band", "event"]
    for key, g in cells.groupby(keys, observed=True):
        signs = dict(zip(g["thesis_direction"], np.sign(g["median_excess"])))
        up, down = signs.get("up", 0), signs.get("down", 0)
        rows.append(dict(zip(keys, key)) | {
            "up_sign": int(up), "down_sign": int(down),
            "separates": bool(up != 0 and down != 0 and up != down),
            "market_artifact": bool(up != 0 and down != 0 and up == down),
        })
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=Path,
                    default=ROOT / "research" / "measurements" / "book-batch1" / "events.csv.gz")
    ap.add_argument("--root", type=Path, default=DATA)
    ap.add_argument("--output", type=Path, default=OUT)
    ap.add_argument("--intervals", default="1h,4h")
    ap.add_argument("--groups", default="bist_equities")
    ap.add_argument("--contexts", default=",".join(CONTEXTS))
    ap.add_argument("--nulls", type=int, default=20)
    ap.add_argument("--limit-series", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    intervals = [x for x in args.intervals.split(",") if x]
    groups = [x for x in args.groups.split(",") if x]
    contexts = [x for x in args.contexts.split(",") if x]
    horizons = {iv: HORIZONS[iv] for iv in intervals if iv in HORIZONS}
    args.output.mkdir(parents=True, exist_ok=True)

    events = pd.read_csv(args.events, low_memory=False)
    events["event_ts"] = pd.to_datetime(events["event_ts"], utc=True)
    merged, meta = build_merged(events, args.root, contexts, intervals, groups,
                                CACHE, args.limit_series, args.force, horizons)
    if not len(merged):
        raise SystemExit("eşleşen olay/seri yok")
    base = meta.get("base")
    cells, _ = build_cells(merged, contexts, horizons, base=base)
    cells, _ = apply_gates(cells, merged, horizons, args.nulls)
    cluster = cluster_stats(merged, contexts, horizons, base=base)
    keys = ["interval", "horizon", "context", "band", "event", "thesis_direction", "split"]
    if len(cluster):
        cluster["cluster_q"] = bh_fdr(cluster["cluster_p"].to_numpy())
        cells = cells.merge(cluster, on=keys, how="left")
    else:
        for c in ("clusters", "cluster_mean_lift_pp", "cluster_sd_pp", "cluster_p", "cluster_q"):
            cells[c] = np.nan
    sym = direction_symmetry(cells)
    null = null_summary(merged, cells, contexts, horizons, args.nulls, base=base)

    cells.to_csv(args.output / "cells.csv.gz", index=False)
    cluster.to_csv(args.output / "cluster_stats.csv", index=False)
    findings = cells[cells["q"] < 0.05].copy()
    findings.to_csv(args.output / "findings.csv", index=False)
    findings_cluster = cells[cells["cluster_q"] < 0.05].copy()
    findings_cluster.to_csv(args.output / "findings_cluster.csv", index=False)
    sym.to_csv(args.output / "direction_symmetry.csv", index=False)

    summary = {
        "events_input": str(args.events),
        "events_rows": int(len(events)),
        "merged_rows": int(len(merged)),
        "series": meta["series"],
        "bars_per_day": meta["bars_per_day"],
        "contexts": contexts,
        "intervals": intervals,
        "horizons": horizons,
        "cells": int(len(cells)),
        "cells_n_ge_100": int((cells["n"] >= MIN_N).sum()),
        "findings_q05": int(len(findings)),
        "findings_cluster_q05": int(len(findings_cluster)),
        "cluster_cells": int(len(cluster)),
        "null": null,
        "min_n": MIN_N,
        "hint_n": HINT_N,
        "costs": list(COSTS),
        "preregistration": "research/specs/conditional-measurement-plan.json",
    }
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
