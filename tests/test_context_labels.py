"""Bağlam kayıt defteri ve as-of etiketleme denetimleri (S1).

Ağa çıkmaz; sentetik barlarla çalışır.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from replayman.context_labels import (
    asof_htf_labels,
    compute_context_labels,
    htf_trend_labels,
    load_registry,
    validate_registry,
)


def make_bars(n: int = 400, seed: int = 11, freq: str = "4h",
              start: str = "2025-01-01") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    ret = rng.normal(0, 0.01, n)
    close = 100 * np.cumprod(1 + ret)
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.004, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.004, n)))
    volume = rng.integers(1000, 10000, n).astype(float)
    ts = pd.date_range(start, periods=n, freq=freq, tz="UTC")
    return pd.DataFrame({
        "ts_utc": ts, "open": open_, "high": high, "low": low, "close": close,
        "volume": volume, "asset_id": "TEST", "interval": "4h",
        "session_date": ts.strftime("%Y-%m-%d"),
    })


def xu100_benchmark(bars: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"ts_utc": bars["ts_utc"], "close": bars["close"]})


def test_registry_is_valid():
    reg = load_registry()
    assert validate_registry(reg) == []


def test_active_and_deferred_contexts_present():
    reg = load_registry()
    ids = {c["id"] for c in reg["contexts"]}
    assert {"vol_regime", "market_dir", "trend_strength", "location", "momentum"} <= ids
    assert any(c["status"] == "deferred" for c in reg["contexts"])


def test_labels_columns_and_deferred_default():
    bars = make_bars()
    labels = compute_context_labels(bars, benchmarks={"XU100": xu100_benchmark(bars)})
    active = [c["id"] for c in load_registry()["contexts"] if c["status"] == "active"]
    assert set(active) <= set(labels.columns)
    # vol_regime beklenen üç banttan birini üretmeli
    assert set(labels["vol_regime"].dropna().unique()) <= {"low", "normal", "high"}
    # deferred bağlam varsayılan olarak NaN
    assert labels["session"].isna().all()
    assert labels["htf_trend"].isna().all()


def test_market_dir_needs_benchmark():
    bars = make_bars()
    without = compute_context_labels(bars)
    assert without["market_dir"].isna().all()
    with_bench = compute_context_labels(bars, benchmarks={"XU100": xu100_benchmark(bars)})
    assert with_bench["market_dir"].notna().any()
    assert set(with_bench["market_dir"].dropna().unique()) <= {"down", "flat", "up"}


def test_context_labels_are_causal():
    """Kesiden sonraki veri, keside kadarki etiketleri değiştirmemeli."""
    bars = make_bars()
    cut = 300
    full = compute_context_labels(bars, benchmarks={"XU100": xu100_benchmark(bars)})
    truncated = compute_context_labels(
        bars.iloc[:cut].reset_index(drop=True),
        benchmarks={"XU100": xu100_benchmark(bars.iloc[:cut].reset_index(drop=True))},
    )
    left = full.iloc[:cut].reset_index(drop=True)
    for column in left.columns:
        a, b = left[column], truncated[column]
        if a.dtype == object:
            assert (a.fillna("~") == b.fillna("~")).all(), f"{column} nedensel değil"
        else:
            np.testing.assert_allclose(a.to_numpy(float), b.to_numpy(float), equal_nan=True)


def test_htf_asof_uses_last_completed_bar():
    # 1 saatlik barlar; 4 saatlik üst zaman etiketleri.
    bars = make_bars(n=24, freq="1h", start="2025-01-01")
    htf = make_bars(n=6, freq="4h", start="2025-01-01")
    htf_labels = pd.Series(["A", "B", "C", "D", "E", "F"], dtype="object")
    out = asof_htf_labels(bars["ts_utc"], htf["ts_utc"], htf_labels, "4h")
    # İlk üst zaman barı 2025-01-01 04:00'te kapanır; ondan önce etiket yok.
    assert pd.isna(out.iloc[0])
    assert pd.isna(out.iloc[3])  # 03:00 -> henüz kapanmamış
    assert out.iloc[4] == "A"    # 04:00 -> tam kapanış
    assert out.iloc[7] == "A"    # 07:00 -> 08:00 kapanmamış
    assert out.iloc[8] == "B"


def test_htf_trend_labels_map_regime():
    bars = make_bars(n=24, freq="1h", start="2025-01-01")
    htf = make_bars(n=200, freq="4h", start="2024-01-01")
    out = htf_trend_labels(bars, htf, "4h")
    assert set(out.dropna().unique()) <= {"down", "flat", "up"}
    assert out.notna().any()
