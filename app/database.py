"""SQLite persistence layer for jobs, multi-ratio exports, and one-shot publish logs."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or settings.db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                topic TEXT NOT NULL,
                source_path TEXT NOT NULL,
                source_meta_json TEXT NOT NULL DEFAULT '{}',
                exports_json TEXT NOT NULL DEFAULT '{}',
                captions_json TEXT NOT NULL DEFAULT '{}',
                platforms_json TEXT NOT NULL DEFAULT '[]',
                scheduled_at TEXT NOT NULL DEFAULT '',
                approved INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'draft',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS publish_logs (
                id TEXT PRIMARY KEY,
                job_id TEXT NOT NULL,
                platform TEXT NOT NULL,
                connector TEXT NOT NULL,
                status TEXT NOT NULL,
                receipt_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(job_id) REFERENCES jobs(id)
            );
            """
        )


def _row_to_job(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "topic": row["topic"],
        "source_path": row["source_path"],
        "source_meta": json.loads(row["source_meta_json"] or "{}"),
        "exports": json.loads(row["exports_json"] or "{}"),
        "captions": json.loads(row["captions_json"] or "{}"),
        "platforms": json.loads(row["platforms_json"] or "[]"),
        "scheduled_at": row["scheduled_at"],
        "approved": bool(row["approved"]),
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_job(
    title: str,
    topic: str,
    source_path: str,
    source_meta: dict[str, Any],
    db_path: Path | None = None,
) -> dict[str, Any]:
    init_db(db_path)
    job_id = f"job-{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO jobs (id, title, topic, source_path, source_meta_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (job_id, title, topic, source_path, json.dumps(source_meta), now, now),
        )
    return get_job(job_id, db_path=db_path)  # type: ignore[return-value]


def get_job(job_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    init_db(db_path)
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return _row_to_job(row) if row else None


def list_jobs(db_path: Path | None = None) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
    return [_row_to_job(r) for r in rows]


def update_job(job_id: str, db_path: Path | None = None, **fields: Any) -> dict[str, Any] | None:
    col_map = {
        "title": "title",
        "topic": "topic",
        "exports": ("exports_json", json.dumps),
        "captions": ("captions_json", json.dumps),
        "platforms": ("platforms_json", json.dumps),
        "scheduled_at": "scheduled_at",
        "approved": ("approved", lambda v: 1 if v else 0),
        "status": "status",
    }
    sets: list[str] = ["updated_at = ?"]
    vals: list[Any] = [utc_now_iso()]
    for key, val in fields.items():
        if key not in col_map:
            continue
        spec = col_map[key]
        if isinstance(spec, tuple):
            sets.append(f"{spec[0]} = ?")
            vals.append(spec[1](val))
        else:
            sets.append(f"{spec} = ?")
            vals.append(val)
    vals.append(job_id)
    with get_conn(db_path) as conn:
        conn.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?", vals)
    return get_job(job_id, db_path=db_path)


def add_publish_log(
    job_id: str,
    platform: str,
    connector: str,
    status: str,
    receipt: dict[str, Any],
    db_path: Path | None = None,
) -> dict[str, Any]:
    init_db(db_path)
    log_id = f"log-{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO publish_logs (id, job_id, platform, connector, status, receipt_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (log_id, job_id, platform, connector, status, json.dumps(receipt, ensure_ascii=False), now),
        )
    return {
        "id": log_id,
        "job_id": job_id,
        "platform": platform,
        "connector": connector,
        "status": status,
        "receipt": receipt,
        "created_at": now,
    }


def list_publish_logs(job_id: str | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_conn(db_path) as conn:
        if job_id:
            rows = conn.execute(
                "SELECT * FROM publish_logs WHERE job_id = ? ORDER BY created_at DESC",
                (job_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM publish_logs ORDER BY created_at DESC LIMIT 100").fetchall()
    return [
        {
            "id": r["id"],
            "job_id": r["job_id"],
            "platform": r["platform"],
            "connector": r["connector"],
            "status": r["status"],
            "receipt": json.loads(r["receipt_json"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]
