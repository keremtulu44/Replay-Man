"""Kayıtlı bir araştırmayı tek sembol / seçilmiş sembol / tam evren kapsamında çalıştırır.

Örnekler:

    python -m tools.study --list
    python -m tools.study --study cilt2-single-candles --symbols ASELS \
        --out research/runs/2026-12-17-asels-single-candles
    python -m tools.study --study attempts --symbols ASELS,THYAO --intervals 4h --out ...
    python -m tools.study --study ohlcv-baseline          # tam evren, eski dizin

Güvenlik kuralları:

- Varsayılan olarak `research/measurements/**` altına **yazmaz**; bunun için
  `--allow-legacy-output` gerekir. Eski sonuçların üzerine yanlışlıkla yazmayı önler.
- Her çalıştırma `run.json` üretir: kod sürümü, veri sürümü, kapsam, parametreler,
  çıktıların SHA-256'sı.
- Evren karşılaştırması **zorunlu değildir**; `--compare` yalnız mevcut sembol bazlı
  özet dosyası varsa ve yalnız o sembolü göstererek ekler (yeniden hesaplamaz).
"""
from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

import pandas as pd

from replayman import runlog, scope, studies

LEGACY_ROOT = Path("research/measurements").resolve()
DEFAULT_RUNS = Path("research/runs")

# Sembol bazlı özet dosyaları (varsa) evren referansı olarak kullanılabilir.
REFERENCE_FILES = ("symbol_results.csv", "structure_symbol_results.csv",
                   "attempt_symbol_results.csv")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="kayıtlı çalışmaları listele")
    parser.add_argument("--study", help="çalışma kimliği (--list ile görülebilir)")
    parser.add_argument("--symbols", help="ASELS,THYAO gibi virgüllü liste")
    parser.add_argument("--groups", help="bist_equities,metals gibi grup filtresi")
    parser.add_argument("--intervals", help="1h,4h gibi periyot filtresi")
    parser.add_argument("--start", help="ISO tarih (ts_utc alt sınırı)")
    parser.add_argument("--end", help="ISO tarih (ts_utc üst sınırı)")
    parser.add_argument("--min-bars", type=int, default=scope.DEFAULT_MIN_BARS,
                        help="uyarı eşiği: bu bar sayısının altındaki dosyalar işaretlenir")
    parser.add_argument("--out", help="çıktı dizini (varsayılan: research/runs/<zaman>-<çalışma>)")
    parser.add_argument("--allow-legacy-output", action="store_true",
                        help="research/measurements altına yazmaya izin ver (eski sonucu ezer!)")
    parser.add_argument("--compare", action="store_true",
                        help="varsa kayıtlı sembol özetini referans olarak ekle (yeniden hesaplamaz)")
    parser.add_argument("--dry-run", action="store_true", help="kapsamı çöz, çalıştırma")
    return parser.parse_args(argv)


def list_studies() -> None:
    print(f"{'çalışma':<32}{'kapsam':<9}{'aile':<12}başlık")
    for spec in studies.STUDIES:
        print(f"{spec.id:<32}{spec.scope:<9}{spec.family:<12}{spec.title}")


def resolve_output(args: argparse.Namespace, spec: studies.StudySpec) -> Path:
    if args.out:
        out = Path(args.out)
    else:
        stamp = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H-%M")
        suffix = "universe" if not args.symbols else "-".join(
            s.strip().upper() for s in args.symbols.split(",") if s.strip())[:40]
        out = DEFAULT_RUNS / f"{stamp}-{spec.id}-{suffix}"
    resolved = out.resolve()
    inside_legacy = LEGACY_ROOT == resolved or LEGACY_ROOT in resolved.parents
    if inside_legacy and not args.allow_legacy_output:
        raise SystemExit(
            f"Reddedildi: {out} kayıtlı sonuçların altında. Eski sonuçları korumak için "
            f"başka bir --out verin veya bilinçli olarak --allow-legacy-output kullanın."
        )
    return out


