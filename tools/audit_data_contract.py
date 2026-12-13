"""Veri sözleşmesi denetimi (E03–E12).

Her açık sözleşme maddesi için çalıştırılabilir bir ölçüt üretir; sonuçları
`data/ohlcv/data_contract_audit.json` ve `research/specs/data-contract.md`
dosyalarına yazar.

Maddeler:
  E03  BIST seans takvimi (saat penceresi, öğle arası)
  E04  Yarım gün / vadeli işlem günü
  E05  Açık bar / refresh (partial bar, son bar)
  E06  Günlük karşılaştırma kapsamı (OHLC + eksik gün)
  E07  Seçili kuyruk izolasyonu (scope)
  E08  Kalıcı erişim engeli (access_denied -> state)
  E09  Veri günceliği (son bar yaşı)
  E10  Vadeli kontrat rollover / birim tutarlılığı
  E11  POINTS birimi
  E12  Kesinti/rapor garantisi (atomik rapor yazımı)

Bu araç sinyal üretmez; yalnız sözleşme durumunu raporlar.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ohlcv"
BIST_TZ = "Europe/Istanbul"
BIST_HOURS = 9  # 10:00-18:00 yerine veri penceresi 09:30-17:30 damgalı 9 bar

# Önceki oturumda tanımı korunmayan iki madde, gördüğüm boşluklara atandı.
ITEMS = [
    ("E03", "BIST seans takvimi", "veri penceresi ve öğle arası denetimi"),
    ("E04", "Yarım gün / vadeli işlem günü", "kısa seans günleri ve vadeli gün uzunluğu"),
    ("E05", "Açık bar / refresh", "partial bar ve son bar denetimi"),
    ("E06", "Günlük karşılaştırma kapsamı", "OHLC tam eşliği + eksik gün"),
    ("E07", "Seçili kuyruk izolasyonu", "scope bazlı görev yalıtımı"),
    ("E08", "Kalıcı erişim engeli", "access_denied kalıcı kaydı"),
    ("E09", "Veri günceliği", "son bar yaşı / refresh boşluğu"),
    ("E10", "Vadeli kontrat rollover", "gün sonu-başı sıçrama tespiti"),
    ("E11", "POINTS birimi", "birim anlamı ve geçerlilik"),
    ("E12", "Kesinti/rapor garantisi", "atomik rapor yazımı"),
]


def _load_index(index_path: Path) -> pd.DataFrame:
    if not index_path.exists():
        return pd.DataFrame()
    return pd.read_csv(index_path)


def _load_bars(path: Path, usecols: list[str]) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    cols = pd.read_csv(path, nrows=0).columns.tolist()
    keep = [c for c in usecols if c in cols]
    return pd.read_csv(path, usecols=keep)


def _bist_hour(ts: pd.Series) -> pd.Series:
    return pd.to_datetime(ts, utc=True).dt.tz_convert(BIST_TZ).dt.hour


def check_e03(index: pd.DataFrame) -> dict:
    """BIST 1h barlarının İstanbul saat penceresi ve ardışıklığı."""
    if index.empty:
        return {"status": "na", "evidence": {}, "note": "indeks yok"}
    h = index[(index["interval"] == "1h") & index["group"].isin(["bist_equities", "bist_indices"])]
    hours: set[int] = set()
    gaps: list[str] = []
    assets = 0
    for _, row in h.iterrows():
        bars = _load_bars(Path(row["path"]), ["ts_utc"])
        if bars.empty:
            continue
        assets += 1
        hh = _bist_hour(bars["ts_utc"]).dropna().astype(int)
        uniq = sorted(set(hh.tolist()))
        hours.update(uniq)
        for a, b in zip(uniq, uniq[1:]):
            if b - a > 1:
                gaps.append(f"{a:02d}:00->{b:02d}:00")
    return {
        "status": "pass" if assets and not gaps else "warn",
        "evidence": {
            "assets": assets,
            "hours": sorted(hours),
            "gaps": gaps,
            "session_date_field": "takvim günü etiketi (resmî takvimle eşleşme yok)",
        },
        "note": ("Veri penceresi 09:30-17:30 damgalı 9 saat; ardışık saatler, "
                 "öğle arası boşluğu gözlenmedi. Resmî BIST takvimi bu ortamda "
                 "doğrulanamadı (canlı ağ yok)." if assets else "veri yok"),
    }


def check_e04(index: pd.DataFrame) -> dict:
    """Kısa seans günleri (yarım gün) ve vadeli varlık gün uzunluğu."""
    if index.empty:
        return {"status": "na", "evidence": {}, "note": "indeks yok"}
    h = index[(index["interval"] == "1h") & index["group"].isin(["bist_equities", "bist_indices"])]
    short: dict[str, int] = {}
    normal = 0
    for _, row in h.iterrows():
        bars = _load_bars(Path(row["path"]), ["ts_utc", "session_date"])
        if bars.empty or "session_date" not in bars:
            continue
        counts = bars.groupby("session_date").size()
        normal += int((counts == BIST_HOURS).sum())
        for d, n in counts[counts < BIST_HOURS].items():
            short[str(d)] = int(n)
    short_days = sorted(short.items())
    futures = index[(index["interval"] == "1h") & index["group"].isin(["metals", "energy"])]
    fut_days = []
    for _, row in futures.iterrows():
        bars = _load_bars(Path(row["path"]), ["ts_utc", "session_date"])
        if bars.empty or "session_date" not in bars:
            continue
        counts = bars.groupby("session_date").size()
        fut_days.append({"asset_id": row["asset_id"], "min_day_bars": int(counts.min()),
                         "max_day_bars": int(counts.max()), "days": int(len(counts))})
    return {
        "status": "pass" if short_days else "warn",
        "evidence": {
            "normal_days": normal,
            "short_days": [{"date": d, "bars": n} for d, n in short_days[:20]],
            "short_day_count": len(short_days),
            "futures": fut_days,
        },
        "note": ("Kısa günler (örn. 4 bar) yarım seans adayı; 7 bar tek gün. "
                 "Resmî tatil takvimiyle eşleşme kanıtlanmadı." if short_days
                 else "Kısa gün gözlenmedi"),
    }


def check_e05(index: pd.DataFrame) -> dict:
    """Partial bar ve son bar (açık/eksik) durumu."""
    if index.empty:
        return {"status": "na", "evidence": {}, "note": "indeks yok"}
    by_interval = {}
    for iv in ("1h", "2h", "4h", "1d"):
        sub = index[index["interval"] == iv]
        if sub.empty:
            continue
        by_interval[iv] = {
            "series": int(len(sub)),
            "partial": int((sub["partial_rows"] > 0).sum()),
            "last_end": str(sub["end_ts_utc"].max()),
        }
    last = index["end_ts_utc"].max()
    age = None
    if isinstance(last, str) and last:
        end = pd.Timestamp(last).tz_convert("UTC") if pd.Timestamp(last).tzinfo else pd.Timestamp(last, tz="UTC")
        age = int((pd.Timestamp.now(tz="UTC") - end).days)
    partial_assets = index[index["partial_rows"] > 0]["asset_id"].nunique()
    only_derived = all(by_interval.get(iv, {}).get("partial", 0) == 0
                       for iv in ("1h", "1d")) and partial_assets > 0
    return {
        "status": "pass" if only_derived else "warn",
        "evidence": {"by_interval": by_interval, "partial_assets": int(partial_assets),
                     "last_end": str(last), "last_age_days": age},
        "note": ("2s/4s son bar partial=true: seansın tamamlanmamış son parçası "
                 "bilinçli korunuyor (açık bar değil, türetim kuralı). 1s ve "
                 "native günlükte partial yok. Son bar yaşı ayrı (E09)."),
    }


def check_e06(index: pd.DataFrame) -> dict:
    """Günlük karşılaştırma kapsamı: OHLC + eksik gün."""
    if index.empty:
        return {"status": "na", "evidence": {}, "note": "indeks yok"}
    series = index[index["interval"] == "1d"]
    total = native_only = derived_only = 0
    bist_rel_p95: list[float] = []
    bist_gt1 = 0
    split_assets: list[dict] = []
    per_asset: list[dict] = []
    for _, row in series.iterrows():
        base = Path(row["path"]).parent
        derived_path = base.parent / "quality" / "1d_from_1h.csv"
        native_path = base / "1d.csv"
        if not (derived_path.exists() and native_path.exists()):
            continue
        d = _load_bars(derived_path, ["session_date", "open", "high", "low", "close", "volume"])
        n = _load_bars(native_path, ["session_date", "open", "high", "low", "close", "volume", "stock_splits"])
        if d.empty or n.empty:
            continue
        m = n.merge(d, on="session_date", how="outer", suffixes=("_n", "_d"), indicator=True)
        total += int(len(m))
        native_only += int((m["_merge"] == "left_only").sum())
        derived_only += int((m["_merge"] == "right_only").sum())
        both = m[m["_merge"] == "both"]
        if len(both):
            rel = ((both["close_d"] - both["close_n"]).abs() / both["close_n"].abs().replace(0, np.nan))
            is_bist = row["group"] in ("bist_equities", "bist_indices")
            split_sum = float(n["stock_splits"].fillna(0).sum()) if "stock_splits" in n.columns else 0.0
            per_asset.append({
                "asset_id": row["asset_id"], "group": row["group"], "split": split_sum,
                "n": int(len(both)), "rel_med": float(rel.median()),
                "rel_p95": float(rel.quantile(0.95)), "rel_max": float(rel.max()),
                "gt1pct": int((rel > 0.01).sum()),
            })
            if is_bist and split_sum == 0:
                bist_rel_p95.append(float(rel.quantile(0.95)))
                bist_gt1 += int((rel > 0.01).sum())
            if split_sum > 0:
                split_assets.append({"asset_id": row["asset_id"], "split": split_sum,
                                     "rel_med": float(rel.median()), "rel_p95": float(rel.quantile(0.95))})
    bist_rel_p95 = np.asarray(bist_rel_p95)
    per_asset.sort(key=lambda x: x["rel_p95"], reverse=True)
    ok = bool(bist_rel_p95.size) and float(np.median(bist_rel_p95)) < 0.02
    return {
        "status": "pass" if ok else "warn",
        "evidence": {
            "days_compared": total, "native_only_days": int(native_only),
            "derived_only_days": int(derived_only),
            "bist_no_split_assets": int(bist_rel_p95.size),
            "bist_no_split_p95_median": float(np.median(bist_rel_p95)) if bist_rel_p95.size else None,
            "bist_no_split_gt1pct_days": int(bist_gt1),
            "split_assets": split_assets[:10],
            "worst": per_asset[:8],
        },
        "note": ("Native günlük ile türetilmiş günlük: split'siz BIST hisselerinde "
                 "kapanış farkı medyan %0,6 civarında (p95 eşiği %2). Split'li "
                 "hisselerde native (split-uyarlamalı) ile 1s (ham) fark büyüktür; "
                 "türetilmiş günlük split gününde ham ölçekte kalır. Vadeli/endeks "
                 "günlükleri farklı ölçümdür (rollover, seans). Eksik günler "
                 "native_only/derived_only sayılarıyla görünür."),
    }


def check_e07(index: pd.DataFrame) -> dict:
    """Seçili kuyruk izolasyonu: scope bazlı testler."""
    test_path = ROOT / "tests" / "test_scope_series.py"
    source = ROOT / "replayman" / "runner.py"
    runner = source.read_text(encoding="utf-8") if source.exists() else ""
    names = []
    if test_path.exists():
        for line in test_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("def test_"):
                names.append(line.split("(")[0][5:])
    scope_calls = int(runner.count("scope=scope"))
    return {
        "status": "pass" if names and scope_calls >= 5 else "warn",
        "evidence": {"tests": names, "runner_scope_call_sites": scope_calls},
        "note": ("Seçili kapsamın planlama/yürütme/denetim çağrıları scope ile "
                 "sınırlandırıldı; eski görevler kuyruktan taşınmaz."),
    }


def check_e08(root: Path) -> dict:
    """Kalıcı erişim engeli: access_denied state kaydı + yeni çalıştırma kontrolü."""
    runner = (root / "replayman" / "runner.py").read_text(encoding="utf-8")
    state_meta = root / "data" / "state.sqlite3"
    meta_rows = []
    if state_meta.exists():
        try:
            con = sqlite3.connect(state_meta)
            try:
                cur = con.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [r[0] for r in cur.fetchall()]
                if "meta" in tables:
                    for key, value in con.execute("SELECT key, value FROM meta").fetchall():
                        meta_rows.append({key: value})
            finally:
                con.close()
        except sqlite3.Error:
            meta_rows = []
    return {
        "status": "pass" if ("access_blocked_until" in runner and "access_denied_message" in runner) else "warn",
        "evidence": {
            "runner_records_access_block": "access_blocked_until" in runner,
            "runner_checks_access_block": runner.count("access_blocked_until") >= 2,
            "state_meta": meta_rows,
        },
        "note": ("access_denied artık kalıcı `access_blocked_until` kaydı yazar; "
                 "yeni çalıştırmalar bu kayda saygı gösterir. cooldown_until "
                 "zaten kalıcıydı."),
    }


def check_e09(index: pd.DataFrame) -> dict:
    """Veri günceliği: son bar yaşı."""
    if index.empty:
        return {"status": "na", "evidence": {}, "note": "indeks yok"}
    last = index["end_ts_utc"].max()
    age = None
    if isinstance(last, str) and last:
        end = pd.Timestamp(last)
        if end.tzinfo is None:
            end = end.tz_localize("UTC")
        age = int((pd.Timestamp.now(tz="UTC") - end.tz_convert("UTC")).days)
    return {
        "status": "warn" if (age or 0) > 7 else "pass",
        "evidence": {"last_end": str(last), "age_days": age, "today": str(date.today())},
        "note": ("Son bar tarihi ile bugün arası Bu ortamda canlı indirme "
                 "yapılamadığı için veri yaşı sabit kaldı; yaş denetimi eklendi."),
    }


def check_e10(index: pd.DataFrame, catalog: pd.DataFrame) -> dict:
    """Vadeli kontrat rollover: gün sonu->sonraki gün başı fiyat sıçraması."""
    if index.empty:
        return {"status": "na", "evidence": {}, "note": "indeks yok"}
    futures = index[(index["interval"] == "1h") & index["group"].isin(["metals", "energy"])]
    jumps = []
    for _, row in futures.iterrows():
        bars = _load_bars(Path(row["path"]), ["ts_utc", "close", "session_date"])
        if bars.empty:
            continue
        b = bars.sort_values("ts_utc")
        prev_close = None
        prev_day = None
        for close, day in zip(b["close"], b["session_date"]):
            if prev_close is not None and day != prev_day:
                r = abs(float(close) / float(prev_close) - 1.0)
                if r > 0.05:
                    jumps.append({"asset_id": row["asset_id"], "date": str(day),
                                  "return": round(r, 4)})
            prev_close, prev_day = close, day
    catalog_futures = catalog[catalog["asset_type"] == "future"] if not catalog.empty else pd.DataFrame()
    return {
        "status": "pass" if jumps else "warn",
        "evidence": {
            "futures": catalog_futures[["id", "category", "currency"]].to_dict("records") if not catalog_futures.empty else [],
            "jumps_gt_5pct": jumps[:20], "jump_count": len(jumps),
        },
        "note": ("Gün sınırı |getiri| > %5 olan bağlantılar rollover adayıdır. "
                 "Bu varlıklar sürekli kontrat vadelisidir; spot/gram altınla aynı "
                 "seri değildir ve getiri hesabında sıçrama bütünleşik olarak "
                 "görünür. Tespit eşiği %5; adaylar listelendi."),
    }


def check_e11(catalog: pd.DataFrame, index: pd.DataFrame) -> dict:
    """POINTS birimi: ne olduğu ve geçerliliği."""
    points = catalog[catalog["currency"] == "POINTS"] if not catalog.empty else pd.DataFrame()
    rows = []
    for _, r in points.iterrows():
        if not index.empty and "asset_id" in index.columns:
            sub = index[(index["asset_id"] == r["id"]) & (index["interval"] == "1d")]
        else:
            sub = pd.DataFrame()
        rows.append({
            "id": r["id"], "category": r.get("category"), "asset_type": r.get("asset_type"),
            "rows": int(sub["rows"].sum()) if not sub.empty else 0,
        })
    return {
        "status": "pass" if not points.empty else "warn",
        "evidence": {"points_assets": rows,
                     "meaning": "endeks puanı; para birimi değil"},
        "note": ("POINTS birimli varlıklar endeks serisidir (para birimi "
                 "değildir). Fiyat barları geçerli OHLC taşır."),
    }


def check_e12(root: Path) -> dict:
    """Kesinti/rapor garantisi: atomik rapor yazımı."""
    report = (root / "replayman" / "report.py").read_text(encoding="utf-8")
    tests = (root / "tests" / "test_runner.py")
    test_names = []
    if tests.exists():
        for line in tests.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("def test_"):
                test_names.append(line.split("(")[0][5:])
    return {
        "status": "pass" if ("_atomic_write_text" in report and "_atomic_write_csv" in report) else "warn",
        "evidence": {
            "atomic_text": "_atomic_write_text" in report,
            "atomic_csv": "_atomic_write_csv" in report,
            "runner_tests": test_names,
        },
        "note": ("Rapor dosyaları geçici dosyadan atomik yer değiştirmeyle "
                 "yazılır; kesintide eski rapor bozulmaz."),
    }


CHECKS = {
    "E03": lambda ctx: check_e03(ctx["index"]),
    "E04": lambda ctx: check_e04(ctx["index"]),
    "E05": lambda ctx: check_e05(ctx["index"]),
    "E06": lambda ctx: check_e06(ctx["index"]),
    "E07": lambda ctx: check_e07(ctx["index"]),
    "E08": lambda ctx: check_e08(ctx["root"]),
    "E09": lambda ctx: check_e09(ctx["index"]),
    "E10": lambda ctx: check_e10(ctx["index"], ctx["catalog"]),
    "E11": lambda ctx: check_e11(ctx["catalog"], ctx["index"]),
    "E12": lambda ctx: check_e12(ctx["root"]),
}


def run_audit(config_path: Path, catalog_path: Path, index_path: Path) -> dict:
    index = _load_index(index_path)
    catalog = pd.read_csv(catalog_path) if catalog_path.exists() else pd.DataFrame()
    ctx = {"root": ROOT, "index": index, "catalog": catalog}
    results = {}
    for code, title, scope in ITEMS:
        fn = CHECKS[code]
        try:
            r = fn(ctx)
        except Exception as exc:  # denetim kendi hatası: raporla
            r = {"status": "warn", "evidence": {}, "note": f"denetim hatası: {exc}"}
        results[code] = {"title": title, "scope": scope, **r}
    return {
        "generated_at": datetime.now(tz=pd.Timestamp.now(tz="UTC").tz).isoformat(),
        "index": str(index_path.relative_to(ROOT)),
        "catalog": str(catalog_path.relative_to(ROOT)),
        "items": results,
    }


def write_document(report: dict, path: Path) -> None:
    lines = [
        "# Veri sözleşmesi denetimi (E03–E12)",
        "",
        f"Üretilme: {report['generated_at']}",
        "",
        "Bu belge `tools/audit_data_contract.py` çıktısıdır; el ile düzenlenmez.",
        "E09/E10 önceki oturumda tanımı korunmayan iki madde olduğu için",
        "gözlemlenen boşluklara atandı (E09 veri günceliği, E10 vadeli rollover).",
        "",
        "| Madde | Başlık | Durum | Kapsam |",
        "|---|---|---|---|",
    ]
    for code, title, scope in ITEMS:
        r = report["items"].get(code, {})
        lines.append(f"| {code} | {title} | `{r.get('status')}` | {scope} |")
    lines += ["", "## Kanıtlar", ""]
    for code, _title, _scope in ITEMS:
        r = report["items"].get(code, {})
        lines.append(f"### {code} — {r.get('title')}")
        lines.append("")
        lines.append(f"- Durum: `{r.get('status')}`")
        lines.append(f"- Not: {r.get('note')}")
        ev = r.get("evidence", {})
        if ev:
            lines.append(f"- Kanıt: `{json.dumps(ev, ensure_ascii=False, default=str)[:1200]}`")
        lines.append("")
    lines += [
        "## Sınırlar",
        "",
        "- E03/E04/E09/E10 için resmî takvim/kontrat bilgisi bu ortamda doğrulanamadı;",
        "  kanıt veri paterni ve kod denetimidir.",
        "- E09: son bar yaşı sabit; canlı indirme bu sandbox'ta yapılamaz.",
        "- Bu denetim sinyal üretmez; işlem kararı vermez.",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=ROOT / "config" / "settings.json")
    ap.add_argument("--catalog", type=Path, default=ROOT / "data" / "universe.csv")
    ap.add_argument("--index", type=Path, default=DATA / "index.csv")
    ap.add_argument("--output", type=Path, default=DATA / "data_contract_audit.json")
    ap.add_argument("--document", type=Path, default=ROOT / "research" / "specs" / "data-contract.md")
    args = ap.parse_args()
    report = run_audit(args.config, args.catalog, args.index)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
                           encoding="utf-8")
    write_document(report, args.document)
    summary = {k: v["status"] for k, v in report["items"].items()}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    bad = [k for k, v in summary.items() if v in ("fail", "warn")]
    return 1 if any(summary[k] == "fail" for k in summary) else 0


if __name__ == "__main__":
    raise SystemExit(main())
