"""Replay-Man araştırma evreni — indikatör, teknik, bağlam ve sonuç üreticileri.

Bu modül `replayman/replay.py` içindeki mevcut replay motorunun (causal_features,
forward_outcomes, ReplayEngine) üzerine kurulur; onu değiştirmez.

Sözleşme:
- Tüm feature'lar YALNIZ mevcut ve geçmiş barlardan hesaplanır (nedensel).
- `attach_outcomes` ile eklenen forward sütunlar araştırma etiketidir, feature değildir.
- Hiçbir fonksiyon `forward_*` sütununu girdi olarak kullanmaz.

Aileler (bkz. research/specs/indicator-technique-inventory.md):
  momentum   : RSI, Stochastic, MACD, RSI divergence
  trend      : SMA/EMA, ADX/DMI, SuperTrend, Ichimoku
  volatility : ATR, Bollinger, Keltner, squeeze, historical vol percentile
  position   : daily pivot, confirmed S/R, Fibonacci, regression channel
  volume     : RVOL, VWAP/AVWAP, volume profile POC     (yalnız hacimli varlıklar)
  candle     : doji, marubozu, pin, long body, wick rejection  (TEK-01..05)
  pattern    : engulfing, harami, reclaim, inside bar          (TEK-06..09)
  sequence   : star, three soldiers/crows, continuation        (TEK-10..12)
  formation  : double top/bottom, compression breakout, probe reject (TEK-13..16)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .replay import causal_features

# --------------------------------------------------------------------------
# yardımcılar
# --------------------------------------------------------------------------

EPS = 1e-12


def _safe_div(a: pd.Series, b: pd.Series) -> pd.Series:
    return a.div(b.replace(0, np.nan).where(b.abs() > EPS))


def _ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def _rma(s: pd.Series, n: int) -> pd.Series:
    """Wilder ortalaması (RMA)."""
    return s.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


# --------------------------------------------------------------------------
# 1. İNDİKATÖRLER
# --------------------------------------------------------------------------


def momentum_features(bars: pd.DataFrame, rsi_n: int = 14, stoch_n: int = 14,
                      stoch_smooth: int = 3) -> pd.DataFrame:
    """RSI, Stochastic, MACD ve RSI divergence."""
    out = pd.DataFrame(index=bars.index)
    c, h, l = bars["close"].astype(float), bars["high"].astype(float), bars["low"].astype(float)
    delta = c.diff()

    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    ag, al = _rma(gain, rsi_n), _rma(loss, rsi_n)
    out["rsi"] = 100 - 100 / (1 + _safe_div(ag, al))

    ll = l.rolling(stoch_n, min_periods=stoch_n).min()
    hh = h.rolling(stoch_n, min_periods=stoch_n).max()
    out["stoch_k"] = 100 * _safe_div(c - ll, hh - ll)
    out["stoch_d"] = out["stoch_k"].rolling(stoch_smooth, min_periods=stoch_smooth).mean()

    ema12, ema26 = _ema(c, 12), _ema(c, 26)
    out["macd"] = ema12 - ema26
    out["macd_signal"] = _ema(out["macd"], 9)
    out["macd_hist"] = out["macd"] - out["macd_signal"]

    # RSI divergence: son 20 barda fiyat yeni dip/tepe, RSI yapmadı (kaba ama nedensel).
    roll = 20
    price_low = c.rolling(roll, min_periods=roll).min()
    price_high = c.rolling(roll, min_periods=roll).max()
    rsi_low = out["rsi"].rolling(roll, min_periods=roll).min()
    rsi_high = out["rsi"].rolling(roll, min_periods=roll).max()
    out["rsi_divergence_bull"] = ((c <= price_low) & (out["rsi"] > rsi_low + 5)).astype("int8")
    out["rsi_divergence_bear"] = ((c >= price_high) & (out["rsi"] < rsi_high - 5)).astype("int8")
    return out


def trend_features(bars: pd.DataFrame, atr: pd.Series | None = None) -> pd.DataFrame:
    """SMA/EMA, ADX/DMI, SuperTrend, Ichimoku."""
    out = pd.DataFrame(index=bars.index)
    c, h, l = bars["close"].astype(float), bars["high"].astype(float), bars["low"].astype(float)

    for n in (20, 50, 200):
        out[f"sma{n}"] = c.rolling(n, min_periods=n).mean()
        out[f"ema{n}"] = _ema(c, n)

    # ADX / DMI (Wilder)
    up_move = h.diff()
    down_move = -l.diff()
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=bars.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=bars.index)
    tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
    atr14 = _rma(tr, 14)
    plus_di = 100 * _safe_div(_rma(plus_dm, 14), atr14)
    minus_di = 100 * _safe_div(_rma(minus_dm, 14), atr14)
    dx = 100 * _safe_div((plus_di - minus_di).abs(), (plus_di + minus_di))
    out["plus_di"], out["minus_di"], out["adx"] = plus_di, minus_di, _rma(dx, 14)

    # SuperTrend(10,3)
    base_atr = atr if atr is not None else atr14
    hl2 = (h + l) / 2
    upper = hl2 + 3 * base_atr
    lower = hl2 - 3 * base_atr
    st = pd.Series(np.nan, index=bars.index)
    direction = pd.Series(0, index=bars.index, dtype="int8")
    for i in range(1, len(bars)):
        if np.isnan(upper.iloc[i]) or np.isnan(lower.iloc[i]):
            continue
        prev_st = st.iloc[i - 1] if not np.isnan(st.iloc[i - 1]) else lower.iloc[i]
        if c.iloc[i] > (prev_st if direction.iloc[i - 1] >= 0 else upper.iloc[i]):
            direction.iloc[i] = 1
            st.iloc[i] = lower.iloc[i] if direction.iloc[i - 1] <= 0 else max(lower.iloc[i], prev_st)
        else:
            direction.iloc[i] = -1
            st.iloc[i] = upper.iloc[i] if direction.iloc[i - 1] >= 0 else min(upper.iloc[i], prev_st)
    out["supertrend"], out["supertrend_dir"] = st, direction

    # Ichimoku
    def _hl(n: int) -> pd.Series:
        return (h.rolling(n, min_periods=n).max() + l.rolling(n, min_periods=n).min()) / 2

    tenkan, kijun, senkou_a = _hl(9), _hl(26), (_hl(9) + _hl(26)) / 2
    senkou_b = _hl(52)
    # as-of: bulut 26 bar önce hesaplanan değerdir
    out["tenkan"], out["kijun"] = tenkan, kijun
    out["senkou_a"] = senkou_a.shift(26)
    out["senkou_b"] = senkou_b.shift(26)
    return out


def volatility_features(bars: pd.DataFrame, atr: pd.Series | None = None) -> pd.DataFrame:
    """ATR, Bollinger, Keltner, squeeze, historical vol yüzdelik."""
    out = pd.DataFrame(index=bars.index)
    c = bars["close"].astype(float)
    tr = pd.concat([bars["high"] - bars["low"],
                    (bars["high"] - c.shift(1)).abs(),
                    (bars["low"] - c.shift(1)).abs()], axis=1).max(axis=1)
    atr14 = atr if atr is not None else _rma(tr, 14)
    out["atr14"] = atr14
    out["atr_pct"] = _safe_div(atr14, c)

    ma20, sd20 = c.rolling(20, min_periods=20).mean(), c.rolling(20, min_periods=20).std()
    out["bb_upper"], out["bb_lower"] = ma20 + 2 * sd20, ma20 - 2 * sd20
    out["bb_mid"] = ma20
    out["bb_width"] = _safe_div(out["bb_upper"] - out["bb_lower"], ma20)
    out["bb_pos"] = _safe_div(c - out["bb_lower"], out["bb_upper"] - out["bb_lower"])

    kc_mid = _ema(c, 20)
    out["keltner_upper"], out["keltner_lower"] = kc_mid + 2 * atr14, kc_mid - 2 * atr14
    out["squeeze"] = ((out["bb_upper"] < out["keltner_upper"]) &
                      (out["bb_lower"] > out["keltner_lower"])).astype("int8")

    # historical vol yüzdelik (rejim)
    ret = c.pct_change()
    hv = ret.rolling(20, min_periods=20).std()
    out["hv20"] = hv
    out["hv_percentile"] = hv.rolling(250, min_periods=60).rank(pct=True)
    out["bb_width_percentile"] = out["bb_width"].rolling(250, min_periods=60).rank(pct=True)
    return out


def position_features(bars: pd.DataFrame, swings: pd.DataFrame | None = None,
                      atr: pd.Series | None = None) -> pd.DataFrame:
    """Önceki gün pivotu, teyitli S/R mesafesi, Fibonacci, regresyon kanalı."""
    out = pd.DataFrame(index=bars.index)
    c, h, l = bars["close"].astype(float), bars["high"].astype(float), bars["low"].astype(float)
    atr14 = atr if atr is not None else _rma(pd.concat(
        [h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1), 14)

    # Regression channel (geçmiş 60 bar, OLS)
    win = 60
    x = np.arange(win)
    x_mean = x.mean()
    var = ((x - x_mean) ** 2).sum()

    def _slope(v: np.ndarray) -> float:
        if np.isnan(v).any():
            return np.nan
        y_mean = v.mean()
        return float(((x - x_mean) * (v - y_mean)).sum() / var)

    out["reg_slope"] = c.rolling(win, min_periods=win).apply(_slope, raw=True)
    out["reg_slope_atr"] = _safe_div(out["reg_slope"] * win, atr14)

    # Fibonacci: teyitli swing çifti varsa 0.382/0.618 (yalnız bilinen swing'lerden)
    if swings is not None and len(swings):
        sw = swings.sort_values("confirmed_position")
        last_hi = np.nan
        last_lo = np.nan
        f382 = pd.Series(np.nan, index=bars.index)
        f618 = pd.Series(np.nan, index=bars.index)
        by_pos = {int(r["confirmed_position"]): r for r in sw.to_dict("records")}
        for i in range(len(bars)):
            if i in by_pos:
                r = by_pos[i]
                if r.get("kind") == "high":
                    last_hi = float(r["price"])
                elif r.get("kind") == "low":
                    last_lo = float(r["price"])
            if not (np.isnan(last_hi) or np.isnan(last_lo)):
                lo, hi = min(last_hi, last_lo), max(last_hi, last_lo)
                f382.iloc[i] = hi - 0.382 * (hi - lo)
                f618.iloc[i] = hi - 0.618 * (hi - lo)
        out["fib_382"], out["fib_618"] = f382, f618
        out["dist_fib382_atr"] = _safe_div((c - out["fib_382"]).abs(), atr14)
        out["dist_fib618_atr"] = _safe_div((c - out["fib_618"]).abs(), atr14)
    return out


def volume_features(bars: pd.DataFrame) -> pd.DataFrame:
    """RVOL, VWAP/AVWAP, volume profile POC. Hacimsiz varlıkta NaN döner."""
    out = pd.DataFrame(index=bars.index)
    v = bars["volume"].astype(float) if "volume" in bars else pd.Series(np.nan, index=bars.index)
    c, h, l = bars["close"].astype(float), bars["high"].astype(float), bars["low"].astype(float)
    if v.isna().all() or (v.fillna(0) == 0).all():
        for col in ("rvol", "vwap", "dist_vwap_atr", "avwap", "dist_avwap_atr", "poc", "dist_poc_atr"):
            out[col] = np.nan
        out["volume_available"] = 0
        return out

    out["rvol"] = _safe_div(v, v.rolling(20, min_periods=20).median())
    typical = (h + l + c) / 3
    cum_pv, cum_v = (typical * v).cumsum(), v.cumsum()
    out["vwap"] = _safe_div(cum_pv, cum_v)
    vwap = out["vwap"]
    out["avwap"] = _safe_div((typical * v).where(typical > vwap).cumsum(),
                             v.where(typical > vwap).cumsum())

    # rolling 60 bar volume profile POC (typical-price bin)
    win, bins = 60, 20

    def _poc(tp: np.ndarray, vol: np.ndarray) -> float:
        if np.isnan(tp).any() or np.isnan(vol).any() or tp.max() == tp.min():
            return np.nan
        hist, edges = np.histogram(tp, bins=bins, weights=vol)
        idx = int(np.argmax(hist))
        return float((edges[idx] + edges[idx + 1]) / 2)

    poc = pd.Series(np.nan, index=bars.index)
    for i in range(win - 1, len(bars)):
        poc.iloc[i] = _poc(typical.iloc[i - win + 1:i + 1].to_numpy(),
                           v.iloc[i - win + 1:i + 1].to_numpy())
    out["poc"] = poc
    out["volume_available"] = 1
    return out


# --------------------------------------------------------------------------
# 2. TEKNİKLER (mum davranışı, indikatör değil)
# --------------------------------------------------------------------------


def candle_techniques(bars: pd.DataFrame) -> pd.DataFrame:
    """TEK-01..05: tek mum davranışları."""
    out = pd.DataFrame(index=bars.index)
    o, h, l, c = (bars[x].astype(float) for x in ("open", "high", "low", "close"))
    rng = h - l
    body = (c - o).abs()
    upper = h - pd.concat([o, c], axis=1).max(axis=1)
    lower = pd.concat([o, c], axis=1).min(axis=1) - l
    bull = c > o

    br = _safe_div(body, rng)
    cl_pos = _safe_div(c - l, rng)
    up_r = _safe_div(upper, rng)
    lo_r = _safe_div(lower, rng)

    out["t_doji"] = (br < 0.10).astype("int8")
    out["t_marubozu_bull"] = (bull & (br > 0.90)).astype("int8")
    out["t_marubozu_bear"] = ((~bull) & (br > 0.90)).astype("int8")
    out["t_pin_lower"] = ((lo_r > 0.60) & (br < 0.30)).astype("int8")
    out["t_pin_upper"] = ((up_r > 0.60) & (br < 0.30)).astype("int8")
    out["t_long_bull"] = (bull & (br > 0.70) & (cl_pos > 0.90)).astype("int8")
    out["t_long_bear"] = ((~bull) & (br > 0.70) & (cl_pos < 0.10)).astype("int8")
    return out


def pattern_techniques(bars: pd.DataFrame) -> pd.DataFrame:
    """TEK-06..09: iki mum davranışları."""
    out = pd.DataFrame(index=bars.index)
    o, h, l, c = (bars[x].astype(float) for x in ("open", "high", "low", "close"))
    body = (c - o).abs()
    bull = c > o
    o1, c1, h1, l1 = o.shift(1), c.shift(1), h.shift(1), l.shift(1)
    body1 = (c1 - o1).abs()
    bull1 = c1 > o1

    out["t_engulf_bull"] = (bull & (~bull1) & (c > o1) & (o <= c1)).astype("int8")
    out["t_engulf_bear"] = ((~bull) & bull1 & (c < o1) & (o >= c1)).astype("int8")
    out["t_harami_bull"] = ((~bull1) & bull & (body < body1) & (body > 0)).astype("int8")
    out["t_harami_bear"] = (bull1 & (~bull) & (body < body1) & (body > 0)).astype("int8")
    out["t_reclaim_bull"] = (bull & (~bull1) & (c > o1)).astype("int8")
    out["t_reclaim_bear"] = ((~bull) & bull1 & (c < o1)).astype("int8")
    out["t_inside"] = ((h < h1) & (l > l1)).astype("int8")
    out["t_outside"] = ((h > h1) & (l < l1)).astype("int8")
    return out


def sequence_techniques(bars: pd.DataFrame) -> pd.DataFrame:
    """TEK-10..12: üç mum davranışları."""
    out = pd.DataFrame(index=bars.index)
    o, h, l, c = (bars[x].astype(float) for x in ("open", "high", "low", "close"))
    body = (c - o).abs()
    bull = c > o
    o1, c1 = o.shift(1), c.shift(1)
    o2, c2, h2, l2 = o.shift(2), c.shift(2), h.shift(2), l.shift(2)
    bull1, bull2 = c1 > o1, c2 > o2
    b0, b1 = (c2 - o2).abs(), (c1 - o1).abs()
    body1 = (c1 - o1).abs()
    rng1 = (h.shift(1) - l.shift(1)).replace(0, np.nan)

    out["t_star_morning"] = (bull2 & (~bull1) & (body1 / rng1 < 0.30) & bull & (c > (o2 + c2) / 2)).astype("int8")
    out["t_star_evening"] = ((~bull2) & bull1 & (body1 / rng1 < 0.30) & (~bull) & (c < (o2 + c2) / 2)).astype("int8")
    out["t_three_soldiers"] = (bull2 & bull1 & bull & (c > c1) & (c1 > c2) & (body > b0)).astype("int8")
    out["t_three_crows"] = ((~bull2) & (~bull1) & (~bull) & (c < c1) & (c1 < c2) & (body > b0)).astype("int8")
    out["t_bull_continuation"] = (bull2 & bull1 & bull).astype("int8")
    out["t_bear_continuation"] = ((~bull2) & (~bull1) & (~bull)).astype("int8")
    return out


def formation_techniques(bars: pd.DataFrame, swings: pd.DataFrame | None = None,
                         atr: pd.Series | None = None) -> pd.DataFrame:
    """TEK-13..16: çift tepe/dip, sıkışma kırılımı, probe reddi, karşı genişleme."""
    out = pd.DataFrame(index=bars.index)
    h, l, c = bars["high"].astype(float), bars["low"].astype(float), bars["close"].astype(float)
    atr14 = atr if atr is not None else _rma(pd.concat(
        [h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1), 14)

    # Sıkışma: pencere genişliği <= 3 ATR ve ortalama örtüşme yüksek
    rng = h - l
    win = 6
    roll_width = h.rolling(win, min_periods=win).max() - l.rolling(win, min_periods=win).min()
    overlap = pd.concat([h, h.shift(1)], axis=1).min(axis=1) - pd.concat([l, l.shift(1)], axis=1).max(axis=1)
    union = pd.concat([h, h.shift(1)], axis=1).max(axis=1) - pd.concat([l, l.shift(1)], axis=1).min(axis=1)
    mean_overlap = _safe_div(overlap.clip(lower=0), union).rolling(win, min_periods=win).mean()
    out["compression"] = ((_safe_div(roll_width, atr14) <= 3) & (mean_overlap >= 0.35)).astype("int8")

    prev_high = h.shift(1).rolling(win, min_periods=win).max()
    prev_low = l.shift(1).rolling(win, min_periods=win).min()
    was_compressed = out["compression"].shift(1).fillna(0).astype(bool)
    out["t_compress_break_up"] = (was_compressed & (c > prev_high)).astype("int8")
    out["t_compress_break_down"] = (was_compressed & (c < prev_low)).astype("int8")
    out["t_probe_reject_up"] = (was_compressed & (h > prev_high) & (c < prev_high)).astype("int8")
    out["t_probe_reject_down"] = (was_compressed & (l < prev_low) & (c > prev_low)).astype("int8")

    # Çift tepe/dip: teyitli swing'lerden eşit uç (0,10 ATR tolerans)
    if swings is not None and len(swings):
        sw = swings.sort_values("confirmed_position")
        dt = pd.Series(0, index=bars.index, dtype="int8")
        db = pd.Series(0, index=bars.index, dtype="int8")
        highs: list[tuple[int, float]] = []
        lows: list[tuple[int, float]] = []
        tol = 0.10
        by_pos: dict[int, list[dict]] = {}
        for r in sw.to_dict("records"):
            by_pos.setdefault(int(r["confirmed_position"]), []).append(r)
        for i in range(len(bars)):
            for r in by_pos.get(i, []):
                price, kind = float(r["price"]), r.get("kind")
                a = float(atr14.iloc[i]) if not np.isnan(atr14.iloc[i]) else np.nan
                if np.isnan(a):
                    continue
                if kind == "high":
                    for p_pos, p_price in highs[-3:]:
                        if abs(price - p_price) <= tol * a and i - p_pos >= 3:
                            dt.iloc[i] = 1
                            break
                    highs.append((i, price))
                elif kind == "low":
                    for p_pos, p_price in lows[-3:]:
                        if abs(price - p_price) <= tol * a and i - p_pos >= 3:
                            db.iloc[i] = 1
                            break
                    lows.append((i, price))
        out["t_double_top"] = dt
        out["t_double_bottom"] = db
    return out


# --------------------------------------------------------------------------
# 3. BAĞLAM (fiyat türevi olmayan tek grup)
# --------------------------------------------------------------------------


def regime_features(bars: pd.DataFrame, close_col: str = "close") -> pd.DataFrame:
    """Rejim: yön (20 bar), MA50 konumu, volatilite yüzdelik, seans/gün."""
    out = pd.DataFrame(index=bars.index)
    c = bars[close_col].astype(float)
    r20 = c.pct_change(20)
    ma50 = c.rolling(50, min_periods=50).mean()
    out["r20"] = r20
    out["regime_trend"] = np.select(
        [r20 > 0.02, r20 < -0.02], [1, -1], default=0).astype("int8")
    out["dist_ma50"] = _safe_div(c - ma50, ma50)
    out["regime_ma"] = np.select(
        [out["dist_ma50"] > 0.03, out["dist_ma50"] < -0.03], [1, -1], default=0).astype("int8")

    ret = c.pct_change()
    hv = ret.rolling(20, min_periods=20).std()
    out["regime_vol"] = np.select(
        [hv.rolling(250, min_periods=60).rank(pct=True) > 0.66,
         hv.rolling(250, min_periods=60).rank(pct=True) < 0.33], [1, -1], default=0).astype("int8")

    ts = pd.to_datetime(bars["ts_utc"], utc=True)
    out["dow"] = ts.dt.day_of_week.astype("int8")
    out["hour"] = ts.dt.hour.astype("int8")
    return out


def cross_market_features(bars: pd.DataFrame, benchmarks: dict[str, pd.DataFrame],
                          horizons: tuple[int, ...] = (1, 5, 20, 60)) -> pd.DataFrame:
    """As-of birleştirme: her bar için benchmark'ın o anki son kapanışı ve geçmiş getirisi."""
    out = pd.DataFrame(index=bars.index)
    ts = pd.to_datetime(bars["ts_utc"], utc=True)
    for name, bframe in benchmarks.items():
        bts = pd.DatetimeIndex(pd.to_datetime(bframe["ts_utc"], utc=True))
        bclose = pd.Series(bframe["close"].to_numpy(float), index=bts).sort_index()
        # as-of: her bar için benchmark'ın o anki son kapanışı (ileri veri yok)
        union_index = bts.union(pd.DatetimeIndex(ts)).sort_values()
        aligned = bclose.reindex(union_index).ffill().reindex(pd.DatetimeIndex(ts))
        # konumsal hizala: out RangeIndex kullanır, aligned DatetimeIndex
        aligned = pd.Series(aligned.to_numpy(float), index=out.index)
        col = name.lower().replace("^", "").replace("=", "").replace("-", "_").replace(".", "_")
        out[f"bm_{col}_ret1"] = aligned.pct_change()
        for hz in horizons:
            out[f"bm_{col}_ret{hz}"] = aligned.pct_change(hz)
        out[f"bm_{col}_dist_ma50"] = _safe_div(aligned - aligned.rolling(50, min_periods=50).mean(),
                                               aligned.rolling(50, min_periods=50).mean())
    return out


