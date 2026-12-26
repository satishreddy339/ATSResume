"""SQLite local storage layer (no external database required)."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from app.config import get_settings
from app.models.schemas import utc_now_iso

_LOCK = threading.RLock()


class LocalDatabase:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path
        self.init_schema()

    @property
    def db_path(self) -> Path:
        return self._db_path or get_settings().db_path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with _LOCK:
            conn = sqlite3.connect(str(self.db_path), timeout=30.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS resumes (
                    id TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    is_master INTEGER NOT NULL DEFAULT 1,
                    parent_resume_id TEXT,
                    target_role TEXT NOT NULL DEFAULT '',
                    source_text TEXT NOT NULL,
                    plain_text_preview TEXT NOT NULL,
                    structured_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS job_descriptions (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL DEFAULT '',
                    raw_text TEXT NOT NULL,
                    analysis_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    resume_id TEXT NOT NULL,
                    job_id TEXT,
                    overall_score REAL NOT NULL,
                    report_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS change_proposals (
                    id TEXT PRIMARY KEY,
                    resume_id TEXT NOT NULL,
                    version_id TEXT NOT NULL,
                    proposal_json TEXT NOT NULL,
                    approval_status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS exports (
                    id TEXT PRIMARY KEY,
                    resume_id TEXT NOT NULL,
                    template_id TEXT NOT NULL,
                    format_style TEXT NOT NULL,
                    docx_path TEXT,
                    pdf_path TEXT,
                    txt_path TEXT,
                    validation_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    # ---- Resumes ----
    def save_resume(self, doc: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO resumes (
                    id, label, is_master, parent_resume_id, target_role,
                    source_text, plain_text_preview, structured_json, metadata_json,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["id"],
                    doc["label"],
                    1 if doc.get("is_master", True) else 0,
                    doc.get("parent_resume_id"),
                    doc.get("target_role", ""),
                    doc["source_text"],
                    doc["plain_text_preview"],
                    json.dumps(doc["structured"]),
                    json.dumps(doc["metadata"]),
                    doc.get("created_at", utc_now_iso()),
                    doc.get("updated_at", utc_now_iso()),
                ),
            )

    def get_resume(self, resume_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
            return self._row_to_resume(row) if row else None

    def list_resumes(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM resumes ORDER BY updated_at DESC").fetchall()
            return [self._row_to_resume(r) for r in rows]

    def delete_resume(self, resume_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
            conn.execute("DELETE FROM change_proposals WHERE resume_id = ? OR version_id = ?", (resume_id, resume_id))
            return cur.rowcount > 0

    @staticmethod
    def _row_to_resume(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "label": row["label"],
            "is_master": bool(row["is_master"]),
            "parent_resume_id": row["parent_resume_id"],
            "target_role": row["target_role"],
            "source_text": row["source_text"],
            "plain_text_preview": row["plain_text_preview"],
            "structured": json.loads(row["structured_json"]),
            "metadata": json.loads(row["metadata_json"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # ---- Job Descriptions ----
    def save_job(self, jd: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO job_descriptions (id, title, company, raw_text, analysis_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    jd["id"],
                    jd.get("title", ""),
                    jd.get("company", ""),
                    jd["raw_text"],
                    json.dumps(jd),
                    jd.get("created_at", utc_now_iso()),
                ),
            )

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT analysis_json FROM job_descriptions WHERE id = ?", (job_id,)).fetchone()
            return json.loads(row["analysis_json"]) if row else None

    def list_jobs(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT analysis_json FROM job_descriptions ORDER BY created_at DESC").fetchall()
            return [json.loads(r["analysis_json"]) for r in rows]

    def delete_job(self, job_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM job_descriptions WHERE id = ?", (job_id,))
            return cur.rowcount > 0

    # ---- Analyses ----
    def save_analysis(self, report: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO analyses (id, resume_id, job_id, overall_score, report_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    report["id"],
                    report["resume_id"],
                    report.get("job_id"),
                    report["overall_score"],
                    json.dumps(report),
                    report.get("created_at", utc_now_iso()),
                ),
            )

    def get_analysis(self, analysis_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT report_json FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            return json.loads(row["report_json"]) if row else None

    def list_analyses(self, resume_id: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if resume_id:
                rows = conn.execute(
                    "SELECT report_json FROM analyses WHERE resume_id = ? ORDER BY created_at DESC",
                    (resume_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT report_json FROM analyses ORDER BY created_at DESC").fetchall()
            return [json.loads(r["report_json"]) for r in rows]

    # ---- Change Proposals ----
    def save_proposals(self, resume_id: str, version_id: str, proposals: list[dict[str, Any]]) -> None:
        with self.connect() as conn:
            now = utc_now_iso()
            for p in proposals:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO change_proposals (id, resume_id, version_id, proposal_json, approval_status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (p["id"], resume_id, version_id, json.dumps(p), p.get("approval_status", "pending"), now),
                )

    def list_proposals(self, version_id: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT proposal_json FROM change_proposals WHERE version_id = ? ORDER BY created_at ASC",
                (version_id,),
            ).fetchall()
            return [json.loads(r["proposal_json"]) for r in rows]

    def update_proposal_status(self, proposal_id: str, status: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT proposal_json FROM change_proposals WHERE id = ?", (proposal_id,)
            ).fetchone()
            if not row:
                return None
            data = json.loads(row["proposal_json"])
            data["approval_status"] = status
            conn.execute(
                "UPDATE change_proposals SET proposal_json = ?, approval_status = ? WHERE id = ?",
                (json.dumps(data), status, proposal_id),
            )
            return data

    # ---- Exports ----
    def save_export(
        self,
        export_id: str,
        resume_id: str,
        template_id: str,
        format_style: str,
        paths: dict[str, str | None],
        validation: dict[str, Any],
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO exports (
                    id, resume_id, template_id, format_style,
                    docx_path, pdf_path, txt_path, validation_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    export_id,
                    resume_id,
                    template_id,
                    format_style,
                    paths.get("docx"),
                    paths.get("pdf"),
                    paths.get("txt"),
                    json.dumps(validation),
                    validation.get("created_at", utc_now_iso()),
                ),
            )

    def get_export(self, export_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM exports WHERE id = ?", (export_id,)).fetchone()
            if not row:
                return None
            return {
                "id": row["id"],
                "resume_id": row["resume_id"],
                "template_id": row["template_id"],
                "format_style": row["format_style"],
                "docx_path": row["docx_path"],
                "pdf_path": row["pdf_path"],
                "txt_path": row["txt_path"],
                "validation": json.loads(row["validation_json"]),
                "created_at": row["created_at"],
            }

    def list_exports(self, resume_id: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if resume_id:
                rows = conn.execute(
                    "SELECT * FROM exports WHERE resume_id = ? ORDER BY created_at DESC",
                    (resume_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM exports ORDER BY created_at DESC").fetchall()
            return [
                {
                    "id": r["id"],
                    "resume_id": r["resume_id"],
                    "template_id": r["template_id"],
                    "format_style": r["format_style"],
                    "docx_path": r["docx_path"],
                    "pdf_path": r["pdf_path"],
                    "txt_path": r["txt_path"],
                    "validation": json.loads(r["validation_json"]),
                    "created_at": r["created_at"],
                }
                for r in rows
            ]

    # ---- Settings ----
    def set_setting(self, key: str, value: Any) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO app_settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                (key, json.dumps(value), utc_now_iso()),
            )

    def get_setting(self, key: str, default: Any = None) -> Any:
        with self.connect() as conn:
            row = conn.execute("SELECT value_json FROM app_settings WHERE key = ?", (key,)).fetchone()
            return json.loads(row["value_json"]) if row else default

    def counts(self) -> dict[str, int]:
        with self.connect() as conn:
            return {
                "resumes": conn.execute("SELECT COUNT(*) FROM resumes").fetchone()[0],
                "jobs": conn.execute("SELECT COUNT(*) FROM job_descriptions").fetchone()[0],
                "analyses": conn.execute("SELECT COUNT(*) FROM analyses").fetchone()[0],
                "exports": conn.execute("SELECT COUNT(*) FROM exports").fetchone()[0],
            }

    def wipe_all_data(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                DELETE FROM exports;
                DELETE FROM analyses;
                DELETE FROM change_proposals;
                DELETE FROM job_descriptions;
                DELETE FROM resumes;
                DELETE FROM app_settings;
                """
            )


_db_instance: LocalDatabase | None = None


def get_db() -> LocalDatabase:
    global _db_instance
    if _db_instance is None or _db_instance.db_path != get_settings().db_path:
        _db_instance = LocalDatabase()
    return _db_instance
