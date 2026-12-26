"""Build a clean, portable ZIP archive excluding virtualenvs, DB state, and caches."""

from __future__ import annotations

import zipfile
from pathlib import Path

from ..config import REPO_ROOT

EXCLUDE_DIRS = {".venv", "venv", "data", "exports", "uploads", "dist", "__pycache__", ".pytest_cache", ".git"}


def build_shareable_zip(out_zip: Path) -> Path:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(REPO_ROOT.rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(REPO_ROOT)
            if any(part in EXCLUDE_DIRS for part in rel.parts):
                continue
            if path.suffix.lower() in {".pyc", ".db", ".sqlite", ".log", ".zip"}:
                continue
            arcname = f"{REPO_ROOT.name}/{rel.as_posix()}"
            zf.write(path, arcname)
    return out_zip