# --------------------------------------------------------------------------
# 4. BİRLEŞTİRİCİ
# --------------------------------------------------------------------------


def build_feature_matrix(bars: pd.DataFrame, *, swings: pd.DataFrame | None = None,
                         benchmarks: dict[str, pd.DataFrame] | None = None,
                         include_context: bool = True) -> pd.DataFrame:
    """Tek varlık için tüm feature'ları birleştirir. Nedensel; forward sütunu yok."""
    base = causal_features(bars)
    atr = base["atr"]
    parts = [
        base,
        momentum_features(bars),
        trend_features(bars, atr),
        volatility_features(bars, atr),
        position_features(bars, swings, atr),
        volume_features(bars),
        candle_techniques(bars),
        pattern_techniques(bars),
        sequence_techniques(bars),
        formation_techniques(bars, swings, atr),
    ]
    if include_context:
        parts.append(regime_features(bars))
        if benchmarks:
            parts.append(cross_market_features(bars, benchmarks))
    # güvenlik: aynı isimli kolon iki kez eklenmesin (ilk tanım korunur)
    merged = pd.concat(parts, axis=1)
    return merged.loc[:, ~merged.columns.duplicated()]


# --------------------------------------------------------------------------
# 5. SONUÇ ETİKETLERİ (araştırma; feature değil)
# --------------------------------------------------------------------------


