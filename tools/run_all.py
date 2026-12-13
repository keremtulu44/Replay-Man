"""TEK KOMUT — her şeyi toplu test et.

    .venv/bin/python -m tools.run_all

Sırayla:
  1. Veri denetimi (bölme, sızıntı, horizon, yön simetrisi sabitleri)
  2. Ölçüm motoru — Y1, Y2, Y3, Y5, Y6 × 1h, 2h, 4h, 1d
  3. Çoklu karşılaştırma denetimi — FDR, sıfır simülasyonu, küme testi, güç
  4. Etki büyüklüğü taraması — 17 indikatör × tüm teknikler (bantsız)
  5. Özet rapor — research/measurements/research/OZET.md

Çıktı: research/measurements/research/ (CSV + JSON + OZET.md)
Bilerek yapılmayanlar: hiçbir kural "doğrulandı" ilan edilmez, al/sat sinyali yok.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python")


def run(title: str, argv: list[str]) -> tuple[bool, float]:
    print(f"\n{'=' * 96}\n{title}\n{'=' * 96}", flush=True)
    t0 = time.time()
    proc = subprocess.run([PY, *argv], cwd=ROOT)
    dt = time.time() - t0
    ok = proc.returncode == 0
    print(f"\n[{'TAMAM' if ok else 'HATA'}] {title} — {dt:.1f}s", flush=True)
    return ok, dt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--intervals", default="1h,2h,4h,1d")
    ap.add_argument("--nulls", type=int, default=20)
    ap.add_argument("--skip-tests", action="store_true")
    ap.add_argument("--skip-audit", action="store_true")
    args = ap.parse_args()

    intervals = [x.strip() for x in args.intervals.split(",") if x.strip()]
    t_start = time.time()
    steps: list[tuple[str, bool, float]] = []

    if not args.skip_tests:
        ok, dt = run("0/5 · Birim testleri (143 test)", ["-m", "pytest", "tests/", "-q"])
        steps.append(("Birim testleri", ok, dt))
        if not ok:
            print("\nBirim testleri geçmedi — devam edilmiyor.", flush=True)
            sys.exit(1)

    ok, dt = run("0.5/5 · Veri sözleşmesi denetimi (E03–E12)",
                 ["-m", "tools.audit_data_contract"])
    steps.append(("Veri sözleşmesi", ok, dt))

    ok, dt = run(
        f"1/5 · Ölçüm motoru — Y1/Y2/Y3/Y5/Y6 × {','.join(intervals)}",
        ["-m", "tools.measure_research", "--intervals", ",".join(intervals)],
    )
    steps.append(("Ölçüm motoru", ok, dt))
    if not ok:
        sys.exit(1)

    ok, dt = run(
        "2/5 · Etki büyüklüğü taraması — 17 indikatör × tüm teknikler",
        ["-m", "tools.scan_effect_sizes", "--intervals", ",".join(intervals)],
    )
    steps.append(("Etki taraması", ok, dt))

    ok, dt = run(
        "3/5 · Ufuk taraması — 5/20/40/60 bar × 4 periyot",
        ["-m", "tools.scan_horizons", "--intervals", ",".join(intervals)],
    )
    steps.append(("Ufuk taraması", ok, dt))

    ok, dt = run(
        "4/5 · Tanım artefaktı denetimi (T1/T2/T3/K2)",
        ["-m", "tools.check_definition_artifact"],
    )
    steps.append(("Tanım denetimi", ok, dt))

    if not args.skip_audit:
        ok, dt = run(
            f"5/5 · Çoklu karşılaştırma denetimi (FDR + {args.nulls} sıfır simülasyonu)",
            ["-m", "tools.audit_multiple_testing", "--nulls", str(args.nulls)],
        )
        steps.append(("Çoklu karşılaştırma", ok, dt))

    ok, dt = run("Taktik yorumu (YORUM.md, FARKLAR.md)", ["-m", "tools.interpret_tactics"])
    steps.append(("Taktik yorumu", ok, dt))

    ok, dt = run("Bilgi aileleri (AILELER.md)", ["-m", "tools.interpret_families"])
    steps.append(("Bilgi aileleri", ok, dt))

    ok, dt = run("Bağlam laboratuvarı (240 bağlam)", ["-m", "tools.context_lab"])
    steps.append(("Bağlam laboratuvarı", ok, dt))

    ok, dt = run("Bağlam raporu (BAGLAMLAR.md)", ["-m", "tools.summarize_contexts"])
    steps.append(("Bağlam raporu", ok, dt))

    ok, dt = run("Özet rapor (OZET.md)", ["-m", "tools.summarize_research"])
    steps.append(("Özet rapor", ok, dt))

    total = time.time() - t_start
    print(f"\n{'=' * 96}\nBITTI — toplam {total / 60:.1f} dk\n{'=' * 96}")
    for name, ok, dt in steps:
        print(f"  {'✓' if ok else '✗'} {name:34s} {dt:7.1f}s")
    print(f"\nÇıktı: research/measurements/research/")
    print(f"Rapor: research/measurements/research/OZET.md")
    if not all(ok for _, ok, _ in steps):
        sys.exit(1)


if __name__ == "__main__":
    main()
