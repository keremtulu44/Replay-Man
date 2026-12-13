"""Çalıştırma raporları (atomik yazım)."""
from __future__ import annotations

import csv
import json
import os
import tempfile
from pathlib import Path

from .config import Settings
from .state import State, TaskScope


def _atomic_write_text(path: Path, text: str) -> None:
    """Önce geçici dosya, sonra atomik yer değiştirme.

    Kesinti/çökme anında eski rapor bozulmaz; yarım dosya kalmaz.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def _atomic_write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def write_reports(settings: Settings, state: State, summary: dict, *, scope: TaskScope) -> None:
    directory = Path(settings.report_dir)
    directory.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(directory / "summary.json",
                       json.dumps(summary, ensure_ascii=False, indent=2))

    tasks = state.all_tasks(scope=scope)
    task_fields = ["asset_id", "series_id", "interval", "start", "end", "status", "attempts", "next_retry_at", "error_kind", "last_error", "rows", "from_cache", "updated_at"]
    rows = [{key: row[key] for key in task_fields} for row in tasks]
    _atomic_write_csv(directory / "tasks.csv", task_fields, rows)
    _atomic_write_csv(directory / "errors.csv", task_fields,
                      [r for r in rows if r["status"] == "failed" or r["last_error"]])
    coverage_fields = ["asset_id", "series_id", "interval", "complete", "failed", "pending", "task_rows"]
    _atomic_write_csv(directory / "coverage.csv", coverage_fields,
                      [{key: row[key] for key in coverage_fields} for row in state.coverage(scope=scope)])

    counts = summary.get("task_counts", {})
    lines = [
        "# Replay-Man indirme raporu",
        "",
        f"- Durum: **{summary.get('status')}**",
        f"- Varlık: {summary.get('assets')}",
        f"- Bu çalıştırmadaki ağ isteği: {summary.get('network_requests')}",
        f"- Önbellekten gelen görev: {summary.get('cache_hits')}",
        f"- Seçili kapsamdaki görevler: {counts}",
        f"- Tüm veritabanındaki görevler: {summary.get('queue_task_counts', {})}",
        f"- Türetilen varlık: {summary.get('derived', {}).get('assets', 0)}",
        f"- Günlük karşılaştırma uyuşmazlığı: {summary.get('derived', {}).get('daily_mismatches', 0)}",
    ]
    if summary.get("stop_reason"):
        lines.append(f"- Not: {summary['stop_reason']}")
    lines += [
        "",
        "Dosyalar:",
        "- `tasks.csv`: seçili varlık/seri/periyot görevleri ve yeniden deneme zamanları",
        "- `errors.csv`: seçili kapsamdaki başarısız/hatalı görevler",
        "- `coverage.csv`: seçili kapsamdaki varlık/seri/periyot özeti; task_rows benzersiz CSV satır sayısı değildir",
        "",
        "Aynı komutu tekrar çalıştırmak tamamlanan görevleri atlar, bekleyen görevleri sürdürür.",
    ]
    _atomic_write_text(directory / "latest.md", "\n".join(lines) + "\n")
