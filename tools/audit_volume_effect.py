"""Hacim ailesinin sıfır hacimli barlardan ne kadar etkilendiğini ölçer.

Amaç: "ilk saatlik mumun hacmi 0 yazılı" bulgusunun **hangi olaylara** dokunduğunu
sayıyla göstermek. Hacim **tamamlanmaz, düzeltilmez, sıfır 'nötr' sayılmaz**;
yalnız mevcut tanımlarla (RVOL, rolling VWAP, AVWAP, POC/value area) hangi
olayların sıfır hacimli barda tetiklendiği sayılır.

Çıktı: `research/catalog/data_quality/volume_effect.csv`
  interval, group, event, events_total, events_on_zero_volume,
  events_on_first_bar, share_on_zero_volume
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from replayman import dataquality
from replayman import scope as _scope
from replayman.replay import causal_features, load_bars
from tools.measure_cilt1_p2_p6 import indicators

DATA = Path("data/ohlcv")
OUT = Path("research/catalog/data_quality")
VOLUME_GROUPS = {"bist_equities", "metals", "energy"}
VOLUME_EVENTS = ("rvol_high_up", "rvol_high_down", "vwap_cross_up", "vwap_cross_down",
                 "avwap_cross_up", "avwap_cross_down", "low_volume_progress_loss",
                 "poc_cross_up", "poc_cross_down", "value_area_accept",
                 "value_area_reject_up", "value_area_reject_down")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intervals", default="1h,1d")
    parser.add_argument("--out", type=Path, default=OUT / "volume_effect.csv")
    args = parser.parse_args(argv)
    intervals = {i.strip() for i in args.intervals.split(",") if i.strip()}

    paths = [p for p in _scope.bar_paths(DATA)
             if p.stem in intervals and p.parts[-5] in VOLUME_GROUPS]
    rows: list[dict] = []
    for path in paths:
        bars = load_bars(path)
        if len(bars) < 100:
            continue
        features = causal_features(bars)
        flags = indicators(bars, features)
        status = dataquality.volume_status(bars)
        first = bars.sort_values("ts_utc").groupby("session_date").head(1).index
        is_first = bars.index.isin(first)
        zero = (status == "supplied_zero").to_numpy()
        for event in VOLUME_EVENTS:
            if event not in flags.columns:
                continue
            mask = flags[event].fillna(False).to_numpy()
            if not mask.any():
                continue
            rows.append({
                "interval": path.stem,
                "group": path.parts[-5],
                "asset_id": path.parts[-4],
                "event": event,
                "events_total": int(mask.sum()),
                "events_on_zero_volume": int((mask & zero).sum()),
                "events_on_first_bar": int((mask & is_first).sum()),
            })
    if not rows:
        print("hacim olayı bulunamadı")
        return 1
    frame = pd.DataFrame(rows)
    frame["share_on_zero_volume"] = frame.events_on_zero_volume / frame.events_total
    summary = (frame.groupby(["interval", "group", "event"])
               .agg(events_total=("events_total", "sum"),
                    events_on_zero_volume=("events_on_zero_volume", "sum"),
                    events_on_first_bar=("events_on_first_bar", "sum"),
                    series=("asset_id", "nunique"))
               .reset_index())
    summary["share_on_zero_volume"] = summary.events_on_zero_volume / summary.events_total
    args.out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.out.with_name("volume_effect_by_asset.csv"), index=False)
    summary.to_csv(args.out, index=False)
    print(summary.to_string(index=False))
    print(f"\n-> {args.out} ({len(summary)} satır), {args.out.with_name('volume_effect_by_asset.csv')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
