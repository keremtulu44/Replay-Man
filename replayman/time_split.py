"""Ortak takvim ve sembol-bazlı zaman bölme yardımcıları.

Arka plan: birçok ölçüm, `time_split`'i her sembolün kendi olay sırasına göre
rank'leyerek üretir. Bu, "test dönemi"nin tüm sembollerde aynı takvim
aralığına denk gelmesini garanti etmez; farklı olay yoğunluğundaki hisselerde
farklı tarihler olur. Dolayısıyla dönemler arası karşılaştırma yapısal olarak
bozuk olur (bkz. research/measurements/regime-conditioning/README.md).

Bu modül iki şey sağlar:

- `rank_time_split` — eski (sembol-bazlı) davranış; karşılaştırma için korunur.
- `calendar_time_split` — tüm semboller için aynı takvim sınırları.

`calendar_time_split` opsiyonel olarak `horizon_bars` verilirse sınırları
geri kaydırır; böylece test döneminin tamamı ileri etiketli kalır. Etiketlenemeyen
kuyruk `"unlabeled"` olur ve hiçbir ölçüme girmez (denetim K4).
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Iterable

import pandas as pd

LABELS = ("train", "validation", "test")
UNLABELED = "unlabeled"


@dataclass(frozen=True)
class SplitMeta:
    """Bölmenin üretim protokolü; yeniden üretilebilirlik için kaydedilir."""

    method: str
    lo: str
    t1: str
    t2: str
    usable_end: str
    bounds: tuple[float, float]
    horizon_bars: int
    bars_per_day: float | None
    group_cols: tuple[str, ...] = ()

    def as_dict(self) -> dict:
        return asdict(self)


def rank_time_split(
    events: pd.DataFrame,
    ts_col: str = "event_ts",
    group_cols: Iterable[str] = ("asset_id", "interval"),
    bounds: tuple[float, float] = (0.6, 0.8),
) -> pd.Series:
    """Eski yöntem: her sembol/periyot için kendi olay sırasına göre böl.

    Dönemler arası karşılaştırma için **kullanılmamalı**; yalnız eski sonuçlarla
    yan yana göstermek ve artefaktı ölçmek için tutulur.
    """
    groups = tuple(group_cols)
    ts = pd.to_datetime(events[ts_col], utc=True)
    rank = ts.groupby([events[c] for c in groups]).rank(method="first", pct=True)
    split = pd.cut(rank, [0, bounds[0], bounds[1], 1], labels=LABELS, include_lowest=True)
    return split.astype("object")


def _boundaries(
    ts: pd.Series,
    bounds: tuple[float, float],
    horizon_bars: int,
    bars_per_day: float | None,
) -> tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp, pd.Timestamp]:
    lo, hi = ts.min(), ts.max()
    usable_end = hi
    if horizon_bars and horizon_bars > 0 and bars_per_day and bars_per_day > 0:
        usable_end = hi - pd.Timedelta(days=horizon_bars / bars_per_day)
    usable_span = usable_end - lo
    if usable_span <= pd.Timedelta(0):
        return lo, lo, lo, usable_end
    t1 = lo + usable_span * bounds[0]
    t2 = lo + usable_span * bounds[1]
    edges = [lo - pd.Timedelta(seconds=1), t1, t2, usable_end + pd.Timedelta(seconds=1)]
    for i in range(1, len(edges)):
        if edges[i] <= edges[i - 1]:
            edges[i] = edges[i - 1] + pd.Timedelta(seconds=1)
    return edges[0], t1, t2, usable_end


def calendar_time_split(
    events: pd.DataFrame,
    ts_col: str = "event_ts",
    bounds: tuple[float, float] = (0.6, 0.8),
    horizon_bars: int = 0,
    bars_per_day: float | None = None,
    group_cols: Iterable[str] | None = None,
) -> tuple[pd.Series, SplitMeta]:
    """Ortak takvim bölme.

    `group_cols` verilmezse tüm olaylar için tek takvim; verilirse her grup
    (örn. periyot) içinde semboller arası ortak takvim. Sınırlar olay
    zamanlarına göre hesaplanır ve tüm sembollerde aynıdır.

    Dönüş: `(split_serisi, meta)`. `split_serisi` events'in indeksine hizalanır;
    ileri etiketi olmayan kuyruk `"unlabeled"` olur.
    """
    groups = tuple(group_cols or ())
    ts = pd.to_datetime(events[ts_col], utc=True)
    out = pd.Series(UNLABELED, index=events.index, dtype="object")
    meta_groups: list[SplitMeta] = []

    if groups:
        by = list(groups) if len(groups) > 1 else groups[0]
        for key, idx in events.groupby(by, observed=True).groups.items():
            key = key if isinstance(key, tuple) else (key,)
            sub = ts.loc[idx]
            lo, t1, t2, usable_end = _boundaries(sub, bounds, horizon_bars, bars_per_day)
            edges = [lo - pd.Timedelta(seconds=1), t1, t2, usable_end + pd.Timedelta(seconds=1)]
            for i in range(1, len(edges)):
                if edges[i] <= edges[i - 1]:
                    edges[i] = edges[i - 1] + pd.Timedelta(seconds=1)
            part = pd.cut(sub, bins=edges, labels=LABELS).astype("object")
            part[sub > usable_end] = UNLABELED
            out.loc[idx] = part
            meta_groups.append(
                SplitMeta(
                    method="calendar",
                    lo=str(lo),
                    t1=str(t1),
                    t2=str(t2),
                    usable_end=str(usable_end),
                    bounds=bounds,
                    horizon_bars=int(horizon_bars),
                    bars_per_day=bars_per_day,
                    group_cols=key,
                )
            )
        meta = meta_groups[0] if len(meta_groups) == 1 else SplitMeta(
            method="calendar",
            lo=str(min(pd.Timestamp(m.lo) for m in meta_groups)),
            t1=str(min(pd.Timestamp(m.t1) for m in meta_groups)),
            t2=str(min(pd.Timestamp(m.t2) for m in meta_groups)),
            usable_end=str(min(pd.Timestamp(m.usable_end) for m in meta_groups)),
            bounds=bounds,
            horizon_bars=int(horizon_bars),
            bars_per_day=bars_per_day,
            group_cols=groups,
        )
        return out, meta

    lo, t1, t2, usable_end = _boundaries(ts, bounds, horizon_bars, bars_per_day)
    edges = [lo - pd.Timedelta(seconds=1), t1, t2, usable_end + pd.Timedelta(seconds=1)]
    for i in range(1, len(edges)):
        if edges[i] <= edges[i - 1]:
            edges[i] = edges[i - 1] + pd.Timedelta(seconds=1)
    part = pd.cut(ts, bins=edges, labels=LABELS).astype("object")
    part[ts > usable_end] = UNLABELED
    out = part
    meta = SplitMeta(
        method="calendar",
        lo=str(lo),
        t1=str(t1),
        t2=str(t2),
        usable_end=str(usable_end),
        bounds=bounds,
        horizon_bars=int(horizon_bars),
        bars_per_day=bars_per_day,
        group_cols=(),
    )
    return out, meta
