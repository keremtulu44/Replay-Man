"""Araştırma kapsamı: tam evren, seçilmiş semboller veya tek sembol.

Amaç, mevcut ölçüm betiklerini yeniden yazmadan kapsamı daraltmak. Betikler
`bar_paths(...)` ve `load(...)` çağırır; kapsam verilmediğinde davranış **eskisiyle
birebir aynıdır** (tam evren, `sorted(root.glob('*/*/*/bars/*.csv'))`).

Kapsam, `REPLAYMAN_SCOPE` ortam değişkeniyle JSON olarak taşınır. Bunu elle
kurmak yerine `python -m tools.study ...` kullanın.

Sözlük:
- Evren (universe): filtre yok.
- Sembol: `ASELS`, `ASELS.IS` veya `BIST_ASELS` yazılabilir; hepsi aynı seriye çözülür.
- Tarih aralığı: barlar `ts_utc` üzerinden kırpılır (veri dosyası değiştirilmez).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

import pandas as pd

from .replay import load_bars as _load_bars

SCOPE_ENV = "REPLAYMAN_SCOPE"
BAR_PATTERN = "*/*/*/bars/*.csv"
DEFAULT_MIN_BARS = 200


class ScopeError(ValueError):
    """Kapsam çözümlenemedi (bilinmeyen sembol, dosya yok, boş kesişim)."""


class UnknownSymbolError(ScopeError):
    """İstenen sembol katalogda ve diskte bulunamadı."""


class NoDataError(ScopeError):
    """Sembol biliniyor fakat istenen periyot/tarih aralığında bar yok."""


@dataclass(frozen=True)
class Scope:
    symbols: tuple[str, ...] | None = None
    groups: tuple[str, ...] | None = None
    intervals: tuple[str, ...] | None = None
    start: str | None = None
    end: str | None = None
    output_dir: str | None = None
    label: str = "universe"
    min_bars: int = DEFAULT_MIN_BARS

    @property
    def is_universe(self) -> bool:
        return not any((self.symbols, self.groups, self.intervals, self.start, self.end))

    def to_dict(self) -> dict:
        return {
            "symbols": list(self.symbols) if self.symbols else None,
            "groups": list(self.groups) if self.groups else None,
            "intervals": list(self.intervals) if self.intervals else None,
            "start": self.start,
            "end": self.end,
            "output_dir": self.output_dir,
            "label": self.label,
            "min_bars": self.min_bars,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Scope":
        def _tup(value):
            return tuple(value) if value else None

        return cls(
            symbols=_tup(data.get("symbols")),
            groups=_tup(data.get("groups")),
            intervals=_tup(data.get("intervals")),
            start=data.get("start"),
            end=data.get("end"),
            output_dir=data.get("output_dir"),
            label=data.get("label") or "universe",
            min_bars=int(data.get("min_bars") or DEFAULT_MIN_BARS),
        )

    # -- ortam -----------------------------------------------------------------
    def install(self) -> None:
        os.environ[SCOPE_ENV] = json.dumps(self.to_dict())

    @staticmethod
    def clear() -> None:
        os.environ.pop(SCOPE_ENV, None)


def current() -> Scope:
    raw = os.environ.get(SCOPE_ENV)
    if not raw:
        return Scope()
    try:
        return Scope.from_dict(json.loads(raw))
    except json.JSONDecodeError as exc:  # pragma: no cover - kullanıcı hatası
        raise ScopeError(f"{SCOPE_ENV} geçerli JSON değil: {exc}") from exc


# --------------------------------------------------------------------------- semboller
def _catalog_map(root: Path) -> dict[str, str]:
    """Yerel/Yahoo sembol → asset_id eşlemesini `data/universe.csv`'den okur."""
    candidates = [root.parent / "universe.csv", root.parent.parent / "data" / "universe.csv"]
    for path in candidates:
        if path.exists():
            frame = pd.read_csv(path)
            mapping: dict[str, str] = {}
            for row in frame.itertuples(index=False):
                for key in (getattr(row, "id", None), getattr(row, "local_symbol", None),
                            getattr(row, "yahoo_symbol", None)):
                    if isinstance(key, str) and key.strip():
                        mapping[key.strip().upper()] = str(row.id).strip()
            return mapping
    return {}


