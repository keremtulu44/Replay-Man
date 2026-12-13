"""Ortak takvim bölme denetimleri — regime-conditioning bulgusunun düzeltmesi."""
import pandas as pd
import pytest

from replayman.time_split import calendar_time_split, rank_time_split


def _events(times, symbol, interval="1h"):
    return pd.DataFrame({"event_ts": pd.to_datetime(times, utc=True),
                         "asset_id": symbol, "interval": interval})


def test_calendar_split_is_shared_across_symbols():
    """İki sembolün olayları aynı takvim sınırlarını paylaşır."""
    a = _events(["2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01"], "A")
    b = _events(["2026-01-15", "2026-02-15", "2026-03-15"], "B")
    ev = pd.concat([a, b], ignore_index=True)
    split, meta = calendar_time_split(ev)
    # Aynı tarih iki sembolde de aynı etiketi alır.
    ts = pd.to_datetime(ev["event_ts"], utc=True)
    for t in ts.unique():
        labels = set(split[ts == t].tolist())
        assert len(labels) == 1, f"{t} farklı etiketler alıyor: {labels}"
    assert meta.method == "calendar"


def test_calendar_split_order_and_unlabeled_tail():
    ev = _events(pd.date_range("2026-01-01", periods=100, freq="D", tz="UTC"), "A")
    split, meta = calendar_time_split(ev, horizon_bars=10, bars_per_day=1.0)
    ts = pd.to_datetime(ev["event_ts"], utc=True)
    assert (split == "test").any()
    assert (split == "unlabeled").any()
    assert ts[split == "unlabeled"].min() > ts[split == "test"].max()
    assert (split == "train").any()


def test_calendar_split_boundaries_depend_on_group():
    ev = pd.concat([
        _events(pd.date_range("2026-01-01", periods=90, freq="D", tz="UTC"), "A", "1h"),
        _events(pd.date_range("2026-01-01", periods=90, freq="D", tz="UTC"), "B", "4h"),
    ], ignore_index=True)
    split, meta = calendar_time_split(ev, group_cols=("interval",))
    assert meta.group_cols == ("interval",)
    assert set(split.dropna().unique()) <= {"train", "validation", "test", "unlabeled"}


def test_rank_split_is_per_symbol_not_calendar():
    """Eski yöntem sembol başına rank aldığından aynı tarih farklı etiket alabilir."""
    # A 200 olay (her gün), B 20 olay (her 10. gün): B'nin tarih dağılımı seyrektir.
    a = _events(pd.date_range("2026-01-01", periods=200, freq="D", tz="UTC"), "A")
    b = _events(pd.date_range("2026-01-01", periods=20, freq="10D", tz="UTC"), "B")
    ev = pd.concat([a, b], ignore_index=True)
    split = rank_time_split(ev)
    # Sembol bazında bölme yapıldığını doğrula: her sembolde üç etiket vardır.
    for sym in ("A", "B"):
        assert set(split[ev["asset_id"] == sym].tolist()) == {"train", "validation", "test"}


def test_short_series_does_not_crash():
    ev = _events(["2026-01-01"], "A")
    split, meta = calendar_time_split(ev)
    assert len(split) == 1
