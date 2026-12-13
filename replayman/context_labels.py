"""Bağlam kayıt defteri ve as-of bağlam etiketleri (S1).

Kayıt defteri: `research/specs/context-registry.json` — her bağlam önceden
dondurulmuş tanım, kaynak sütun, bantlar ve `known_at` içerir. Bu modül o
kaydı yükler, çalıştırır ve bir bar tablosuna as-of bağlam etiketleri ekler.

Sözleşmeler:
- Etiketler yalnız o ana kadar kapanmış barlardan türetilir (gelecek veri yok).
- Üst zaman dilimi bağlamı yalnız o an için **tamamlanmış** son barı kullanır.
- Kaynağı olmayan bağlam NaN üretir; sessizce sıfır varsaymaz.
- `status: deferred` bağlam varsayılan olarak üretmez; `include_deferred=True`
  gerektirir (ve bunu açıkça yazar).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .research_features import build_feature_matrix, regime_features

REGISTRY_PATH = Path(__file__).resolve().parent.parent / "research" / "specs" / "context-registry.json"
KNOWN_AT_ALLOWED = ("bar_close", "confirmed_pivot", "completed_higher_timeframe")


# --------------------------------------------------------------------------
# kayıt defteri
# --------------------------------------------------------------------------

def load_registry(path: Path | str | None = None) -> dict:
    """JSON kayıt defterini yükler."""
    with open(path or REGISTRY_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def validate_registry(reg: dict) -> list[str]:
    """Kayıt defteri bütünlüğü. Hata listesi döner (boş = geçerli)."""
    errors: list[str] = []
    if reg.get("schema_version") != 1:
        errors.append("schema_version 1 olmalı")
    contexts = reg.get("contexts")
    if not isinstance(contexts, list) or not contexts:
        return errors + ["contexts dizi olmalı ve boş olmamalı"]
    ids = [c.get("id") for c in contexts]
    if len(set(ids)) != len(ids):
        errors.append("yinelenen bağlam id var")
    for ctx in contexts:
        for field in ("id", "implementation", "known_at", "status", "bands", "source"):
            if field not in ctx:
                errors.append(f"{ctx.get('id', '?')}: eksik alan {field}")
        if ctx.get("known_at") not in KNOWN_AT_ALLOWED:
            errors.append(f"{ctx.get('id', '?')}: geçersiz known_at {ctx.get('known_at')}")
        if ctx.get("status") not in ("active", "deferred"):
            errors.append(f"{ctx.get('id', '?')}: geçersiz status {ctx.get('status')}")
        if ctx.get("implementation") not in IMPLEMENTATIONS:
            errors.append(f"{ctx.get('id', '?')}: bilinmeyen implementation {ctx.get('implementation')}")
        if not isinstance(ctx.get("bands"), list) or not ctx.get("bands"):
            errors.append(f"{ctx.get('id', '?')}: bands boş olmamalı")
    return errors


# --------------------------------------------------------------------------
# bantlayıcılar
# --------------------------------------------------------------------------

def _band(values: pd.Series, edges: list[float], labels: list[str]) -> pd.Series:
    """Sayısal seriyi önceden dondurulmuş bantlara ayırır. NaN -> NaN."""
    cats = pd.cut(values, [-np.inf, *edges, np.inf], labels=labels, include_lowest=True)
    return cats.astype("object")


def band_hv_percentile(matrix: pd.DataFrame) -> pd.Series:
    return _band(matrix["hv_percentile"], [0.33, 0.66], ["low", "normal", "high"])


def band_market_dir(matrix: pd.DataFrame) -> pd.Series:
    return _band(matrix["bm_xu100_ret20"], [-0.02, 0.02], ["down", "flat", "up"])


def band_adx(matrix: pd.DataFrame) -> pd.Series:
    return _band(matrix["adx"], [20, 40], ["weak", "medium", "strong"])


def band_bb_pos(matrix: pd.DataFrame) -> pd.Series:
    return _band(matrix["bb_pos"], [0.25, 0.75], ["low", "mid", "high"])


def band_rsi(matrix: pd.DataFrame) -> pd.Series:
    return _band(matrix["rsi"], [30, 70], ["oversold", "neutral", "overbought"])


def band_ma_regime(matrix: pd.DataFrame) -> pd.Series:
    return matrix["regime_ma"].map({-1: "below", 0: "near", 1: "above"}).astype("object")


def band_squeeze(matrix: pd.DataFrame) -> pd.Series:
    return matrix["squeeze"].map({0: "no", 1: "yes"}).astype("object")


def band_rvol(matrix: pd.DataFrame) -> pd.Series:
    return _band(matrix["rvol"], [0.8, 1.2], ["low", "normal", "high"])


def band_session(matrix: pd.DataFrame) -> pd.Series:
    dow = matrix["dow"]
    hour = matrix["hour"]
    out = pd.Series(np.nan, index=matrix.index, dtype="object")
    weekday = dow < 5
    out[(~weekday)] = "weekend"
    out[weekday & (hour < 10)] = "weekday_open"
    out[weekday & (hour >= 10) & (hour < 16)] = "weekday_session"
    out[weekday & (hour >= 16)] = "weekday_close"
    return out


def band_htf_trend(matrix: pd.DataFrame) -> pd.Series:
    """Üst zaman dilimi etiketi ayrı as-of adımıyla verilir; burada NaN."""
    return pd.Series(np.nan, index=matrix.index, dtype="object")


IMPLEMENTATIONS = {
    "band_hv_percentile": band_hv_percentile,
    "band_market_dir": band_market_dir,
    "band_adx": band_adx,
    "band_bb_pos": band_bb_pos,
    "band_rsi": band_rsi,
    "band_ma_regime": band_ma_regime,
    "band_squeeze": band_squeeze,
    "band_rvol": band_rvol,
    "band_session": band_session,
    "band_htf_trend": band_htf_trend,
}


# --------------------------------------------------------------------------
# üretim
# --------------------------------------------------------------------------

def compute_context_labels(
    bars: pd.DataFrame,
    registry: dict | None = None,
    benchmarks: dict[str, pd.DataFrame] | None = None,
    include_deferred: bool = False,
) -> pd.DataFrame:
    """Bir bar tablosuna as-of bağlam etiketleri ekler.

    `bars` en az open/high/low/close ve ts_utc içermelidir. `benchmarks` verilmezse
    `cross_market` gerektiren bağlamlar NaN olur.
    """
    reg = registry or load_registry()
    contexts = reg["contexts"]
    matrix = build_feature_matrix(bars, include_context=True, benchmarks=benchmarks)
    out = pd.DataFrame(index=bars.index)
    for ctx in contexts:
        cid = ctx["id"]
        if ctx.get("status") != "active" and not include_deferred:
            out[cid] = np.nan
            continue
        req = ctx.get("data_requirements", [])
        if "cross_market" in req and not benchmarks:
            out[cid] = np.nan
            continue
        if "volume" in req and "volume" not in bars:
            out[cid] = np.nan
            continue
        fn = IMPLEMENTATIONS[ctx["implementation"]]
        try:
            out[cid] = fn(matrix)
        except KeyError:
            out[cid] = np.nan
    return out


def asof_htf_labels(
    bars_ts,
    htf_ts,
    htf_labels,
    htf_interval: str | pd.Timedelta,
) -> pd.Series:
    """Her bar için o an için tamamlanmış son üst zaman dilimi etiketi.

    Üst zaman barının kapanış zamanı `htf_ts + htf_interval` kabul edilir; yalnız
    bu zaman bar zamanından önce veya ona eşitse kullanılır.
    """
    bts = pd.DatetimeIndex(pd.to_datetime(bars_ts, utc=True))
    hts = pd.DatetimeIndex(pd.to_datetime(htf_ts, utc=True))
    dur = pd.Timedelta(htf_interval)
    raw = hts + dur
    order = np.argsort(raw.asi8, kind="stable")
    close_sorted = raw[order]
    labels_arr = np.asarray(htf_labels, dtype=object)
    idx = close_sorted.searchsorted(bts, side="right") - 1
    out = pd.Series(np.nan, index=range(len(bts)), dtype="object")
    valid = idx >= 0
    if valid.any():
        out.iloc[np.flatnonzero(valid)] = labels_arr[order[idx[valid]]]
    return out


def htf_trend_labels(bars: pd.DataFrame, htf_bars: pd.DataFrame,
                     htf_interval: str | pd.Timedelta) -> pd.Series:
    """Üst zaman diliminin trend rejimini as-of etiketler (down/flat/up)."""
    htf = regime_features(htf_bars)
    mapping = {-1: "down", 0: "flat", 1: "up"}
    labels = htf["regime_trend"].map(mapping).astype("object")
    return asof_htf_labels(bars["ts_utc"], htf_bars["ts_utc"], labels, htf_interval)
