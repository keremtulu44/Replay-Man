"""Veri kalitesi teşhisi: hacim durumu, seans başı barı, günlük mutabakat ve düzeltme kırılmaları.

Bu modül **hiçbir veriyi düzeltmez, tamamlamaz veya silmez**. Yalnızca gözlenen
durumu sınıflandırır ve "bilinmiyor" hâllerini açıkça `unknown_*` olarak bırakır.

Sınıflandırma sözlüğü (kasıtlı olarak dar):

- `supplied_positive` : sağlayıcı pozitif hacim döndürdü.
- `supplied_zero`     : sağlayıcı 0 döndürdü. "İşlem yok" anlamına gelmez; yalnızca
                        alanın 0 geldiğini söyler.
- `missing_null`      : alan boş/NaN.
- `column_absent`     : dosyada `volume` kolonu hiç yok.

Fiyat düzeltmesi için:

- `split_adjustment_break` : saatlik seride büyük tek-bar düşüş var **ve** 1h/1d seviye
  oranı o barda, günlük seride kayıtlı `stock_splits` çarpanıyla (tolerans içinde)
  değişiyor. Bu, fiyatın piyasa hareketi değil **düzeltme politikası farkı** olduğuna
  dair iç kanıttır.
- `ambiguous_adjustment_break` : oran kayıtlı split yönünde ve büyüklüğünde adım atıyor
  ama tolerans içinde eşleşmiyor (ör. önceden var olan bir ofset). Karar için dış
  kurumsal işlem kaynağı gerekir.
- `unexplained_price_jump` : büyük tek-bar hareket var, oran değişmiyor ve kayıtlı
  kurumsal işlem yok. Sebep bu veriden bilinemez; dış kaynak gerekir.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

VOLUME_COLUMN = "volume"
SESSION_COLUMN = "session_date"
TS_COLUMN = "ts_utc"

JUMP_THRESHOLD = -0.20  # tek bar için "büyük düşüş" eşiği (gözlem amaçlı, karar değil)
SPLIT_MATCH_TOLERANCE = 0.02  # kayıtlı split çarpanı ile oran değişimi arasındaki görece tolerans


def volume_status(bars: pd.DataFrame) -> pd.Series:
    """Her bar için hacim alanının durumunu döndürür (düzeltme yapmaz)."""
    if VOLUME_COLUMN not in bars.columns:
        return pd.Series("column_absent", index=bars.index, dtype="object")
    values = pd.to_numeric(bars[VOLUME_COLUMN], errors="coerce")
    status = pd.Series("supplied_positive", index=bars.index, dtype="object")
    status[values.isna()] = "missing_null"
    status[values.fillna(1) == 0] = "supplied_zero"
    return status


def low_volume_flag(bars: pd.DataFrame, window: int = 20, threshold: float = 0.7,
                    exclude_zero: bool = False) -> pd.Series:
    """RVOL < eşik bayrağı (Cilt 1 P5 tanımı: hacim / önceki 20 bar medyanı).

    `exclude_zero=False` **eski** davranıştır: 0 hacimli bar RVOL=0 üretir ve
    "düşük hacim" sayılır. Bu, sıfırın gerçekten "işlem yok" olduğu anlamına
    gelmez; ölçümde yapay olay üretir. `exclude_zero=True` sıfır hacimli barları
    bayrak dışında bırakır (yeni çalışmalar için önerilen adlandırılmış varyant).
    Hacim tamamlanmaz, düzeltilmez.
    """
    if VOLUME_COLUMN not in bars.columns:
        raise ValueError("Hacim kolonu yok; RVOL hesaplanamaz")
    volume = pd.to_numeric(bars[VOLUME_COLUMN], errors="coerce").astype(float)
    rvol = volume / volume.shift(1).rolling(window, min_periods=window).median()
    flag = rvol < threshold
    if exclude_zero:
        flag &= volume_status(bars) != "supplied_zero"
    return flag.fillna(False)


def volume_profile(bars: pd.DataFrame) -> dict:
    """Hacim alanının durum dağılımını sayar. Oranlar bar sayısına göredir."""
    status = volume_status(bars)
    total = int(len(bars))
    counts = {name: int((status == name).sum()) for name in
              ("supplied_positive", "supplied_zero", "missing_null", "column_absent")}
    return {
        "bars": total,
        **counts,
        "zero_share": (counts["supplied_zero"] / total) if total else np.nan,
        "null_share": (counts["missing_null"] / total) if total else np.nan,
        # Hacim alanı hiç yoksa veya tamamen boşsa "sağlanmamış" demek güvenli;
        # kısmi sıfırlar için kaynak davranışı bilinmiyor.
        "volume_available": counts["supplied_positive"] > 0,
        "interpretation": _volume_interpretation(counts, total),
    }


def _volume_interpretation(counts: dict, total: int) -> str:
    if total == 0:
        return "empty_series"
    if counts["column_absent"] == total:
        return "column_absent_provider_not_supplying_in_this_file"
    if counts["supplied_positive"] == 0 and counts["supplied_zero"] == total:
        return "all_zero_unknown_cause"
    if counts["supplied_positive"] == 0:
        return "no_positive_volume_unknown_cause"
    if counts["supplied_zero"] > 0:
        return "partial_zeros_unknown_cause"
    return "supplied"


def first_bar_profile(bars: pd.DataFrame) -> dict:
    """Seansın ilk barını diğer barlarla karşılaştırır.

    "İlk bar" tanımı: her `session_date` içindeki zaman sırasına göre ilk bar.
    Bu tanım seans takviminin doğrulanmış olduğunu varsaymaz.
    """
    if SESSION_COLUMN not in bars.columns or TS_COLUMN not in bars.columns or bars.empty:
        return {"sessions": 0, "note": "session/ts kolonu yok"}
    frame = bars.sort_values(TS_COLUMN)
    grouped = frame.groupby(SESSION_COLUMN, sort=False)
    first = grouped.head(1)
    status_first = volume_status(first)
    rest = frame.drop(first.index)
    status_rest = volume_status(rest)
    hours = pd.to_datetime(first[TS_COLUMN], utc=True).dt.hour
    return {
        "sessions": int(grouped.ngroups),
        "first_bar_zero": int((status_first == "supplied_zero").sum()),
        "first_bar_positive": int((status_first == "supplied_positive").sum()),
        "first_bar_null": int((status_first == "missing_null").sum()),
        "first_bar_zero_share": float((status_first == "supplied_zero").mean()) if len(first) else np.nan,
        "rest_zero": int((status_rest == "supplied_zero").sum()),
        "rest_zero_share": float((status_rest == "supplied_zero").mean()) if len(rest) else np.nan,
        "first_bar_utc_hours": sorted(int(h) for h in hours.unique()),
        "first_bar_flat_share": float((first["high"] == first["low"]).mean()) if {"high", "low"} <= set(first.columns) and len(first) else np.nan,
    }


def session_coverage(bars: pd.DataFrame) -> dict:
    """Seans kapsamı: bar sayısı ve ilk-bar saati moddan sapan günler.

    Seans takvimi doğrulanmış olmadığı için "mod" yalnızca gözlenen tipik
    düzendir; resmî yarım gün/tatil listesi değildir.
    """
    if SESSION_COLUMN not in bars.columns or bars.empty:
        return {"sessions": 0, "note": "session kolonu yok"}
    frame = bars.sort_values(TS_COLUMN)
    grouped = frame.groupby(SESSION_COLUMN, sort=False)
    counts = grouped.size()
    first = grouped.head(1)
    hours = pd.to_datetime(first[TS_COLUMN], utc=True).dt.hour
    modal_count = int(counts.mode().iloc[0]) if len(counts) else 0
    modal_hour = int(hours.mode().iloc[0]) if len(hours) else -1
    short = counts[counts < modal_count]
    other_start = hours[hours != modal_hour]
    return {
        "sessions": int(len(counts)),
        "modal_bars_per_session": modal_count,
        "short_sessions": int(len(short)),
        "short_session_days": sorted(str(x) for x in short.index.tolist())[:20],
        "modal_first_bar_utc_hour": modal_hour,
        "other_start_sessions": int(len(other_start)),
        "other_start_days": sorted(str(x) for x in other_start.index.tolist())[:20],
    }


def daily_reconciliation(bars_hourly: pd.DataFrame, bars_daily: pd.DataFrame) -> dict:
    """Saatlik toplam ile sağlayıcının günlük serisini **karşılaştırır**, birleştirmez.

    Kapanış: son saatlik barın kapanışı ile günlük kapanış oranı.
    Hacim: saatlik toplam ile günlük hacim oranı.
    Eşleşme yalnız ortak `session_date` günlerinde hesaplanır.
    """
    if bars_hourly.empty or bars_daily.empty:
        return {"days": 0}
    h = bars_hourly.copy()
    h[SESSION_COLUMN] = h[SESSION_COLUMN].astype(str)
    d = bars_daily.copy()
    d[SESSION_COLUMN] = d[SESSION_COLUMN].astype(str)
    grouped = h.groupby(SESSION_COLUMN)
    hourly = pd.DataFrame({
        "sum_volume": grouped[VOLUME_COLUMN].sum(min_count=1) if VOLUME_COLUMN in h else np.nan,
        "last_close": grouped["close"].last(),
        "bars": grouped.size(),
    })
    native = d.set_index(SESSION_COLUMN)[["close", VOLUME_COLUMN]].rename(
        columns={"close": "native_close", VOLUME_COLUMN: "native_volume"})
    merged = hourly.join(native, how="inner")
    if merged.empty:
        return {"days": 0}
    close_ratio = merged["last_close"] / merged["native_close"].replace(0, np.nan)
    volume_ratio = merged["native_volume"] / merged["sum_volume"].replace(0, np.nan)
    close_diff = (close_ratio - 1).abs()
    return {
        "days": int(len(merged)),
        "close_ratio_median": float(close_ratio.median()),
        "close_ratio_p10": float(close_ratio.quantile(0.10)),
        "close_ratio_p90": float(close_ratio.quantile(0.90)),
        "close_within_0_1pct": float((close_diff <= 0.001).mean()),
        "close_within_0_5pct": float((close_diff <= 0.005).mean()),
        "close_within_1pct": float((close_diff <= 0.01).mean()),
        "volume_ratio_median": float(volume_ratio.median()),
        "volume_ratio_p10": float(volume_ratio.quantile(0.10)),
        "volume_ratio_p90": float(volume_ratio.quantile(0.90)),
        "native_higher_share": float((volume_ratio > 1).mean()),
        "native_equal_share": float((volume_ratio.sub(1).abs() < 1e-9).mean()),
        "partial_sessions": int((merged["bars"] < merged["bars"].mode().iloc[0]).sum()),
    }


def detect_jumps(bars: pd.DataFrame, threshold: float = JUMP_THRESHOLD) -> pd.DataFrame:
    """Kapanıştan kapanışa eşiği aşan tek-bar hareketlerini listeler."""
    columns = ["ts_utc", "session_date", "prev_close", "close", "return", "volume_status"]
    if bars.empty or "close" not in bars:
        return pd.DataFrame(columns=columns)
    frame = bars.sort_values(TS_COLUMN).reset_index(drop=True)
    ret = frame["close"].astype(float).pct_change()
    status = volume_status(frame)
    mask = ret < threshold
    out = pd.DataFrame({
        "ts_utc": frame.loc[mask, TS_COLUMN],
        "session_date": frame.loc[mask, SESSION_COLUMN] if SESSION_COLUMN in frame else pd.NA,
        "prev_close": frame["close"].astype(float).shift(1)[mask],
        "close": frame.loc[mask, "close"].astype(float),
        "return": ret[mask],
        "volume_status": status[mask],
    })
    return out.reset_index(drop=True)


@dataclass(frozen=True)
class AdjustmentFinding:
    """Bir semboldeki düzeltme kırılması ya da açıklanamayan sıçrama."""

    asset_id: str
    label: str            # split_adjustment_break | unexplained_price_jump | none
    jump_ts: str
    jump_return: float
    ratio_before: float
    ratio_after: float
    ratio_change: float
    recorded_split: float | None
    recorded_dividend: float | None
    recorded_action_date: str | None
    evidence: str


def classify_adjustment(bars_hourly: pd.DataFrame, bars_daily: pd.DataFrame,
                        asset_id: str = "unknown", threshold: float = JUMP_THRESHOLD) -> AdjustmentFinding:
    """Tek-bar sıçramayı, kayıtlı kurumsal işlemle karşılaştırarak sınıflandırır.

    Dönüş etiketi bir *iç kanıt* düzeyidir:
    - `split_adjustment_break`: oran değişimi kayıtlı split çarpanıyla uyuşuyor.
    - `unexplained_price_jump`: uyuşmuyor veya kayıt yok → sebep bilinmiyor.
    """
    jumps = detect_jumps(bars_hourly, threshold=threshold)
    if jumps.empty:
        return AdjustmentFinding(asset_id, "none", "", np.nan, np.nan, np.nan, np.nan, None, None, None, "sıçrama yok")
    jump = jumps.iloc[jumps["return"].idxmin()]
    h = bars_hourly.copy()
    d = bars_daily.copy()
    h[SESSION_COLUMN] = h[SESSION_COLUMN].astype(str)
    d[SESSION_COLUMN] = d[SESSION_COLUMN].astype(str)
    daily_index = d.set_index(SESSION_COLUMN)
    per_day = h.groupby(SESSION_COLUMN)["close"].last()
    ratio = per_day / daily_index["close"].reindex(per_day.index).replace(0, np.nan)
    jump_day = str(jump[SESSION_COLUMN])
    before = ratio[ratio.index < jump_day].median()
    after = ratio[ratio.index > jump_day].median()
    change = (after / before) if before and np.isfinite(before) and before != 0 and np.isfinite(after) else np.nan
    splits = daily_index["stock_splits"] if "stock_splits" in daily_index else pd.Series(dtype=float)
    dividends = daily_index["dividends"] if "dividends" in daily_index else pd.Series(dtype=float)
    nonzero = splits[(splits.fillna(0) != 0)]
    recorded_split = float(nonzero.iloc[0]) if len(nonzero) else None
    nz_div = dividends[(dividends.fillna(0) != 0)]
    recorded_dividend = float(nz_div.iloc[0]) if len(nz_div) else None
    action_date = None
    if len(nonzero):
        action_date = str(nonzero.index[0])
    elif len(nz_div):
        action_date = str(nz_div.index[0])

    matches_split = (
        recorded_split is not None
        and np.isfinite(change)
        and abs(change - (1.0 / recorded_split)) <= SPLIT_MATCH_TOLERANCE * (1.0 / recorded_split)
    )
    if matches_split:
        return AdjustmentFinding(
            asset_id=asset_id, label="split_adjustment_break",
            jump_ts=str(jump["ts_utc"]), jump_return=float(jump["return"]),
            ratio_before=float(before), ratio_after=float(after), ratio_change=float(change),
            recorded_split=recorded_split, recorded_dividend=recorded_dividend,
            recorded_action_date=action_date,
            evidence=("saatlik/günlük seviye oranı sıçrama gününde 1/split çarpanı kadar değişiyor; "
                      "fiyat hareketi piyasa olayı olarak okunamaz"),
        )
    near_split = (
        recorded_split is not None
        and np.isfinite(change)
        and change < 1
        and abs(change * recorded_split - 1.0) <= 0.25
    )
    if near_split:
        return AdjustmentFinding(
            asset_id=asset_id, label="ambiguous_adjustment_break",
            jump_ts=str(jump["ts_utc"]), jump_return=float(jump["return"]),
            ratio_before=float(before), ratio_after=float(after), ratio_change=float(change),
            recorded_split=recorded_split, recorded_dividend=recorded_dividend,
            recorded_action_date=action_date,
            evidence=("oran kayıtlı split yönünde adım atıyor ancak tolerans içinde eşleşmiyor "
                      "(muhtemelen önceden var olan bir seviye ofseti); dış kaynak gerekir"),
        )
    return AdjustmentFinding(
        asset_id=asset_id, label="unexplained_price_jump",
        jump_ts=str(jump["ts_utc"]), jump_return=float(jump["return"]),
        ratio_before=float(before) if np.isfinite(before) else np.nan,
        ratio_after=float(after) if np.isfinite(after) else np.nan,
        ratio_change=float(change) if np.isfinite(change) else np.nan,
        recorded_split=recorded_split, recorded_dividend=recorded_dividend,
        recorded_action_date=action_date,
        evidence=("seviye oranı değişmiyor ve kayıtlı kurumsal işlem eşleşmiyor; "
                  "sebep bu veriden bilinmiyor, dış kaynak gerekir"),
    )


def to_record(finding: AdjustmentFinding) -> dict:
    return asdict(finding)


def forward_window_exposure(bars: pd.DataFrame, jump_position: int | None,
                            horizons: tuple[int, ...] = (5, 20, 40, 60)) -> dict:
    """Sıçrama barının kaç ileri-ufuk penceresine denk geldiğini sayar.

    Bir pencere, sıçrama barını içeriyorsa "kirlenmiş" sayılır. Bu bir ölçüm
    değil, etki büyüklüğü tahminidir; olay sayısı değildir.
    """
    if jump_position is None or bars.empty:
        return {f"windows_contaminated_{h}": 0 for h in horizons}
    n = len(bars)
    return {f"windows_contaminated_{h}": int(max(0, min(n - 1, jump_position) - max(0, jump_position - h + 1) + 1))
            if jump_position < n else 0 for h in horizons}
