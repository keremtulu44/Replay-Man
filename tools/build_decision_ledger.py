"""Karar ledger'ı (S3): koşullu hücreleri disposition'a çevirir.

Girdi: tools/measure_conditional.py çıktıları (cells.csv.gz, direction_symmetry.csv).
Çıktı: research/measurements/conditional/decision-ledger.csv + OZET.md

Disposition sınıfları:
  validated          : tüm kapılar + bölüm/ufuk tutarlılığı (şu ana kadar hedef)
  context_required   : küme/FDR/maliyet/yön simetrisi geçer, ama tam stabil değil
  chance_like        : FDR veya küme eşiğini geçemez
  negative           : geçerli ama tez yönünün tersi
  insufficient_sample: n<100 veya küme<10

Bu araç sinyal üretmez; al/sat kararı vermez.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "measurements" / "conditional"

MIN_N = 100
MIN_CLUSTERS = 10
COST = 0.0025
HORIZONS = {"1h": (5, 20, 40, 60), "2h": (5, 20, 40, 60), "4h": (5, 20, 40, 60), "1d": (5, 20, 40)}


def sign(x):
    if not np.isfinite(x) or x == 0:
        return 0
    return 1 if x > 0 else -1


def horizon_neighbourhood(cells: pd.DataFrame) -> dict:
    """Aynı (periyot, bağlam, bant, olay, yön, dönem) için komşu ufuk aynı işaretli mi?"""
    out = {}
    keys = ["interval", "context", "band", "event", "thesis_direction", "split"]
    for key, g in cells.groupby(keys, observed=True):
        iv = key[0]
        hs = sorted(g["horizon"].tolist())
        if len(hs) < 2:
            out[key] = None
            continue
        signs = dict(zip(g["horizon"], np.sign(g["median_excess"])))
        pairs = []
        for a, b in zip(hs, hs[1:]):
            # yalın komşuluk yok; en yakın iki ufuk
            pairs.append(signs.get(a, 0) == signs.get(b, 0) != 0)
        out[key] = bool(all(pairs)) if pairs else None
    return out


def split_consistency(cells: pd.DataFrame) -> dict:
    """train/validation/test aynı işaretli mi?"""
    out = {}
    keys = ["interval", "horizon", "context", "band", "event", "thesis_direction"]
    for key, g in cells.groupby(keys, observed=True):
        signs = dict(zip(g["split"], np.sign(g["median_excess"])))
        present = [signs[s] for s in ("train", "validation", "test") if s in signs]
        if len(present) >= 2 and all(s != 0 for s in present):
            out[key] = bool(len(set(present)) == 1)
        else:
            out[key] = None
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=Path, default=OUT / "cells.csv.gz")
    ap.add_argument("--symmetry", type=Path, default=OUT / "direction_symmetry.csv")
    ap.add_argument("--output", type=Path, default=OUT / "decision-ledger.csv")
    ap.add_argument("--label", default="book-batch1")
    args = ap.parse_args()

    cells = pd.read_csv(args.cells)
    sym = pd.read_csv(args.symmetry)
    sym_keys = ["interval", "horizon", "context", "band", "event"]
    cells = cells.merge(sym[sym_keys + ["separates", "market_artifact"]], on=sym_keys, how="left")

    hn = horizon_neighbourhood(cells)
    sc = split_consistency(cells)
    cells["horizon_neighbour_ok"] = [hn.get((r.interval, r.context, str(r.band), r.event,
                                            r.thesis_direction, r.split)) for r in cells.itertuples()]
    cells["split_consistent"] = [sc.get((r.interval, r.horizon, r.context, str(r.band),
                                         r.event, r.thesis_direction)) for r in cells.itertuples()]

    cells["cost_ok"] = (np.sign(cells["median_excess"]) == np.sign(cells["net_median_0.0025"])) & \
                       (np.sign(cells["median_excess"]) != 0)
    cells["enough"] = (cells["n"] >= MIN_N) & (cells["clusters"] >= MIN_CLUSTERS)
    cells["fdr_ok"] = cells["cluster_q"] < 0.05
    cells["direction_ok"] = cells["separates"].fillna(False).astype(bool)
    cells["sign"] = np.sign(cells["median_excess"])
    cells["thesis_sign"] = cells["thesis_direction"].map({"up": 1, "down": -1})
    cells["direction_matches_thesis"] = cells["sign"] == cells["thesis_sign"]

    def disposition(r):
        if not r["enough"]:
            return "insufficient_sample"
        if not (r["fdr_ok"] and r["cost_ok"] and r["direction_ok"]):
            return "chance_like"
        if not r["direction_matches_thesis"]:
            return "negative"
        if r["split_consistent"] and r["horizon_neighbour_ok"]:
            return "validated"
        return "context_required"

    cells["disposition"] = cells.apply(disposition, axis=1)
    cells.to_csv(args.output, index=False)

    counts = cells["disposition"].value_counts().to_dict()
    summary = {
        "label": args.label,
        "cells": int(len(cells)),
        "dispositions": counts,
        "validated": counts.get("validated", 0),
        "context_required": counts.get("context_required", 0),
        "chance_like": counts.get("chance_like", 0),
        "negative": counts.get("negative", 0),
        "insufficient_sample": counts.get("insufficient_sample", 0),
        "gates": {"min_n": MIN_N, "min_clusters": MIN_CLUSTERS, "cluster_fdr_q": 0.05,
                  "cost": COST, "direction_symmetry": True,
                  "horizon_neighbourhood": True, "split_consistency": "validated için zorunlu"},
    }
    (args.output.parent / "ledger_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n")

    lines = ["# Koşullu ölçüm — karar ledger özeti", "",
             f"Hücre: **{len(cells)}**", "",
             "| Disposition | Sayı |", "|---|---:|"]
    for k in ("validated", "context_required", "chance_like", "negative", "insufficient_sample"):
        lines.append(f"| `{k}` | {counts.get(k, 0)} |")
    lines += ["", "## Kapılar", "",
              f"- n ≥ {MIN_N} ve küme ≥ {MIN_CLUSTERS}",
              f"- Küme (hisse) bazlı FDR q < 0,05",
              f"- Maliyet sonrası ({COST}) işaret korunur",
              "- Yön simetrisi (K2) ayrışıyor",
              "- `validated` için train/validation/test tutarlılığı + ufuk komşuluğu",
              "", "> Bu özet sinyal üretmez; al/sat kararı vermez.", ""]
    (args.output.parent / "OZET.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
