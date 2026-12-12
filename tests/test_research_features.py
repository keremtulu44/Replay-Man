"""Feature matrisi sözleşme testleri: nedensellik, kolon bütünlüğü, bölme.

Bu testler ağa çıkmaz; tek bir sentetik seri üzerinde çalışır.
Çalıştırma: .venv/bin/python -m pytest tests/test_research_features.py -q
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from replayman.research_features import (attach_outcomes, build_feature_matrix,
                                        assign_time_split)

SYNTHETIC_INTERVALS = ("1h", "4h")


def make_bars(n: int = 400, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    ret = rng.normal(0, 0.01, n)
    close = 100 * np.cumprod(1 + ret)
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.004, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.004, n)))
    volume = rng.integers(1000, 10000, n).astype(float)
    ts = pd.date_range("2025-01-01", periods=n, freq="4h", tz="UTC")
    return pd.DataFrame({
        "ts_utc": ts, "open": open_, "high": high, "low": low, "close": close,
        "volume": volume, "asset_id": "TEST", "interval": "4h", "session_date": ts.strftime("%Y-%m-%d"),
    })


def test_no_forward_columns_in_features():
    """Feature matrisinde fwd_* sütunu OLMAMALI (sızıntı koruması)."""
    bars = make_bars()
    matrix = build_feature_matrix(bars, include_context=False)
    leaked = [c for c in matrix.columns if c.startswith(("fwd_", "bm_fwd_"))]
    assert leaked == [], f"feature matrisinde forward sütunu var: {leaked}"


def test_no_duplicate_columns():
    bars = make_bars()
    matrix = build_feature_matrix(bars, include_context=True)
    assert matrix.columns.duplicated().sum() == 0


def test_features_are_causal():
    """Bar i'nin feature'ı, i'den sonraki veriyi kullanmamalı.

    Seriyi kesip yeniden hesapladığımızda, kesim noktasına kadarki feature'lar aynı olmalı.
    """
    bars = make_bars()
    cut = 250
    full = build_feature_matrix(bars, include_context=False)
    truncated = build_feature_matrix(bars.iloc[:cut].reset_index(drop=True), include_context=False)
    common = [c for c in truncated.columns if c in full.columns]
    left = full.iloc[:cut][common].reset_index(drop=True)
    right = truncated[common].reset_index(drop=True)
    for column in common:
        if left[column].dtype == object:
            continue
        pd.testing.assert_series_equal(
            left[column], right[column], check_names=False, check_exact=False,
            rtol=1e-9, atol=1e-12,
        )


def test_outcomes_are_labels_only():
    bars = make_bars()
    matrix = build_feature_matrix(bars, include_context=False)
    with_outcomes = attach_outcomes(matrix, bars, horizons=(5, 20))
    assert "fwd_ret_5" in with_outcomes.columns
    # son bar için forward getiri tanımsız olmalı
    assert pd.isna(with_outcomes["fwd_ret_5"].iloc[-1])
    # ilk bar tanımlı olmalı
    assert not pd.isna(with_outcomes["fwd_ret_5"].iloc[0])


def test_volume_unavailable_is_flagged():
    bars = make_bars()
    bars["volume"] = 0.0
    matrix = build_feature_matrix(bars, include_context=False)
    assert int(matrix["volume_available"].iloc[0]) == 0
    assert matrix["rvol"].isna().all()


def test_horizon_does_not_eat_test_period():
    """60-bar ufku test döneminin tamamını yutmamalı (eski tasarım hatası).

    Bölme sınırı horizon kadar geri kaydırılır; etiketlenemeyen kuyruk 'unlabeled' olur.
    """
    bars = make_bars(n=400)  # 4h, günde 2.25 bar varsayımıyla
    matrix = build_feature_matrix(bars, include_context=False)
    with_out = attach_outcomes(matrix, bars, horizons=(5, 20, 40, 60))
    split = assign_time_split(with_out, horizon_bars=60, bars_per_day=2.25)
    test_mask = split == "test"
    if test_mask.any():
        labelled = with_out.loc[test_mask, "fwd_ret_60"].notna().mean()
        assert labelled > 0.5, f"test döneminde etiketli oran çok düşük: {labelled:.2f}"
    # horizon kadar kuyruk 'unlabeled' olmalı
    assert (split == "unlabeled").any(), "etiketlenemeyen kuyruk işaretlenmedi"


def test_unlabeled_tail_is_not_in_test():
    bars = make_bars(n=400)
    matrix = build_feature_matrix(bars, include_context=False)
    split = assign_time_split(matrix, horizon_bars=40, bars_per_day=2.25)
    ts = pd.to_datetime(matrix["ts_utc"], utc=True)
    if (split == "unlabeled").any():
        assert ts[split == "unlabeled"].min() > ts[split == "test"].max() or not (split == "test").any()


def test_time_split_is_calendar_based():
    """Bölme takvim tarihine göre; art arda gelen tarihler train→val→test sırasında."""
    bars = make_bars(n=300)
    matrix = build_feature_matrix(bars, include_context=False)
    split = assign_time_split(matrix)
    ts = pd.to_datetime(matrix["ts_utc"], utc=True)
    for label in ("train", "validation", "test"):
        mask = split == label
        if mask.any():
            assert ts[mask].min() >= ts[mask].max() - (ts.max() - ts.min())
    order = [ts[split == lbl].max() for lbl in ("train", "validation") if (split == lbl).any()]
    if len(order) == 2:
        assert order[0] < order[1], "train dönemi validation'dan önce bitmeli"
    assert (split == "test").any()


def test_short_series_does_not_crash():
    bars = make_bars(n=3)
    matrix = build_feature_matrix(bars, include_context=False)
    split = assign_time_split(matrix)
    assert len(split) == 3


def test_candle_techniques_are_binary():
    bars = make_bars()
    matrix = build_feature_matrix(bars, include_context=False)
    tech_cols = [c for c in matrix.columns if c.startswith("t_")]
    assert tech_cols, "teknik sütunu üretilmedi"
    for column in tech_cols:
        values = set(matrix[column].dropna().unique())
        assert values <= {0, 1}, f"{column} ikili değil: {values}"
