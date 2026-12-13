"""Bir sembol/periyot için as-of bağlam etiketleri üretir (S1).

Örnek:
    .venv/bin/python -m tools.build_context_labels --symbol BIST_ASELS --interval 4h
    .venv/bin/python -m tools.build_context_labels --symbol BIST_ASELS --interval 4h --include-deferred

Çıktı: research/measurements/context-labels/<sembol>_<periyot>_labels.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from replayman.context_labels import compute_context_labels, load_registry
from replayman.replay import load_bars

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ohlcv"
OUT = ROOT / "research" / "measurements" / "context-labels"


def find_bars(symbol: str, interval: str) -> Path:
    matches = sorted(DATA.glob(f"*/{symbol}/*/bars/{interval}.csv"))
    if not matches:
        raise SystemExit(f"bulunamadı: {symbol} {interval} ({DATA})")
    return matches[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="BIST_ASELS")
    ap.add_argument("--interval", default="4h")
    ap.add_argument("--include-deferred", action="store_true")
    args = ap.parse_args()

    path = find_bars(args.symbol, args.interval)
    bars = load_bars(path)
    benchmark = None
    bench_matches = sorted(DATA.glob(f"bist_indices/IDX_XU100/*/bars/{args.interval}.csv"))
    if bench_matches:
        benchmark = {"XU100": load_bars(bench_matches[0])}

    labels = compute_context_labels(bars, benchmarks=benchmark,
                                    include_deferred=args.include_deferred)
    out = pd.concat([bars[["ts_utc", "close"]].reset_index(drop=True),
                     labels.reset_index(drop=True)], axis=1)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{args.symbol}_{args.interval}_labels.csv"
    out.to_csv(target, index=False)

    print(f"kaynak: {path}")
    print(f"bar: {len(out)}  çıktı: {target}")
    print("\nbağlam dağılımları:")
    for cid in labels.columns:
        counts = labels[cid].value_counts(dropna=True)
        total = int(labels[cid].notna().sum())
        parts = "  ".join(f"{k}={v}" for k, v in counts.items())
        print(f"  {cid:16s} n={total:5d}  {parts}")


if __name__ == "__main__":
    main()
