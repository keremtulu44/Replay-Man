"""Veri sözleşmesi denetimi (E03–E12) testleri."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from tools.audit_data_contract import (
    ROOT,
    check_e03,
    check_e04,
    check_e05,
    check_e06,
    check_e07,
    check_e08,
    check_e09,
    check_e10,
    check_e11,
    check_e12,
    run_audit,
    write_document,
)


def _write_bars(path: Path, ts: pd.DatetimeIndex, close: list[float]) -> pd.DataFrame:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame({
        "ts_utc": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "session_date": pd.to_datetime(ts, utc=True).tz_convert("Europe/Istanbul").strftime("%Y-%m-%d"),
        "open": close, "high": [c * 1.01 for c in close], "low": [c * 0.99 for c in close],
        "close": close, "volume": [100.0] * len(close),
    })
    df.to_csv(path, index=False)
    return df


def _index_row(group: str, asset_id: str, interval: str, path: Path, partial: int = 0) -> dict:
    return {"group": group, "asset_id": asset_id, "interval": interval,
            "rows": 10, "complete_rows": 10 - partial, "partial_rows": partial,
            "start_ts_utc": "2026-01-05T00:00:00Z", "end_ts_utc": "2026-01-09T00:00:00Z",
            "path": str(path)}


def test_e03_session_window(tmp_path):
    ts = pd.date_range("2026-01-05 06:30", periods=9, freq="h", tz="UTC")
    path = tmp_path / "bars" / "1h.csv"
    _write_bars(path, ts, [10 + i for i in range(9)])
    idx = pd.DataFrame([_index_row("bist_equities", "BIST_X", "1h", path)])
    out = check_e03(idx)
    assert out["status"] == "pass"
    assert out["evidence"]["gaps"] == []


def test_e03_flags_lunch_gap(tmp_path):
    # 09-12 ve 14-17: 13:00 boşluğu (öğle arası) işaretlenmeli
    ts = pd.DatetimeIndex(list(pd.date_range("2026-01-05 06:30", periods=4, freq="h", tz="UTC"))
                           + list(pd.date_range("2026-01-05 11:30", periods=4, freq="h", tz="UTC")))
    path = tmp_path / "bars" / "1h.csv"
    _write_bars(path, ts, list(range(len(ts))))
    idx = pd.DataFrame([_index_row("bist_equities", "BIST_X", "1h", path)])
    out = check_e03(idx)
    assert out["evidence"]["gaps"]


def test_e04_short_days(tmp_path):
    ts = pd.date_range("2026-01-05 06:30", periods=4, freq="h", tz="UTC")
    path = tmp_path / "bars" / "1h.csv"
    _write_bars(path, ts, [10, 11, 12, 13])
    idx = pd.DataFrame([_index_row("bist_equities", "BIST_X", "1h", path)])
    out = check_e04(idx)
    assert out["status"] == "pass"
    assert out["evidence"]["short_day_count"] == 1


def test_e05_partial_only_derived(tmp_path):
    h = tmp_path / "bars" / "1h.csv"
    _write_bars(h, pd.date_range("2026-01-05 06:30", periods=9, freq="h", tz="UTC"), list(range(9)))
    f = tmp_path / "bars" / "4h.csv"
    _write_bars(f, pd.date_range("2026-01-05 06:30", periods=2, freq="4h", tz="UTC"), [1, 2])
    idx = pd.DataFrame([_index_row("bist_equities", "BIST_X", "1h", h),
                        _index_row("bist_equities", "BIST_X", "4h", f, partial=1)])
    out = check_e05(idx)
    assert out["status"] == "pass"
    assert out["evidence"]["by_interval"]["1h"]["partial"] == 0
    assert out["evidence"]["by_interval"]["4h"]["partial"] == 1


def test_e06_comparison_scope(tmp_path):
    base = tmp_path / "series" / "bars"
    base.mkdir(parents=True, exist_ok=True)
    native = pd.DataFrame({
        "session_date": ["2026-01-05", "2026-01-06"],
        "open": [10, 11], "high": [11, 12], "low": [9, 10],
        "close": [10.5, 11.5], "volume": [100, 200], "stock_splits": [0.0, 0.0],
    })
    native.to_csv(base / "1d.csv", index=False)
    derived = pd.DataFrame({
        "session_date": ["2026-01-05", "2026-01-07"],
        "open": [10, 13], "high": [11, 14], "low": [9, 12],
        "close": [10.5, 13.5], "volume": [100, 300],
    })
    (tmp_path / "series" / "quality").mkdir(parents=True, exist_ok=True)
    derived.to_csv(tmp_path / "series" / "quality" / "1d_from_1h.csv", index=False)
    idx = pd.DataFrame([_index_row("bist_equities", "BIST_X", "1d", base / "1d.csv")])
    out = check_e06(idx)
    assert out["evidence"]["native_only_days"] == 1
    assert out["evidence"]["derived_only_days"] == 1
    assert out["status"] == "pass"


def test_e09_freshness_warns(tmp_path):
    idx = pd.DataFrame([_index_row("bist_equities", "BIST_X", "1d", tmp_path / "x.csv")])
    idx["end_ts_utc"] = "2020-01-01T00:00:00Z"
    out = check_e09(idx)
    assert out["status"] == "warn"
    assert out["evidence"]["age_days"] > 100


def test_e10_rollover_detected(tmp_path):
    ts = pd.DatetimeIndex(list(pd.date_range("2026-01-05 06:30", periods=6, freq="h", tz="UTC"))
                           + list(pd.date_range("2026-01-05 21:30", periods=6, freq="h", tz="UTC")))
    close = [10, 10, 10, 10, 10, 10, 20, 20, 20, 20, 20, 20]  # gün sınırında sıçrama
    path = tmp_path / "bars" / "1h.csv"
    _write_bars(path, ts, close)
    idx = pd.DataFrame([_index_row("energy", "OIL_BRENT", "1h", path)])
    catalog = pd.DataFrame([{"id": "OIL_BRENT", "category": "oil", "currency": "USD",
                             "asset_type": "future"}])
    out = check_e10(idx, catalog)
    assert out["evidence"]["jump_count"] >= 1
    assert out["status"] == "pass"


def test_e11_points_unit():
    catalog = pd.DataFrame([{"id": "IDX_XU100", "category": "bist_index", "currency": "POINTS",
                             "asset_type": "index"}])
    out = check_e11(catalog, pd.DataFrame())
    assert out["status"] == "pass"
    assert out["evidence"]["points_assets"][0]["id"] == "IDX_XU100"


def test_e07_e08_e12_code_evidence():
    assert check_e07(pd.DataFrame())["status"] == "pass"
    assert check_e08(ROOT)["status"] == "pass"
    assert check_e12(ROOT)["status"] == "pass"


def test_write_document(tmp_path):
    report = run_audit(ROOT / "config" / "settings.json", ROOT / "data" / "universe.csv",
                       ROOT / "data" / "ohlcv" / "index.csv")
    target = tmp_path / "data-contract.md"
    write_document(report, target)
    text = target.read_text(encoding="utf-8")
    assert "E03" in text and "E12" in text
    assert json.loads(json.dumps(report))["items"]["E03"]["title"]