def reference_table(spec: studies.StudySpec, asset_ids: list[str]) -> tuple[pd.DataFrame, str]:
    """Mevcut (yeniden hesaplanmayan) sembol özetinden referans satırları çeker."""
    legacy = Path(spec.legacy_output)
    for name in REFERENCE_FILES:
        path = legacy / name
        if not path.exists():
            continue
        frame = pd.read_csv(path)
        if "asset_id" not in frame.columns:
            continue
        subset = frame[frame["asset_id"].astype(str).isin(asset_ids)]
        if subset.empty:
            continue
        return subset, path.as_posix()
    return pd.DataFrame(), ""


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list or not args.study:
        list_studies()
        return 0
    spec = studies.get(args.study)
    out = resolve_output(args, spec)

    symbols = tuple(s.strip() for s in (args.symbols or "").split(",") if s.strip()) or None
    groups = tuple(s.strip() for s in (args.groups or "").split(",") if s.strip()) or None
    intervals = tuple(s.strip() for s in (args.intervals or "").split(",") if s.strip()) or None
    if symbols and spec.scope == "none":
        raise SystemExit(
            f"'{spec.id}' tek/az sembol kapsamını desteklemiyor. Sebep: {spec.scope_note or 'başka ölçüm dosyalarını girdi olarak okuyor.'}"
        )

    run_scope = scope.Scope(symbols=symbols, groups=groups, intervals=intervals,
                            start=args.start, end=args.end, output_dir=out.as_posix(),
                            label=("single_symbol" if symbols and len(symbols) == 1
                                   else "selected_symbols" if symbols else "universe"),
                            min_bars=args.min_bars)
    run_scope.install()

    info = scope.describe(Path("data/ohlcv"), run_scope)
    description = {
        "label": run_scope.label,
        "requested": {"symbols": symbols, "groups": groups, "intervals": intervals,
                      "start": args.start, "end": args.end},
        "resolved": info,
        "study_scope_support": spec.scope,
        "study_scope_note": spec.scope_note,
    }
    print(f"[kapsam] {run_scope.label}: {info['file_count']} dosya, "
          f"{len(info['resolved_symbols'])} sembol")
    for warning in info["warnings"]:
        print(f"[uyarı] {warning}")
    if args.dry_run:
        print("[dry-run] çalıştırma yapılmadı.")
        scope.Scope.clear()
        return 0

    out.mkdir(parents=True, exist_ok=True)
    record = runlog.RunRecord(study_id=spec.id, output_dir=out, scope=description,
                              params={"cli": vars(args)}, warnings=list(info["warnings"]))
    record.code = runlog.code_version()
    record.data = runlog.data_version()
    record.links = {"legacy_output": spec.legacy_output, "module": spec.module}

    if args.compare:
        asset_ids = info["resolved_symbols"]
        table, source = reference_table(spec, asset_ids)
        if table.empty:
            record.warnings.append("evren referansı bulunamadı (sembol bazlı özet yok); --compare atlandı")
        else:
            table.to_csv(out / "universe_reference.csv", index=False)
            record.notes.append(f"universe_reference.csv kaynağı: {source} (yeniden hesaplanmadı)")
            record.links["reference_source"] = source

    try:
        module = importlib.import_module(spec.module)
        module.main()
        status, error = "completed", None
    except SystemExit as exc:  # betik kendi hatasıyla çıktıysa kaydı yine yaz
        status, error = "failed", f"SystemExit: {exc}"
    except Exception as exc:  # noqa: BLE001 - kayıt için geniş yakalama
        status, error = "failed", f"{type(exc).__name__}: {exc}"
    finally:
        scope.Scope.clear()

    payload = record.finish(status=status, error=error)
    print(f"[{status}] {spec.id} -> {out}")
    print(f"[run] kod={payload['code']['label']} veri={payload['data']['label']} "
          f"çıktı={len(payload['outputs'])} dosya")
    if error:
        print(f"[hata] {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
