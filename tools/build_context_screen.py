"""Bağlam/risk ekranı prototipi (S4) — kendi kendine yeten HTML.

Bir sembol/periyot için as-of bağlam dağılımlarını ve koşullu ölçüm ledger
özetzini statik bir HTML sayfasına dönüştürür. Harici bağımlılık yoktur; veri
akışı ve gerçek zaman iddiası içermez.

Kullanım:
    .venv/bin/python -m tools.build_context_screen --symbol BIST_ASELS --interval 4h
Çıktı: research/measurements/context-labels/<sembol>_<periyot>_screen.html
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

import pandas as pd

from replayman.context_labels import load_registry
from tools.measure_conditional import CACHE, find_bars, load_labels
from replayman.replay import load_bars

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ohlcv"
OUT = ROOT / "research" / "measurements" / "context-labels"
LEDGER = ROOT / "research" / "measurements" / "conditional" / "decision-ledger.csv"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="BIST_ASELS")
    ap.add_argument("--interval", default="4h")
    ap.add_argument("--benchmark", default="IDX_XU100")
    args = ap.parse_args()

    path = find_bars(DATA, args.symbol, args.interval)
    bars = load_bars(path)
    bench = None
    m = sorted((DATA / "bist_indices" / args.benchmark).glob(f"*/bars/{args.interval}.csv"))
    if m:
        bench = {args.benchmark: load_bars(m[0])}
    labels = load_labels(args.symbol, args.interval, DATA, bench, CACHE)

    ts = pd.to_datetime(bars["ts_utc"], utc=True)
    last = ts.max()
    age_days = (pd.Timestamp.now(tz="UTC") - last).days
    reg = load_registry()

    rows = []
    for ctx in reg["contexts"]:
        if ctx["status"] != "active":
            continue
        cid = ctx["id"]
        if cid not in labels.columns:
            continue
        counts = labels[cid].value_counts(dropna=True)
        total = int(counts.sum())
        for band, n in counts.items():
            rows.append((ctx["category"], cid, band, int(n), total, 100.0 * n / total if total else 0.0))

    ledger_summary = {}
    if LEDGER.exists():
        d = pd.read_csv(LEDGER)
        ledger_summary = d["disposition"].value_counts().to_dict()

    contract_items = {}
    contract_path = ROOT / "data" / "ohlcv" / "data_contract_audit.json"
    if contract_path.exists():
        try:
            contract_items = json.loads(contract_path.read_text(encoding="utf-8")).get("items", {})
        except (ValueError, OSError):
            contract_items = {}

    # Olay tablosu: sembol/periyot için son olaylar, same vs post_open fiyatları
    event_rows = []
    for table in (ROOT / "research" / "measurements" / "book-batch1" / "events.csv.gz",
                  ROOT / "research" / "measurements" / "attempts" / "attempt_events.csv"):
        if not table.exists():
            continue
        try:
            ev = pd.read_csv(table, usecols=["asset_id", "interval", "event",
                                             "thesis_direction", "event_ts"], low_memory=False)
        except (ValueError, KeyError):
            continue
        ev = ev[(ev["asset_id"] == args.symbol) & (ev["interval"] == args.interval)]
        if not len(ev):
            continue
        ev["event_ts"] = pd.to_datetime(ev["event_ts"], utc=True)
        ev = ev.sort_values("event_ts").tail(15)
        b = bars.copy()
        b["ts_utc"] = pd.to_datetime(b["ts_utc"], utc=True)
        b = b.sort_values("ts_utc")
        b["_open"] = b["open"]
        b["_close"] = b["close"]
        b["_next_open"] = b["open"].shift(-1)
        m = pd.merge_asof(ev, b[["ts_utc", "_open", "_close", "_next_open"]],
                          left_on="event_ts", right_on="ts_utc", direction="backward")
        for _, r in m.iterrows():
            event_rows.append((r["event"], r["thesis_direction"], r["event_ts"],
                               r["_close"], r["_next_open"]))
        break

    def esc(x):
        return html.escape(str(x))

    parts = ["""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<title>Bağlam ekranı</title><style>