def _variants(key: str) -> set[str]:
    """ASELS / ASELS.IS / BIST_ASELS yazımlarını tek anahtara indirger."""
    out = {key}
    if key.endswith(".IS"):
        out.add(key[:-3])
    if key.startswith("BIST_"):
        out.add(key[5:])
    return out


def resolve_symbols(root: Path, requested: tuple[str, ...]) -> dict[str, str]:
    """İstenen sembolleri diskteki `asset_id`'lere çözer.

    Dönüş: {istenen_yazım: asset_id}. Bulunamayan varsa `UnknownSymbolError`.
    """
    assets = {p.parts[-4] for p in root.glob(BAR_PATTERN)}
    lookup = {a.upper(): a for a in assets}
    catalog = _catalog_map(root)
    resolved: dict[str, str] = {}
    missing: list[str] = []
    for raw in requested:
        key = raw.strip().upper()
        if not key:
            continue
        asset_id = None
        for variant in _variants(key):
            asset_id = lookup.get(variant) or catalog.get(variant)
            if asset_id:
                break
        if asset_id and asset_id.upper() in lookup:
            resolved[raw] = lookup[asset_id.upper()]
        else:
            missing.append(raw)
    if missing:
        sample = ", ".join(sorted(lookup)[:8])
        raise UnknownSymbolError(
            f"Bulunamayan sembol(ler): {', '.join(missing)}. "
            f"Yazım ASELS / ASELS.IS / BIST_ASELS olabilir. Diskteki örnekler: {sample} …"
        )
    return resolved


def _match_path(path: Path, allowed: set[str] | None) -> bool:
    return allowed is None or path.parts[-4] in allowed


def bar_paths(root: Path, scope: Scope | None = None) -> list[Path]:
    """Kapsama uyan bar dosyalarını sıralı döndürür (varsayılan: tam evren)."""
    scope = scope or current()
    paths = sorted(Path(root).glob(BAR_PATTERN))
    if scope.is_universe:
        return paths
    if scope.groups:
        groups = {g.upper() for g in scope.groups}
        paths = [p for p in paths if p.parts[-5].upper() in groups]
    if scope.intervals:
        intervals = {i.lower() for i in scope.intervals}
        paths = [p for p in paths if p.stem.lower() in intervals]
    if scope.symbols:
        resolved = resolve_symbols(Path(root), scope.symbols)
        allowed = set(resolved.values())
        paths = [p for p in paths if _match_path(p, allowed)]
        if not paths:
            raise NoDataError(
                f"Sembol(ler) bulundu ({', '.join(sorted(allowed))}) fakat seçilen "
                f"grup/periyot filtresinde bar dosyası yok. "
                f"groups={scope.groups} intervals={scope.intervals}"
            )
    if not paths:
        raise NoDataError(f"Kapsam hiçbir bar dosyasıyla eşleşmedi: {scope.to_dict()}")
    return paths


def context_paths(root: Path, scope: Scope | None = None) -> list[Path]:
    """Referans serileri (XU100, GSPC, USDTRY, altın, Brent) için sembol filtresi yok.

    Sembol kapsamı verildiğinde benchmark serisi kapsam dışında kalırsa ölçüm
    çöker; bu yardımcı yalnız periyot filtresini korur. Kapsam yokken davranış
    `bar_paths` ile birebir aynıdır (grup filtresi de yoktur).
    """
    current_scope = scope or current()
    if current_scope.is_universe:
        return bar_paths(root, current_scope)
    return bar_paths(root, replace(current_scope, symbols=None, groups=None))


