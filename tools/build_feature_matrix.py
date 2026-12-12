"""Toplu replay feature matrisi üreticisi.

Bu araç SADECE veri üretir; hiçbir ölçüm sonucu ilan etmez, hiçbir kural test etmez.
Çıktı: her (varlık, periyot) için nedensel feature matrisi + forward sonuç etiketleri.

Kullanım:
    .venv/bin/python -m tools.build_feature_matrix --intervals 1d --dry-run
    .venv/bin/python -m tools.build_feature_matrix --intervals 1d
    .venv/bin/python -m tools.build_feature_matrix --intervals 1h,2h,4h,1d --no-context

Çıktı yapısı (research/features/<interval>/<group>/<asset_id>.parquet):
    ts_utc | open high low close volume | <~140 feature> | fwd_* | time_split

Manifest: research/features/manifest.json — dosya listesi, satır sayısı, SHA-256, uyarılar.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from replayman.replay import load_bars
from replayman.research_features import (attach_outcomes, build_feature_matrix,
                                        assign_time_split)
from replayman.swings import multi_level_swings

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROOT = ROOT / "data" / "ohlcv"
DEFAULT_OUT = ROOT / "research" / "features"

# Bağlam için kullanılan benchmark'lar (as-of birleştirilir, ileri veri yok)
BENCHMARK_ASSETS = {
    "XU100": "IDX_XU100",
    "USDTRY": "FX_USDTRY",
    "XAUUSD": "METAL_GOLD",
    "BRENT": "OIL_BRENT",
}

SPLIT_BOUNDS = (0.6, 0.8)

# Ufuk küçüğünden büyüğüne; her periyotta kullanılabilir maksimum horizon
HORIZONS = (5, 20, 40, 60)
BARS_PER_DAY = {"1h": 9.0, "2h": 4.5, "4h": 2.25, "1d": 1.0}
# 1d'de test dönemi 52 bar; 60 bar ufku test'in tamamını yutar.
# Bölme sınırı horizon kadar geri kaydırılır (assign_time_split), böylece
# test dönemi tamamen etiketli kalır. 1d için ek kısa ufuklar zaten mevcut (5/20/40).
PRIMARY_HORIZON = {"1h": 60, "2h": 60, "4h": 60, "1d": 40}


def discover(root: Path, intervals: set[str]) -> list[Path]:
    return sorted(p for p in root.glob("*/*/*/bars/*.csv") if p.stem in intervals)


def find_benchmark_paths(root: Path, intervals: set[str]) -> dict[str, dict[str, Path]]:
    """interval -> {isim: yol} haritası üretir."""
    found: dict[str, dict[str, Path]] = {iv: {} for iv in intervals}
    for p in discover(root, intervals):
        asset_id = p.parts[-4]
        for name, wanted in BENCHMARK_ASSETS.items():
            if asset_id == wanted:
                found[p.stem][name] = p
    return found


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Toplu replay feature matrisi üreticisi")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--intervals", default="1d", help="virgülle: 1h,2h,4h,1d")
    parser.add_argument("--no-context", action="store_true", help="rejim ve çapraz piyasa hariç")
    parser.add_argument("--dry-run", action="store_true", help="yalnız plan ve kolon sayısı")
    parser.add_argument("--limit", type=int, default=None, help="ilk N varlık (prova)")
    parser.add_argument("--no-parquet", action="store_true", help="parquet yerine csv.gz yaz")
    args = parser.parse_args(argv)

    intervals = {x.strip() for x in args.intervals.split(",") if x.strip()}
    paths = discover(args.root, intervals)
    if args.limit:
        paths = paths[: args.limit]
    if not paths:
        print(f"Hiç seri bulunamadı: {args.root} / {sorted(intervals)}", file=sys.stderr)
        return 2

    benchmarks = find_benchmark_paths(args.root, intervals)
    print(f"seri: {len(paths)}  periyot: {sorted(intervals)}", flush=True)
    for iv, found in benchmarks.items():
        print(f"  benchmark {iv}: {sorted(found)}", flush=True)

    manifest: list[dict] = []
    warnings: list[str] = []
    total_rows = 0

    # benchmark barlarını periyot başına bir kez yükle
    bench_frames: dict[str, dict[str, pd.DataFrame]] = {}
    for iv, found in benchmarks.items():
        bench_frames[iv] = {name: load_bars(p) for name, p in found.items()}
        if "XU100" not in found:
            warnings.append(f"{iv}: XU100 benchmark bulunamadı — excess getiri hesaplanmayacak")

    for index, path in enumerate(paths, 1):
        group, asset_id, iv = path.parts[-5], path.parts[-4], path.stem
        bars = load_bars(path)
        if not len(bars):
            warnings.append(f"{group}/{asset_id}/{iv}: boş seri")
            continue

        swings = multi_level_swings(bars)
        bframes = bench_frames.get(iv, {})
        matrix = build_feature_matrix(
            bars, swings=swings, benchmarks=bframes if not args.no_context else None,
            include_context=not args.no_context,
        )

        xclose = None
        if "XU100" in bframes:
            xb = bframes["XU100"]
            xclose = pd.Series(xb["close"].to_numpy(float),
                               index=pd.to_datetime(xb["ts_utc"], utc=True))
        matrix = attach_outcomes(matrix, bars, benchmark_close=xclose, horizons=HORIZONS)
        primary = PRIMARY_HORIZON.get(iv, 60)
        matrix.insert(0, "time_split", assign_time_split(
            matrix, bounds=SPLIT_BOUNDS,
            horizon_bars=primary, bars_per_day=BARS_PER_DAY.get(iv)))
        for key, value in (("interval", iv), ("asset_id", asset_id), ("group", group)):
            if key not in matrix.columns:
                matrix.insert(0, key, value)
            else:
                matrix[key] = value

        volume_available = int(matrix["volume_available"].iloc[0]) if "volume_available" in matrix else 0
        if not volume_available:
            warnings.append(f"{group}/{asset_id}/{iv}: hacim yok (data_unsuitable)")

        total_rows += len(matrix)
        if args.dry_run:
            print(f"  [{index}/{len(paths)}] {group}/{asset_id}/{iv}: "
                  f"{len(matrix)} bar × {len(matrix.columns)} kolon", flush=True)
            continue

        out_dir = args.output / iv / group
        out_dir.mkdir(parents=True, exist_ok=True)
        if args.no_parquet:
            out_path = out_dir / f"{asset_id}.csv.gz"
            matrix.to_csv(out_path, index=False, compression="gzip")
        else:
            out_path = out_dir / f"{asset_id}.parquet"
            try:
                matrix.to_parquet(out_path, index=False)
            except Exception as exc:  # pyarrow yoksa csv.gz'e düş
                warnings.append(f"parquet başarısız ({exc}); csv.gz kullanıldı")
                out_path = out_dir / f"{asset_id}.csv.gz"
                matrix.to_csv(out_path, index=False, compression="gzip")

        manifest.append({
            "interval": iv, "group": group, "asset_id": asset_id,
            "path": str(out_path.relative_to(ROOT)),
            "rows": len(matrix), "columns": len(matrix.columns),
            "start": str(matrix["ts_utc"].iloc[0]), "end": str(matrix["ts_utc"].iloc[-1]),
            "volume_available": volume_available,
            "sha256": sha256_of(out_path),
        })
        if index % 25 == 0:
            print(f"  [{index}/{len(paths)}] yazıldı", flush=True)

    if not args.dry_run:
        args.output.mkdir(parents=True, exist_ok=True)
        # önceki çalıştırmaların manifest kayıtlarını koru (periyot periyot üretim için)
        manifest_path = args.output / "manifest.json"
        merged_files: dict[tuple[str, str, str], dict] = {}
        if manifest_path.exists():
            try:
                previous = json.loads(manifest_path.read_text(encoding="utf-8"))
                for entry in previous.get("files", []):
                    if Path(ROOT / entry["path"]).exists():
                        merged_files[(entry["interval"], entry["group"], entry["asset_id"])] = entry
            except Exception as exc:
                warnings.append(f"önceki manifest okunamadı: {exc}")
        for entry in manifest:
            merged_files[(entry["interval"], entry["group"], entry["asset_id"])] = entry
        all_files = sorted(merged_files.values(), key=lambda e: (e["interval"], e["group"], e["asset_id"]))
        all_intervals = sorted({e["interval"] for e in all_files})
        all_warnings = sorted(set(warnings))[:200]
        payload = {
            "schema_version": 1,
            "generated_by": "tools/build_feature_matrix.py",
            "intervals": all_intervals,
            "split_bounds": list(SPLIT_BOUNDS),
            "primary_horizon": PRIMARY_HORIZON,
            "split_note": "kesim sinirlari primary_horizon kadar geri kaydirilir; "
                          "etiketlenemeyen kuyruk 'unlabeled' olur",
            "context_included": not args.no_context,
            "series": len(all_files),
            "total_rows": sum(e["rows"] for e in all_files),
            "files": all_files,
            "warnings": all_warnings,
            "causality": "features use current/past bars only; fwd_* are research labels",
            "known_limits": [
                "2h/4h 1h'den türetilmiştir; dört periyot bağımsız doğrulama değildir.",
                "Hacim yalnız volume_available=1 satırlarda geçerlidir.",
                "time_split takvim bazlıdır (eski sembol-sırası yöntemi kullanılmaz).",
                "OB/FVG kapsam dışıdır (deferred_ob_fvg).",
            ],
        }
        manifest_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nmanifest: {manifest_path}")
        print(f"bu çalıştırma: seri={len(manifest)} satır={total_rows} uyarı={len(warnings)}")
        print(f"manifest toplam: seri={payload['series']} satır={payload['total_rows']} "
              f"periyot={all_intervals}")

    if warnings:
        print("\nUYARILAR (ilk 15):", file=sys.stderr)
        for w in warnings[:15]:
            print(f"  - {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
