"""İleri sonuç etiketleri ve **açıkça adlandırılmış** giriş modelleri.

Mevcut modüller (`book_features.attach_forward`, `attempts.attach_attempt_outcomes`,
`structure.attach_event_outcomes`, `advanced_features.risk_outcomes`) sinyal barının
kapanışını giriş fiyatı olarak kullanır. Bu, "olay kapanışta bilinir, aynı kapanıştan
işlem yapılabilir" varsayımıdır ve **betimleyici** bir etiket için kabul edilebilir,
gerçek işlem simülasyonu için değil.

Bu modül eski davranışı değiştirmez. İki modeli ayrı adlarla sunar:

- `signal_close` : eski yöntem. Giriş = sinyal barının kapanışı. Etiket: betimleyici.
- `next_open`    : giriş = sinyal barından sonraki ilk barın açılışı. Sonraki bar yoksa
                   veya açılış geçersizse sonuç üretilmez (`status="no_entry"`).

Hiçbir modelde komisyon, spread veya kayma varsayımı yoktur; bunlar verilmezse
sonuç "brüt" olarak etiketlenir (`cost_model="none"`).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ENTRY_MODELS = ("signal_close", "next_open")
DEFAULT_HORIZONS = (5, 20, 40, 60)


def validate_entry_model(entry_model: str) -> str:
    if entry_model not in ENTRY_MODELS:
        raise ValueError(f"Bilinmeyen giriş modeli: {entry_model}. Seçenekler: {ENTRY_MODELS}")
    return entry_model


def entry_point(bars: pd.DataFrame, position: int, entry_model: str) -> tuple[int | None, float, str]:
    """Giriş barının konumunu ve fiyatını döndürür.

    Dönüş: (giriş_konumu veya None, giriş_fiyatı veya NaN, durum)
    Durumlar: `ok`, `no_next_bar`, `invalid_open`, `invalid_position`.
    """
    validate_entry_model(entry_model)
    if position < 0 or position >= len(bars):
        return None, np.nan, "invalid_position"
    if entry_model == "signal_close":
        price = float(bars["close"].iloc[position])
        if not np.isfinite(price) or price <= 0:
            return None, np.nan, "invalid_open"
        return position, price, "ok"
    nxt = position + 1
    if nxt >= len(bars):
        return None, np.nan, "no_next_bar"
    price = float(bars["open"].iloc[nxt])
    if not np.isfinite(price) or price <= 0:
        return None, np.nan, "invalid_open"
    return nxt, price, "ok"


def attach_outcomes(
    events: pd.DataFrame,
    bars: pd.DataFrame,
    *,
    horizons: tuple[int, ...] = DEFAULT_HORIZONS,
    entry_model: str = "next_open",
    position_column: str = "known_at_position",
    direction_column: str = "thesis_direction",
) -> pd.DataFrame:
    """Olaylara yön düzeltilmiş ileri getiri, MFE ve MAE ekler.

    `bars` **olayla aynı seriye** ait olmalıdır (sıralı, tamamlanmış barlar).
    Sonuç kolonları:
      - `entry_model`, `entry_price`, `entry_position`, `outcome_status`
      - `directional_return_{h}`, `directional_mfe_{h}`, `directional_mae_{h}`
    Eksik ufuk veya giriş yoksa değer NaN'dır ve oran hesabından düşer.
    """
    validate_entry_model(entry_model)
    result = events.copy()
    closes = bars["close"].to_numpy(float)
    highs = bars["high"].to_numpy(float)
    lows = bars["low"].to_numpy(float)
    n = len(bars)

    entry_prices: list[float] = []
    entry_positions: list[float] = []
    statuses: list[str] = []
    for row in events.to_dict("records"):
        position = int(row[position_column])
        pos, price, status = entry_point(bars, position, entry_model)
        entry_positions.append(float(pos) if pos is not None else np.nan)
        entry_prices.append(price)
        statuses.append(status)
    result["entry_model"] = entry_model
    result["entry_position"] = entry_positions
    result["entry_price"] = entry_prices
    result["outcome_status"] = statuses

    for horizon in horizons:
        returns, mfe, mae = [], [], []
        for row, price, status in zip(events.to_dict("records"), entry_prices, statuses):
            if status != "ok":
                returns.append(np.nan); mfe.append(np.nan); mae.append(np.nan); continue
            sign = 1 if row[direction_column] == "up" else -1
            signal = int(row[position_column])
            # Sonuç penceresi sinyal barını içermez: p+1 … p+horizon.
            if signal + horizon >= n:
                returns.append(np.nan); mfe.append(np.nan); mae.append(np.nan); continue
            returns.append(sign * (closes[signal + horizon] / price - 1))
            window_high = highs[signal + 1:signal + horizon + 1].max()
            window_low = lows[signal + 1:signal + horizon + 1].min()
            up = window_high / price - 1
            down = window_low / price - 1
            mfe.append(up if sign == 1 else -down)
            mae.append(down if sign == 1 else -up)
        result[f"directional_return_{horizon}"] = returns
        result[f"directional_mfe_{horizon}"] = mfe
        result[f"directional_mae_{horizon}"] = mae
    return result


def compare_loss_accounting(bars: pd.DataFrame, position: int, entry_model: str,
                            horizon: int = 60) -> dict:
    """Tek bir olay için giriş modelinin yarattığı farkı gösterir (betimleyici)."""
    pos, price, status = entry_point(bars, position, entry_model)
    close_entry = float(bars["close"].iloc[position]) if position < len(bars) else np.nan
    return {
        "entry_model": entry_model,
        "position": position,
        "entry_position": pos,
        "entry_price": price,
        "signal_close": close_entry,
        "entry_gap_pct": (price / close_entry - 1) * 100 if np.isfinite(price) and close_entry else np.nan,
        "status": status,
    }