def window(scope: Scope | None = None) -> tuple[pd.Timestamp | None, pd.Timestamp | None]:
    scope = scope or current()
    start = pd.Timestamp(scope.start, tz="UTC") if scope.start else None
    end = pd.Timestamp(scope.end, tz="UTC") if scope.end else None
    if start is not None and end is not None and start > end:
        raise ScopeError(f"Başlangıç bitişten sonra: {start} > {end}")
    return start, end


def clip(frame: pd.DataFrame, scope: Scope | None = None) -> pd.DataFrame:
    """Bar tablosunu kapsam tarih aralığına kırpar (kopya döndürür)."""
    scope = scope or current()
    start, end = window(scope)
    if start is None and end is None:
        return frame
    if "ts_utc" not in frame.columns:
        raise ScopeError("Tarih kırpması için ts_utc kolonu gerekli")
    ts = pd.to_datetime(frame["ts_utc"], utc=True)
    mask = pd.Series(True, index=frame.index)
    if start is not None:
        mask &= ts >= start
    if end is not None:
        mask &= ts <= end
    return frame.loc[mask].reset_index(drop=True)


def load(path: str | Path, *, complete_only: bool = True, scope: Scope | None = None) -> pd.DataFrame:
    """`replay.load_bars` + kapsam tarih kırpması. Varsayılan davranış aynıdır."""
    frame = _load_bars(path, complete_only=complete_only)
    return clip(frame, scope)


def output_dir(default: str | Path, scope: Scope | None = None) -> Path:
    """Kapsam bir çıktı dizini verdiyse onu, yoksa eski sabit yolu döndürür."""
    scope = scope or current()
    return Path(scope.output_dir) if scope.output_dir else Path(default)


def output_root(default: str | Path, scope: Scope | None = None) -> Path:
    """Çok paketli betikler için kök dizin (kapsam varsa o, yoksa eski kök)."""
    scope = scope or current()
    return Path(scope.output_dir) if scope.output_dir else Path(default)


def describe(root: Path, scope: Scope | None = None) -> dict:
    """Çalıştırma kaydına yazılacak kapsam özeti: dosya, bar, tarih, uyarılar."""
    scope = scope or current()
    paths = bar_paths(root, scope)
    per_interval: dict[str, dict] = {}
    symbols: set[str] = set()
    for path in paths:
        asset = path.parts[-4]
        symbols.add(asset)
        interval = path.stem
        frame = load(path, complete_only=True, scope=scope)
        entry = per_interval.setdefault(interval, {"files": 0, "bars": 0,
                                                   "start": None, "end": None,
                                                   "files_below_min_bars": 0})
        entry["files"] += 1
        entry["bars"] += int(len(frame))
        if len(frame):
            lo = str(frame["ts_utc"].iloc[0])
            hi = str(frame["ts_utc"].iloc[-1])
            entry["start"] = lo if entry["start"] is None or lo < entry["start"] else entry["start"]
            entry["end"] = hi if entry["end"] is None or hi > entry["end"] else entry["end"]
        if len(frame) < scope.min_bars:
            entry["files_below_min_bars"] += 1
    warnings = []
    if len(symbols) == 1:
        warnings.append("tek sembol kapsamı: sonuç evren kanıtı değildir")
    if scope.intervals:
        warnings.append(f"periyot filtresi: {', '.join(scope.intervals)}")
    for interval, info in sorted(per_interval.items()):
        if info["files_below_min_bars"]:
            warnings.append(
                f"{interval}: {info['files_below_min_bars']} dosya {scope.min_bars} barın altında")
    return {
        "label": scope.label,
        "scope": scope.to_dict(),
        "resolved_symbols": sorted(symbols),
        "file_count": len(paths),
        "windows": "applied" if (scope.start or scope.end) else "none",
        "intervals": per_interval,
        "warnings": warnings,
    }
