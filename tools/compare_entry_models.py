"""Giriş modeli karşılaştırması: `signal_close` (eski) vs `next_open` (yeni, adlandırılmış).

Eski yöntem **korunur** ve ayrı etiketlenir. `next_open` girişi sinyal barını izleyen
barın açılışıdır; olay kapanışta biliniyorsa bile aynı kapanıştan garantili işlem
varsayımı yapılmaz. Maliyet, kayma ve komisyon **eklenmez**.

Olaylar (tek sembol / seçili sembol / evren — `replayman.scope`):
- `swing_high_reversal` / `swing_low_reversal`: teyitli pivottan sonra dönüş tezi
  (olay, teyit barında bilinir).
- `sma20_cross_up` / `sma20_cross_down`: kapanışın SMA20'yi kesmesi.

Çıktı: `entry_model_events.csv`, `entry_model_comparison.csv`, `summary.json`, `run.json`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from replayman import outcomes, runlog
from replayman import scope as _scope
from replayman.replay import causal_features
from replayman.swings import SwingConfig, confirmed_swings

DATA = Path("data/ohlcv")
HORIZONS = (5, 20, 60)


def events_for(bars: pd.DataFrame, features: pd.DataFrame) -> pd.DataFrame:
    rows = []
    swings = confirmed_swings(bars, features, config=SwingConfig(2, 2))
    for row in swings.itertuples():
        rows.append({
            "event": "swing_high_reversal" if row.kind == "high" else "swing_low_reversal",
            "thesis_direction": "down" if row.kind == "high" else "up",
            "known_at_position": int(row.confirmed_position),
            "pivot_position": int(row.pivot_position),
        })
    sma20 = bars["close"].rolling(20, min_periods=20).mean()
    close = bars["close"]
    up = (close > sma20) & (close.shift(1) <= sma20.shift(1))
    down = (close < sma20) & (close.shift(1) >= sma20.shift(1))
    for mask, name, direction in ((up, "sma20_cross_up", "up"), (down, "sma20_cross_down", "down")):
        for position in bars.index[mask.fillna(False)]:
            rows.append({"event": name, "thesis_direction": direction,
                         "known_at_position": int(position), "pivot_position": np.nan})
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame["event_ts"] = bars["ts_utc"].to_numpy()[frame["known_at_position"].to_numpy()]
    return frame


def gap_stats(bars: pd.DataFrame, positions: pd.Series) -> dict:
    close = bars["close"].to_numpy(float)
    open_ = bars["open"].to_numpy(float)
    gaps = []
    for position in positions:
        nxt = int(position) + 1
        if nxt < len(bars) and close[position] > 0:
            gaps.append(open_[nxt] / close[position] - 1)
    if not gaps:
        return {"gap_median": np.nan, "gap_abs_over_1pct": np.nan, "gap_n": 0}
    gaps = np.array(gaps)
    return {"gap_median": float(np.median(gaps)),
            "gap_abs_over_1pct": float((np.abs(gaps) > 0.01).mean()),
            "gap_n": int(len(gaps))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--symbols", help="ASELS,THYAO (boşsa tam evren)")
    parser.add_argument("--intervals", default="1h,4h,1d")
    parser.add_argument("--out", type=Path, default=Path("research/runs/entry-models"))
    parser.add_argument("--start", default=None)
    parser.add_argument("--end", default=None)
    args = parser.parse_args(argv)

    symbols = tuple(s.strip() for s in (args.symbols or "").split(",") if s.strip()) or None
    intervals = tuple(i.strip() for i in args.intervals.split(",") if i.strip())
    args.out.mkdir(parents=True, exist_ok=True)
    run_scope = _scope.Scope(symbols=symbols, intervals=intervals, start=args.start, end=args.end,
                             output_dir=args.out.as_posix(),
                             label="single_symbol" if symbols and len(symbols) == 1 else
                             "selected_symbols" if symbols else "universe")
    run_scope.install()
    info = _scope.describe(DATA, run_scope)
    record = runlog.RunRecord(study_id="entry-model-comparison", output_dir=args.out,
                              scope={"label": run_scope.label, "resolved": info},
                              params={"symbols": symbols, "intervals": intervals,
                                      "start": args.start, "end": args.end})
    record.code, record.data = runlog.code_version(), runlog.data_version()
    record.notes.append("Eski yöntem signal_close olarak korunur; next_open ayrı etiketlenir. "
                        "Maliyet/kayma varsayımı yok.")
    record.warnings.extend(info["warnings"])

    per_group: list[pd.DataFrame] = []
    summaries: list[dict] = []
    for path in _scope.bar_paths(DATA):
        if path.stem not in intervals:
            continue
        bars = _scope.load(path)
        if len(bars) < 80:
            continue
        features = causal_features(bars)
        events = events_for(bars, features)
        if events.empty:
            continue
        events["group"], events["asset_id"], events["interval"] = \
            path.parts[-5], path.parts[-4], path.stem
        events = events[events["known_at_position"] < len(bars) - max(HORIZONS)]
        if events.empty:
            continue
        parts = []
        for model in outcomes.ENTRY_MODELS:
            out = outcomes.attach_outcomes(events, bars, horizons=HORIZONS, entry_model=model)
            out["entry_model"] = model
            parts.append(out)
        combined = pd.concat(parts, ignore_index=True)
        per_group.append(combined)
        gaps = gap_stats(bars, events["known_at_position"])
        for model in outcomes.ENTRY_MODELS:
            subset = combined[combined["entry_model"] == model]
            for horizon in HORIZONS:
                column = f"directional_return_{horizon}"
                values = subset[column].dropna()
                summaries.append({
                    "interval": path.stem, "model": model, "horizon": horizon,
                    "events": int(len(subset)), "ready": int(len(values)),
                    "median_return": float(values.median()) if len(values) else np.nan,
                    "positive_rate": float((values > 0).mean()) if len(values) else np.nan,
                    **gaps,
                })
    _scope.Scope.clear()
    if not per_group:
        record.finish(status="failed", error="olay üretilmedi")
        print(f"[failed] {args.out}")
        return 1
    events_all = pd.concat(per_group, ignore_index=True)
    events_all.to_csv(args.out / "entry_model_events.csv", index=False)
    comparison = (pd.DataFrame(summaries)
                  .groupby(["interval", "horizon", "model"], as_index=False)
                  .agg(events=("events", "sum"), ready=("ready", "sum"),
                       median_return=("median_return", "median"),
                       positive_rate=("positive_rate", "mean"),
                       gap_median=("gap_median", "median"),
                       gap_abs_over_1pct=("gap_abs_over_1pct", "mean")))
    comparison.to_csv(args.out / "entry_model_comparison.csv", index=False)
    (args.out / "summary.json").write_text(json.dumps({
        "events": int(len(events_all)),
        "symbols": int(events_all["asset_id"].nunique()),
        "intervals": sorted(events_all["interval"].unique()),
        "models": list(outcomes.ENTRY_MODELS),
        "note": "Betimleyici karşılaştırma; işlem stratejisi veya başarı iddiası değildir.",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    payload = record.finish()
    print(comparison.to_string(index=False))
    print(f"[completed] {len(events_all)} olay, kod={payload['code']['label']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
