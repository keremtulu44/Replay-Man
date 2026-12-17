"""Veri kalitesi denetimi: mevcut OHLCV'yi **değiştirmeden** durumunu belgeler.

Çıktı: `research/catalog/data_quality/` altında CSV + summary + README.
Hiçbir fiyat/hacim düzeltilmez, tamamlanmaz veya silinmez.

Kullanım:
    python -m tools.audit_data_quality
    python -m tools.audit_data_quality --root data/ohlcv --output research/catalog/data_quality
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from replayman import dataquality as dq
from replayman.replay import load_bars

INTERVALS = ("1h", "2h", "4h", "1d")


def bar_files(root: Path) -> list[Path]:
    return sorted(p for p in root.glob("*/*/*/bars/*.csv") if p.stem in INTERVALS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/ohlcv"))
    parser.add_argument("--output", type=Path, default=Path("research/catalog/data_quality"))
    parser.add_argument("--jump-threshold", type=float, default=-0.20)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)

    volume_rows: list[dict] = []
    first_rows: list[dict] = []
    recon_rows: list[dict] = []
    finding_rows: list[dict] = []
    jump_rows: list[dict] = []

    for path in bar_files(args.root):
        group, asset_id, series_id = path.parts[-5], path.parts[-4], path.parts[-3]
        interval = path.stem
        bars = load_bars(path, complete_only=False)
        profile = dq.volume_profile(bars)
        volume_rows.append({"group": group, "asset_id": asset_id, "interval": interval,
                            "path": path.as_posix(), **profile})
        if interval == "1h":
            first_rows.append({"group": group, "asset_id": asset_id, "interval": interval,
                               **{k: v for k, v in dq.first_bar_profile(bars).items()},
                               **{k: v for k, v in dq.session_coverage(bars).items()}})
            native_path = path.with_name("1d.csv")
            if native_path.exists():
                native = load_bars(native_path, complete_only=False)
                recon = dq.daily_reconciliation(bars, native)
                recon_rows.append({"group": group, "asset_id": asset_id, **recon})
                jumps = dq.detect_jumps(bars, threshold=args.jump_threshold)
                for row in jumps.to_dict("records"):
                    jump_rows.append({"group": group, "asset_id": asset_id, **row})
                if not jumps.empty:
                    finding = dq.classify_adjustment(bars, native, asset_id=asset_id,
                                                     threshold=args.jump_threshold)
                    finding_rows.append({"group": group, "asset_id": asset_id, **dq.to_record(finding)})

    volume = pd.DataFrame(volume_rows)
    first = pd.DataFrame(first_rows)
    recon = pd.DataFrame(recon_rows)
    findings = pd.DataFrame(finding_rows)
    jumps = pd.DataFrame(jump_rows)

    volume.to_csv(out / "volume_profile.csv", index=False, encoding="utf-8")
    first.to_csv(out / "first_bar_of_session.csv", index=False, encoding="utf-8")
    recon.to_csv(out / "daily_reconciliation.csv", index=False, encoding="utf-8")
    findings.to_csv(out / "adjustment_findings.csv", index=False, encoding="utf-8")
    jumps.to_csv(out / "price_jumps_1h.csv", index=False, encoding="utf-8")

    summary = {
        "scope": {"root": args.root.as_posix(), "bar_files": len(volume_rows)},
        "volume": {
            "by_group_interval": (
                volume.groupby(["group", "interval"])
                .agg(files=("asset_id", "size"),
                     zero_share_mean=("zero_share", "mean"),
                     positive_files=("supplied_positive", lambda s: int((s > 0).sum())),
                     interpretations=("interpretation", lambda s: sorted(set(s))))
                .reset_index().to_dict("records")
            ),
            "note": "supplied_zero 'işlem yok' demek değildir; yalnız alanın 0 geldiğini söyler.",
        },
        "first_bar_of_session": {
            "equities_sessions": int(first.loc[first.group == "bist_equities", "sessions"].sum())
            if not first.empty else 0,
            "equities_first_bar_zero": int(first.loc[first.group == "bist_equities", "first_bar_zero"].sum())
            if not first.empty else 0,
            "equities_first_bar_positive": int(first.loc[first.group == "bist_equities", "first_bar_positive"].sum())
            if not first.empty else 0,
            "equities_rest_zero": int(first.loc[first.group == "bist_equities", "rest_zero"].sum())
            if not first.empty else 0,
            "utc_hours": sorted({h for hs in first.get("first_bar_utc_hours", pd.Series(dtype=object)) for h in (hs or [])}),
        },
        "daily_reconciliation": {
            "assets": int(len(recon)),
            "median_close_ratio": float(recon["close_ratio_median"].median()) if len(recon) else None,
            "median_volume_ratio": float(recon["volume_ratio_median"].median()) if len(recon) else None,
            "share_days_close_within_0_5pct": float((recon["close_within_0_5pct"] * recon["days"]).sum() / recon["days"].sum())
            if len(recon) else None,
            "note": "Saatlik toplam ile sağlayıcı günlüğü karşılaştırılır; hangisinin 'doğru' olduğu bu veriden bilinemez.",
        },
        "adjustment": {
            "labels": findings["label"].value_counts().to_dict() if len(findings) else {},
            "assets": findings["asset_id"].tolist() if len(findings) else [],
        },
        "price_jumps": {"count": int(len(jumps))},
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
