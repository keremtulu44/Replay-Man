"""Replay sözleşmesi doğrulayıcıları (S4).

`research/specs/atk-process-contracts.json` içindeki `data_replay_contract`
ilkelerini uygular:
- bar_visibility: closed_bars_only
- pivot_visibility: confirmed_position_only
- higher_timeframe: last_completed_bar_asof_event
- identity: group, asset_id, source_hash, interval, ts_utc

Bu modül sinyal üretmez; yalnız sözleşme ihlalini bulur.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

CONTRACT_PATH = Path(__file__).resolve().parent.parent / "research" / "specs" / "atk-process-contracts.json"


def load_replay_contract(path: Path | str | None = None) -> dict:
    with open(path or CONTRACT_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def validate_strategy_replay(card: dict) -> list[str]:
    """Strateji kartının replay sözleşmesi alanlarını denetler."""
    errors: list[str] = []
    contract = load_replay_contract()["data_replay_contract"]
    outcomes = card.get("outcomes", {})
    if not outcomes.get("benchmark"):
        errors.append("outcomes.benchmark eksik (XU100_excess / asset_class_reference)")
    if not outcomes.get("mfe_mae"):
        errors.append("outcomes.mfe_mae true olmalı")
    if not outcomes.get("costs"):
        errors.append("outcomes.costs boş olmamalı")
    validation = card.get("validation", {})
    if validation.get("common_calendar") is not True:
        errors.append("validation.common_calendar true olmalı")
    if not validation.get("split_dates"):
        errors.append("validation.split_dates eksik")
    if card.get("execution") not in {"research_only", "deferred_execution_portfolio"}:
        errors.append("execution research_only veya deferred_execution_portfolio olmalı")
    return errors


def check_events_within_closed_bars(events: pd.DataFrame, bars: pd.DataFrame,
                                    ts_col: str = "event_ts",
                                    bars_ts_col: str = "ts_utc") -> list[str]:
    """Olay zamanları, kapanmış bir bara denk gelmeli; gelecek bar kullanılmamalı."""
    errors: list[str] = []
    if ts_col not in events.columns:
        return [f"{ts_col} sütunu yok"]
    ev = pd.to_datetime(events[ts_col], utc=True)
    bts = pd.DatetimeIndex(pd.to_datetime(bars[bars_ts_col], utc=True))
    if bts.hasnans or not bts.is_monotonic_increasing:
        return ["bar zamanları eksiksiz/sıralı değil"]
    last = bts.max()
    future = ev[ev > last]
    if len(future):
        errors.append(f"{len(future)} olay, son kapanmış bardan sonra ({future.min()} > {last})")
    return errors


def check_htf_asof(events: pd.DataFrame, bars: pd.DataFrame, htf_bars: pd.DataFrame,
                   htf_interval: str, events_ts_col: str = "event_ts") -> list[str]:
    """Üst zaman bilgisi, o an için tamamlanmış son bara denk gelmeli.

    Olay anı `t` için kullanılan HTF barının kapanışı `htf_ts + interval <= t`
    olmalıdır. Violation varsa ihlal listesi döner.
    """
    errors: list[str] = []
    if "htf_ts" not in events.columns:
        return ["events.htf_ts sütunu yok; HTF as-of doğrulanamadı"]
    ev = pd.to_datetime(events[events_ts_col], utc=True)
    used = pd.to_datetime(events["htf_ts"], utc=True)
    dur = pd.Timedelta(htf_interval)
    bad = (used + dur) > ev
    if bad.any():
        errors.append(f"{int(bad.sum())} olay, tamamlanmamış HTF barı kullanıyor")
    return errors


def identity_columns_ok(events: pd.DataFrame) -> list[str]:
    contract = load_replay_contract()["data_replay_contract"]
    missing = [c for c in ("group", "asset_id", "interval", "event_ts") if c not in events.columns]
    return [f"kimlik sütunu eksik: {c}" for c in missing]
