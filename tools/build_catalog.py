"""Katalog dosyalarını **mevcut** çıktılardan üretir; hiçbir sonucu yeniden hesaplamaz.

Üretilenler (hepsi `research/catalog/` altında):

- `studies.json`   : her araştırma paketi için ad/yol, soru/aile, veri+dönem, kapsam
                     desteği, çıktı dosyaları, sınırlamalar, kod/veri sürümü.
- `families.json`  : gerçek duruma göre aile tablosu (kodda olmayan aile "yok" yazar).
- `decisions.json` : eski karar etiketleri (aynen korunur) + standart öneri + güven.
- `data_versions.json` : mevcut veri sürümü + eski çalıştırmaların sürümü ("bilinmiyor").

Eski çalıştırmaların kod sürümü **bilinmiyor**: o gün hangi commit'in çalıştığı
kayıtlı değil. Bugünkü commit geçmişe yazılmaz (UNKNOWN).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from replayman import runlog, studies

CATALOG = Path("research/catalog")
MEASUREMENTS = Path("research/measurements")
UNKNOWN = "unknown"

FAMILIES = [
    {
        "aile": "mum_anatomisi",
        "gercek_durum": "var",
        "kanit": ["cilt2-single-candles", "cilt2-multi-candles", "ohlcv-baseline"],
        "olay_tanimi": "Gövde/fitil oranı, pin, marubozu, engulfing, harami, star, üç asker/karga.",
        "not": "Sadece kapanmış mum üzerinden; mum içi sıra yok.",
    },
    {
        "aile": "tepe_dip_ve_yapi",
        "gercek_durum": "var",
        "kanit": ["cilt2-swing-geometry", "attempts", "cilt2-lifecycle", "ohlcv-baseline"],
        "olay_tanimi": "Teyitli pivot, eşit uç, ikinci deneme, kırılım yaşam döngüsü.",
        "not": "Pivot yalnız teyit barında yayımlanır (confirmed_position).",
    },
    {
        "aile": "hacim_fiyat",
        "gercek_durum": "var_ama_veri_kapili",
        "kanit": ["cilt1-volume-vwap", "cilt1-volume-profile", "cilt2-volume-mtf"],
        "olay_tanimi": "RVOL, rolling/anchored VWAP, POC/value area, göreceli hacim.",
        "not": "İlk saatlik bar hacmi çoğu seansta 0 yazılı; bu aile grup kapısıyla sınırlandırılmalı.",
    },
    {
        "aile": "daralma_genisleme",
        "gercek_durum": "var",
        "kanit": ["cilt2-compression", "cilt1-volatility", "cilt2-pressure-quality"],
        "olay_tanimi": "6/10/15 bar sıkışma, Bollinger/ATR sıkışması, ilk taşma.",
        "not": "",
    },
    {
        "aile": "gecmis_fiyat_konumu",
        "gercek_durum": "var",
        "kanit": ["cilt1-level-tools", "atk-p2-p7", "cilt2-location-context"],
        "olay_tanimi": "Önceki gün/hafta seviyeleri, teyitli S/R, Fibonacci, rejim konumu.",
        "not": "Seviyeler \"aday\" olarak kurulur; tepki ayrı ölçülür.",
    },
    {
        "aile": "harmonik_ve_formasyon",
        "gercek_durum": "yok",
        "kanit": [],
        "olay_tanimi": "AB=CD, Gartley, Bat, kelebek, OBO.",
        "not": "Kodda harmonik/AB=CD/Gartley/Bat ve OBO dedektörü YOK; isim benzerliği olan "
               "formation_events yalnız ikili tepe/dip (double top/bottom) üretir. Katalogda var sayılmaz.",
    },
    {
        "aile": "hisse_grup_evren",
        "gercek_durum": "kismi",
        "kanit": ["market-context", "macro-risk-screen"],
        "olay_tanimi": "Endeks/kur/emtia bağlamı, evren dağılımı.",
        "not": "Evren yüzdesi tek hissenin olasılığı değildir; sonuçlar sembol bazında ayrıştırılmalı.",
    },
]


def sha256(path: Path) -> str:
    return runlog.sha256_file(path)


def load_summary(directory: Path) -> dict:
    path = directory / "summary.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"_error": "summary.json okunamadı"}


def file_inventory(directory: Path, limit: int = 12) -> list[dict]:
    if not directory.exists():
        return []
    files = [p for p in sorted(directory.rglob("*")) if p.is_file()]
    files.sort(key=lambda p: p.stat().st_size, reverse=True)
    return [{"path": p.relative_to(directory).as_posix(), "bytes": p.stat().st_size}
            for p in files[:limit]]


def study_entries() -> list[dict]:
    entries = []
    for spec in studies.STUDIES:
        directory = Path(spec.legacy_output)
        summary = load_summary(directory)
        entry = {
            "id": spec.id,
            "baslik": spec.title,
            "aile": spec.family,
            "betik": spec.module,
            "cikti_dizini": spec.legacy_output,
            "cikti_var": directory.exists(),
            "dosya_sayisi": sum(1 for p in directory.rglob("*") if p.is_file()) if directory.exists() else 0,
            "one_cikan_dosyalar": file_inventory(directory),
            # Eski çalıştırmaların sürümü kayıtlı değil:
            "kod_surumu": UNKNOWN,
            "veri_surumu": UNKNOWN,
            "surum_notu": "Eski çalıştırmada commit/veri indeksi kaydedilmemişti; 'bilinmiyor' bırakıldı.",
            "kapsam_destegi": spec.scope,
            "kapsam_notu": spec.scope_note,
            "baska_olcumleri_girdi_olarak_okur": spec.reads_other_studies,
            "ozet_anahtarlari": sorted(k for k in summary if not k.startswith("_"))[:20],
            "olay_sayilari": {k: summary[k] for k in ("events", "event_counts", "events_by_type")
                             if k in summary},
            "sinirlamalar": summary.get("limitations", []),
            "ornek_veri_donemi": _period(summary),
        }
        entries.append(entry)
    return entries


def _period(summary: dict) -> dict:
    keys = ("train_end", "validation_end", "start", "end", "period")
    return {k: summary[k] for k in keys if k in summary}


def decision_entries() -> dict:
    mapping = json.loads((CATALOG / "label_map.json").read_text(encoding="utf-8"))
    table = pd.read_csv(MEASUREMENTS / "atk-final" / "cross_book_evidence_matrix.csv")
    counts = table["status"].value_counts()
    rows = []
    for label, count in counts.items():
        proposal = mapping["eslesme"].get(label)
        rows.append({
            "eski_etiket": label,
            "kaynak": "research/measurements/atk-final/cross_book_evidence_matrix.csv",
            "kullanim_sayisi": int(count),
            "standart_oneri": proposal[0] if proposal else None,
            "guven": proposal[1] if proposal else "incelenecek",
            "not": "" if proposal else "Standart sözlükte anlamca karşılığı yok; incelenecek.",
        })
    unmapped = [r["eski_etiket"] for r in rows if r["standart_oneri"] is None]
    return {
        "schema_version": 1,
        "uretim_zamani": datetime.now(timezone.utc).isoformat(),
        "kural": "Eski etiketler aynen korunur; öneriler ayrı alandadır; zorla birleştirme yok.",
        "standart_terimler": mapping["standart_terimler"],
        "etiketler": rows,
        "ozet": {
            "eski_etiket_sayisi": len(rows),
            "standart_terim_sayisi": len(mapping["standart_terimler"]),
            "birebir_eslesen": sum(1 for r in rows if r["guven"] == "exact"),
            "yaklasik": sum(1 for r in rows if r["guven"] == "close"),
            "incelenecek": sum(1 for r in rows if r["guven"] == "review") + len(unmapped),
            "onerisi_olmayan": unmapped,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=CATALOG)
    args = parser.parse_args(argv)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    entries = study_entries()
    (out / "studies.json").write_text(json.dumps({
        "schema_version": 1,
        "uretim_zamani": datetime.now(timezone.utc).isoformat(),
        "kural": "Bu dosya mevcut çıktıları tarif eder; hiçbir sonucu yeniden hesaplamaz.",
        "calisma_sayisi": len(entries),
        "calismalar": entries,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (out / "families.json").write_text(json.dumps({
        "schema_version": 1,
        "uretim_zamani": datetime.now(timezone.utc).isoformat(),
        "aileler": FAMILIES,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    decisions = decision_entries()
    (out / "decisions.json").write_text(json.dumps(decisions, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")

    index = Path("data/ohlcv/index.csv")
    (out / "data_versions.json").write_text(json.dumps({
        "schema_version": 1,
        "uretim_zamani": datetime.now(timezone.utc).isoformat(),
        "mevcut_veri": runlog.data_version(),
        "indeks_dosyasi": {"path": index.as_posix(), "sha256": sha256(index) if index.exists() else UNKNOWN,
                           "satir_sayisi": int(len(pd.read_csv(index))) if index.exists() else None},
        "eski_calistirmalar": {
            "kod_surumu": UNKNOWN,
            "veri_surumu": UNKNOWN,
            "neden": "Çalıştırma kaydı (run.json) yok; o günkü commit ve veri indeksi bilinmiyor.",
            "kural": "Bugünkü commit geçmiş bir çalıştırmaya atfedilmez.",
        },
        "ayar_dosyasi": {"path": "config/settings.json",
                         "sha256": sha256(Path("config/settings.json"))},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"studies={len(entries)} etiket={len(decisions['etiketler'])} "
          f"aile={len(FAMILIES)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
