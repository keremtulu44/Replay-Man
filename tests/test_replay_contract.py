"""Replay sözleşmesi doğrulayıcı denetimleri (S4)."""
from __future__ import annotations

import pandas as pd

from replayman.replay_contract import (
    check_events_within_closed_bars,
    check_htf_asof,
    identity_columns_ok,
    load_replay_contract,
    validate_strategy_replay,
)


def card():
    return {
        "id": "x", "version": "1",
        "universe": {"groups": ["bist_equities"], "intervals": ["4h"]},
        "context": {"operator": "event", "operands": ["close_break"], "known_at": "bar_close"},
        "setup": {"operator": "event", "operands": ["close_break"], "known_at": "bar_close"},
        "trigger": {"operator": "event", "operands": ["close_break"], "known_at": "bar_close"},
        "invalidation": {"operator": "event", "operands": ["close_break"], "known_at": "bar_close"},
        "indicators": [],
        "outcomes": {"horizons": [5, 20, 60], "benchmark": "XU100_excess", "mfe_mae": True,
                     "costs": [0.0, 0.0025]},
        "validation": {"chronological_split": [0.6, 0.2, 0.2], "common_calendar": True,
                       "split_dates": ["2026-07-01", "2026-09-01", "2026-11-13"],
                       "minimum_symbols": 70, "parameter_neighbourhood": True,
                       "preserve_negative_results": True},
        "execution": "research_only",
    }


def bars(n=20):
    ts = pd.date_range("2026-01-01", periods=n, freq="4h", tz="UTC")
    return pd.DataFrame({"ts_utc": ts, "close": range(n)})


def test_contract_loads():
    assert load_replay_contract()["data_replay_contract"]["bar_visibility"] == "closed_bars_only"


def test_valid_card_has_no_replay_errors():
    assert validate_strategy_replay(card()) == []


def test_missing_benchmark_flagged():
    c = card()
    c["outcomes"]["benchmark"] = None
    assert any("benchmark" in e for e in validate_strategy_replay(c))


def test_events_after_last_bar_flagged():
    b = bars()
    events = pd.DataFrame({"event_ts": [b["ts_utc"].max() + pd.Timedelta("4h")]})
    errors = check_events_within_closed_bars(events, b)
    assert errors


def test_events_within_bars_ok():
    b = bars()
    events = pd.DataFrame({"event_ts": [b["ts_utc"].iloc[-1]]})
    assert check_events_within_closed_bars(events, b) == []


def test_incomplete_htf_bar_flagged():
    b = bars(n=20)
    # 4 saatlik bar 08:00'de kapanıyor; 07:00'de olay onu kullanmamalı
    events = pd.DataFrame({"event_ts": [pd.Timestamp("2026-01-01 07:00", tz="UTC")],
                           "htf_ts": [pd.Timestamp("2026-01-01 04:00", tz="UTC")]})
    errors = check_htf_asof(events, b, b, "4h")
    assert errors


def test_completed_htf_bar_ok():
    b = bars(n=20)
    events = pd.DataFrame({"event_ts": [pd.Timestamp("2026-01-01 08:00", tz="UTC")],
                           "htf_ts": [pd.Timestamp("2026-01-01 04:00", tz="UTC")]})
    assert check_htf_asof(events, b, b, "4h") == []


def test_identity_columns():
    b = bars()
    good = pd.DataFrame({"group": ["bist_equities"], "asset_id": ["A"], "interval": ["4h"],
                         "event_ts": [b["ts_utc"].iloc[0]]})
    assert identity_columns_ok(good) == []
    assert identity_columns_ok(pd.DataFrame({"event_ts": [b["ts_utc"].iloc[0]]}))