body{font-family:system-ui,sans-serif;margin:2rem;color:#1a1a1a;max-width:900px}
h1{font-size:1.4rem}h2{font-size:1.05rem;margin-top:2rem}
table{border-collapse:collapse;width:100%;font-size:.9rem}
td,th{border-bottom:1px solid #ddd;padding:.35rem .5rem;text-align:left}
th{background:#f4f4f4}.note{color:#666;font-size:.85rem}
.warn{background:#fff4e5;padding:.75rem;border-left:4px solid #e08a00}
</style></head><body>"""]
    parts.append(f"<h1>Bağlam ekranı — {esc(args.symbol)} · {esc(args.interval)}</h1>")
    parts.append(f"<p class='note'>Bar: {len(bars)} · veri: {ts.min()} → {last} · "
                 f"veri yaşı: {age_days} gün · kaynak: {esc(str(path.relative_to(ROOT)))}</p>")
    parts.append("<div class='warn'>Bu ekran <b>tarihsel bağlam</b> gösterir; "
                 "al/sat sinyali, emir veya fiyat yürütme iddiası değildir. "
                 "n küçük olduğunda 'örnek yetersiz' sayılır.</div>")
    parts.append("<h2>Bağlam dağılımları</h2><table><tr><th>Kategori</th><th>Bağlam</th>"
                 "<th>Bant</th><th>Bar</th><th>Pay</th></tr>")
    for cat, cid, band, n, total, share in rows:
        parts.append(f"<tr><td>{esc(cat)}</td><td>{esc(cid)}</td><td>{esc(band)}</td>"
                     f"<td>{n}</td><td>{share:.1f}%</td></tr>")
    parts.append("</table>")

    if ledger_summary:
        parts.append("<h2>Koşullu ölçüm ledger özeti</h2>"
                     "<table><tr><th>Disposition</th><th>Hücre</th></tr>")
        for k, v in ledger_summary.items():
            parts.append(f"<tr><td>{esc(k)}</td><td>{v}</td></tr>")
        parts.append("</table>")
        parts.append("<p class='note'>Ledger, bu sembolü de içeren genel ölçümdür; "
                     "semböl özel bir disposition değildir.</p>")

    if contract_items:
        parts.append("<h2>Veri sözleşmesi denetimi (E03–E12)</h2>"
                     "<table><tr><th>Madde</th><th>Başlık</th><th>Durum</th></tr>")
        for code, item in contract_items.items():
            parts.append(f"<tr><td>{esc(code)}</td><td>{esc(item.get('title'))}</td>"
                         f"<td>{esc(item.get('status'))}</td></tr>")
        parts.append("</table>")
        parts.append("<p class='note'>Kanıtlar: research/specs/data-contract.md. "
                     "E09 veri günceliği açık sınırdır.</p>")

    if event_rows:
        parts.append("<h2>Son olaylar (same vs post_open)</h2>"
                     "<table><tr><th>Olay</th><th>Tez</th><th>Zaman</th>"
                     "<th>same (kapanış)</th><th>post_open (sonraki açılış)</th></tr>")
        for event, direction, ts, same, post in event_rows:
            fmt = lambda x: f"{x:.4f}" if pd.notna(x) else "—"
            parts.append(f"<tr><td>{esc(event)}</td><td>{esc(direction)}</td>"
                         f"<td>{esc(ts)}</td><td>{fmt(same)}</td><td>{fmt(post)}</td></tr>")
        parts.append("</table>")
        parts.append("<p class='note'>same = olay barının kapanışı; "
                     "post_open = bir sonraki barın açılışı. Araç fiyat yürütmez; "
                     "iki zamanın ayrımı rapor amaçlıdır.</p>")

    parts.append("</body></html>")
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{args.symbol}_{args.interval}_screen.html"
    target.write_text("\n".join(parts), encoding="utf-8")
    print(f"ekran: {target}")
    print(f"bar: {len(bars)}  veri yaşı: {age_days} gün")
    print("bağlam dağılımları:")
    for cat, cid, band, n, total, share in rows:
        print(f"  {cid:16s} {band:12s} {n:5d}  {share:5.1f}%")


if __name__ == "__main__":
    main()
