"""Sembol-bazlı rank bölme ile ortak takvim bölmeyi yan yana karşılaştırır.

Amaç: `research/measurements/regime-conditioning/README.md`'deki bulguyu
nicel olarak göstermek — sembol-bazlı `time_split` "test dönemi"nin tüm
sembollerde aynı takvim aralığına denk gelmesini garanti etmez. Bu araç aynı
olay tablosunda iki bölmeyi uygular ve dönemler arası işaret tutarlılığını
karşılaştırır.

Girdi varsayılanı: `research/measurements/attempts/attempt_events.csv`
(112.790 olay, dört periyot). Bağımsız olarak herhangi bir olay tablosu da
kullanılabilir.

Çıktı: `research/measurements/time-split-comparison/`
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from replayman.time_split import calendar_time_split, rank_time_split

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = ROOT / "research" / "measurements" / "attempts" / "attempt_events.csv"
OUT = ROOT / "research" / "measurements" / "time-split-comparison"
ROOT_DATA = ROOT / "data" / "ohlcv"

# Denetim K1: 1d'de 60 bar raporlanmaz.
HORIZONS = {"1h": (5, 20, 40, 60), "2h": (5, 20, 40, 60), "4h": (5, 20, 40, 60), "1d": (5, 20, 40)}
PRIMARY_HORIZON = {"1h": 60, "2h": 60, "4h": 60, "1d": 40}
MIN_N = 30


def bars_per_day(symbol: str = "BIST_ASELS") -> dict[str, float]:
    """Örnek BIST hissesinden her periyot için günlük bar sayısı."""
    out: dict[str, float] = {}
    for interval in ("1h", "2h", "4h", "1d"):
        matches = sorted((ROOT_DATA / "bist_equities" / symbol).glob(f"*/bars/{interval}.csv"))
        if not matches:
            continue
        bars = pd.read_csv(matches[0], usecols=["ts_utc"])
        ts = pd.to_datetime(bars["ts_utc"], utc=True)
        days = max((ts.max() - ts.min()).days, 1)
        out[interval] = len(ts) / days
    return out


def sign(x: float) -> int:
    if not np.isfinite(x) or x == 0:
        return 0
    return 1 if x > 0 else -1


def aggregate(
    events: pd.DataFrame, split_col: str, method: str, interval: str, horizon: int
) -> pd.DataFrame:
    col = f"directional_excess_{horizon}"
    part = events[events["interval"] == interval].copy()
    part = part[part[split_col].notna()]
    part = part[part[col].notna()]
    part = part.rename(columns={split_col: "split"})
    grouped = (
        part.groupby(["event", "thesis_direction", "split"], observed=True)
        .agg(n=("asset_id", "size"), assets=("asset_id", "nunique"),
             median_excess=(col, "median"), positive_rate=(col, lambda x: float((x > 0).mean())))
        .reset_index()
    )
    grouped["interval"] = interval
    grouped["method"] = method
    grouped["horizon"] = horizon
    return grouped[["interval", "horizon", "event", "thesis_direction", "method", "split",
                    "n", "assets", "median_excess", "positive_rate"]]


def wide(long: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (interval, horizon, event, direction), g in long.groupby(
        ["interval", "horizon", "event", "thesis_direction"], observed=True
    ):
        row: dict = {"interval": interval, "horizon": horizon, "event": event,
                     "thesis_direction": direction}
        for method in ("rank", "calendar"):
            sub = g[g["method"] == method]
            for split in ("train", "validation", "test"):
                cell = sub[sub["split"] == split]
                if cell.empty:
                    row[f"{method}_{split}_n"] = 0
                    row[f"{method}_{split}_median"] = np.nan
                    row[f"{method}_{split}_pos"] = np.nan
                else:
                    c = cell.iloc[0]
                    row[f"{method}_{split}_n"] = int(c["n"])
                    row[f"{method}_{split}_median"] = float(c["median_excess"])
                    row[f"{method}_{split}_pos"] = float(c["positive_rate"])
        # İşaret kararlılığı (train -> test), yalnız yeterli örnekle
        for method in ("rank", "calendar"):
            tr, te = row[f"{method}_train_median"], row[f"{method}_test_median"]
            trn, ten = row[f"{method}_train_n"], row[f"{method}_test_n"]
            if trn >= MIN_N and ten >= MIN_N and np.isfinite(tr) and np.isfinite(te):
                row[f"{method}_stable"] = sign(tr) == sign(te) and sign(tr) != 0
                row[f"{method}_test_sign"] = sign(te)
            else:
                row[f"{method}_stable"] = np.nan
                row[f"{method}_test_sign"] = np.nan
        # İki bölmenin test işareti uyuşuyor mu?
        rs, cs = row.get("rank_test_sign"), row.get("calendar_test_sign")
        if np.isfinite(rs) and np.isfinite(cs):
            row["test_sign_disagree"] = rs != cs
        else:
            row["test_sign_disagree"] = np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    ap.add_argument("--output", type=Path, default=OUT)
    ap.add_argument("--symbol", default="BIST_ASELS", help="bars_per_day örnek sembolü")
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    events = pd.read_csv(args.input, low_memory=False)
    events["event_ts"] = pd.to_datetime(events["event_ts"], utc=True)
    bpd = bars_per_day(args.symbol)

    # Eski bölme (dosyada zaten var; güvenlik için yeniden hesapla ve karşılaştır).
    events["split_rank"] = rank_time_split(events)
    stored = events.get("time_split")
    rank_matches = None
    if stored is not None:
        rank_matches = bool((stored.astype(str).to_numpy() == events["split_rank"].astype(str).to_numpy()).all())

    # Ortak takvim bölme (horizon kadar geri kaydırılmış; kuyruk unlabeled).
    calendar_parts = []
    meta = {}
    for interval in sorted(events["interval"].dropna().unique()):
        mask = events["interval"] == interval
        sub = events.loc[mask].copy()
        split, m = calendar_time_split(
            sub,
            horizon_bars=PRIMARY_HORIZON.get(str(interval), 60),
            bars_per_day=bpd.get(str(interval)),
            group_cols=("interval",),
        )
        sub = sub.assign(split_calendar=split)
        calendar_parts.append(sub)
        meta[str(interval)] = m.as_dict()
    events = pd.concat(calendar_parts, ignore_index=True)

    long = []
    for interval in sorted(events["interval"].dropna().unique()):
        for horizon in HORIZONS.get(str(interval), (5, 20, 40, 60)):
            long.append(aggregate(events, "split_rank", "rank", interval, horizon))
            long.append(aggregate(events, "split_calendar", "calendar", interval, horizon))
    long_df = pd.concat(long, ignore_index=True)
    wide_df = wide(long_df)

    long_df.to_csv(args.output / "comparison_long.csv", index=False)
    wide_df.to_csv(args.output / "comparison_wide.csv", index=False)

    def rate(col: str) -> float | None:
        s = wide_df[col].dropna()
        return float(s.mean()) if len(s) else None

    def count(col: str, value) -> int:
        return int((wide_df[col] == value).sum())

    summary = {
        "input": str(args.input),
        "events": int(len(events)),
        "intervals": sorted(events["interval"].dropna().unique().tolist()),
        "bars_per_day": bpd,
        "split_meta": meta,
        "rank_matches_stored_column": rank_matches,
        "cells": int(len(wide_df)),
        "cells_with_both_tests": int(wide_df["test_sign_disagree"].notna().sum()),
        "test_sign_disagree_count": count("test_sign_disagree", True),
        "test_sign_disagree_rate": rate("test_sign_disagree"),
        "rank_stable_rate": rate("rank_stable"),
        "calendar_stable_rate": rate("calendar_stable"),
        "min_n": MIN_N,
        "k1_1d_horizon_60_excluded": True,
    }
    (args.output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