def attach_outcomes(matrix: pd.DataFrame, bars: pd.DataFrame,
                    benchmark_close: pd.Series | None = None,
                    horizons: tuple[int, ...] = (5, 20, 40, 60)) -> pd.DataFrame:
    """Forward getiri, MFE/MAE, XU100-aşırı ve takvim bazlı bölme ekler."""
    out = matrix.copy()
    c = bars["close"].astype(float)
    h, l = bars["high"].astype(float), bars["low"].astype(float)
    for hz in horizons:
        out[f"fwd_ret_{hz}"] = c.shift(-hz).div(c).sub(1)
        future_high = h.shift(-1)[::-1].rolling(hz, min_periods=hz).max()[::-1]
        future_low = l.shift(-1)[::-1].rolling(hz, min_periods=hz).min()[::-1]
        out[f"fwd_mfe_{hz}"] = future_high.div(c).sub(1)
        out[f"fwd_mae_{hz}"] = future_low.div(c).sub(1)
        if benchmark_close is not None:
            # benchmark_close DatetimeIndex taşır; bar zamanına as-of hizala, sonra konumsal seri
            bts = pd.DatetimeIndex(benchmark_close.index)
            ts = pd.DatetimeIndex(pd.to_datetime(bars["ts_utc"], utc=True))
            union = bts.union(ts).sort_values()
            b_aligned = benchmark_close.reindex(union).ffill().reindex(ts)
            b = pd.Series(b_aligned.to_numpy(float), index=out.index)
            out[f"bm_fwd_{hz}"] = b.shift(-hz).div(b).sub(1)
            out[f"fwd_excess_{hz}"] = out[f"fwd_ret_{hz}"] - out[f"bm_fwd_{hz}"]
    return out


