"""Çalıştırma kaydı ve eski sonuçların değişmediğini kanıtlama yardımcıları.

İki amaç:

1. Her yeni çalıştırma için `run.json` üretmek: hangi kod sürümü, hangi veri sürümü,
   hangi kapsam, hangi parametreler, hangi çıktılar ve her çıktının SHA-256'sı.
2. `research/catalog/baseline_manifest.sha256` ile eski dosyaların **değişmediğini**
   doğrulamak.

Bilinmeyen bilgi uydurulmaz: git yoksa, veri indeksi yoksa veya dosya listede
bulunmazsa alan `unknown` kalır.
"""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

UNKNOWN = "unknown"


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def code_version(repo_root: str | Path = ".") -> dict:
    """Git commit + kirli ağaç bilgisi. Bulunamazsa `unknown`."""
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root,
                                capture_output=True, text=True, check=True).stdout.strip()
        status = subprocess.run(["git", "status", "--porcelain"], cwd=repo_root,
                                capture_output=True, text=True, check=True).stdout
        dirty = bool(status.strip())
        return {"commit": commit, "dirty": dirty,
                "label": f"{commit[:12]}{'-dirty' if dirty else ''}"}
    except Exception:
        return {"commit": UNKNOWN, "dirty": None, "label": UNKNOWN}


def data_version(data_root: str | Path = "data/ohlcv") -> dict:
    """Veri sürümü: `index.csv` varsa onun SHA-256'sı, yoksa `unknown`."""
    index = Path(data_root) / "index.csv"
    if not index.exists():
        return {"index_sha256": UNKNOWN, "label": UNKNOWN,
                "reason": f"veri indeksi bulunamadı: {index}"}
    return {"index_sha256": sha256_file(index), "label": f"dv-{sha256_file(index)[:12]}",
            "index_path": index.as_posix()}


@dataclass
class RunRecord:
    study_id: str
    output_dir: Path
    scope: dict = field(default_factory=dict)
    params: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    links: dict = field(default_factory=dict)
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: str | None = None
    status: str = "running"
    error: str | None = None
    code: dict = field(default_factory=dict)
    data: dict = field(default_factory=dict)
    outputs: list[dict] = field(default_factory=list)

    def finish(self, status: str = "completed", error: str | None = None) -> dict:
        self.status = status
        self.error = error
        self.finished_at = datetime.now(timezone.utc).isoformat()
        self.outputs = collect_outputs(self.output_dir)
        payload = self.to_dict()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "run.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return payload

    def to_dict(self) -> dict:
        return {
            "schema_version": 1,
            "study_id": self.study_id,
            "status": self.status,
            "error": self.error,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "code": self.code or code_version(),
            "data": self.data or data_version(),
            "scope": self.scope,
            "params": self.params,
            "environment": {
                "python": sys.version.split()[0],
                "platform": platform.platform(),
            },
            "warnings": self.warnings,
            "notes": self.notes,
            "links": self.links,
            "outputs": self.outputs,
        }


def collect_outputs(output_dir: Path) -> list[dict]:
    """Çıktı dizinindeki dosyaları (run.json hariç) boyut + hash ile listeler."""
    records = []
    for path in sorted(Path(output_dir).rglob("*")):
        if not path.is_file() or path.name == "run.json":
            continue
        records.append({
            "path": path.relative_to(output_dir).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        })
    return records


def load_baseline_manifest(path: str | Path) -> dict[str, str]:
    """`<sha256>  <path>` satırlarından oluşan manifesti sözlüğe çevirir."""
    manifest: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, _, file_path = line.partition("  ")
        manifest[file_path.strip()] = digest.strip()
    return manifest


def verify_baseline(manifest_path: str | Path, root: str | Path = ".") -> dict:
    """Manifestteki dosyaların hâlâ aynı olduğunu doğrular.

    Dönüş: {"checked": n, "changed": [...], "missing": [...], "extra_tracked": [...]}
    `extra_tracked` yalnız bilgi amaçlıdır: yeni eklenen dosyalar ihlal değildir.
    """
    manifest = load_baseline_manifest(manifest_path)
    root = Path(root)
    changed, missing = [], []
    for rel, expected in manifest.items():
        path = root / rel
        if not path.exists():
            missing.append(rel)
            continue
        if sha256_file(path) != expected:
            changed.append(rel)
    return {"checked": len(manifest), "changed": changed, "missing": missing}