def assign_time_split(matrix: pd.DataFrame, ts_col: str = "ts_utc",
                      bounds: tuple[float, float] = (0.6, 0.8),
                      horizon_bars: int = 0, bars_per_day: float | None = None) -> pd.Series:
    """TAKVİM bazlı kronolojik bölme.

    Eski yöntem (sembol başına olay sırası) yerine gerçek tarih kesimi kullanır.
    Bkz. research/measurements/regime-conditioning/README.md.

    `horizon_bars` verilirse kesim sınırları **geri kaydırılır**: test döneminin
    tamamı forward-etiketli kalır. Bu olmadan 60-bar ufku 1d'de test döneminin
    %100'ünü tüketir (test=52 bar < horizon=60 bar) ve test ölçülemez.

    Örnek: 1d, horizon=60, bars_per_day=1 -> etkin bölme (0.6,0.8) değil,
    veri sonundan 60 bar önce biten bir test penceresi.
    """
    ts = pd.to_datetime(matrix[ts_col], utc=True)
    n = len(ts)
    if n < 10:
        return pd.Series(["train"] * n, index=matrix.index, dtype="object")
    lo, hi = ts.min(), ts.max()
    span = hi - lo
    if span <= pd.Timedelta(0):
        return pd.Series(["train"] * n, index=matrix.index, dtype="object")

    # horizon kadar barı veri sonundan çıkar (etiketlenebilir son bar)
    usable_end = hi
    if horizon_bars and horizon_bars > 0 and bars_per_day and bars_per_day > 0:
        usable_end = hi - pd.Timedelta(days=horizon_bars / bars_per_day)
    usable_span = usable_end - lo
    if usable_span <= pd.Timedelta(0):
        return pd.Series(["train"] * n, index=matrix.index, dtype="object")

    t1 = lo + usable_span * bounds[0]
    t2 = lo + usable_span * bounds[1]
    edges = [lo - pd.Timedelta(seconds=1), t1, t2, usable_end + pd.Timedelta(seconds=1)]
    for i in range(1, len(edges)):
        if edges[i] <= edges[i - 1]:
            edges[i] = edges[i - 1] + pd.Timedelta(seconds=1)
    split = pd.cut(ts, bins=edges, labels=["train", "validation", "test"])
    # etiketlenemeyen kuyruk (horizon nedeniyle) test'e yazılmaz; "unlabeled" kalır
    split = split.astype("object")
    split[ts > usable_end] = "unlabeled"
    return split
