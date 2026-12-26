from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Iterator, List, Optional

from app.config import DB_PATH
from app.schemas import DocumentDetail, DocumentSummary, StatusCounts


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                processing_status TEXT NOT NULL,
                overall_status TEXT NOT NULL,
                document_type TEXT NOT NULL,
                inference_mode TEXT NOT NULL,
                demo_mode INTEGER NOT NULL,
                model_id TEXT NOT NULL,
                sample_scenario TEXT,
                created_at TEXT NOT NULL,
                total_fields INTEGER NOT NULL,
                verified_fields INTEGER NOT NULL,
                needs_review_fields INTEGER NOT NULL,
                rejected_fields INTEGER NOT NULL,
                abstained_fields INTEGER NOT NULL,
                issues_count INTEGER NOT NULL,
                report_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def save_document(detail: DocumentDetail) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO documents (
                id, filename, file_type, file_size, processing_status,
                overall_status, document_type, inference_mode, demo_mode,
                model_id, sample_scenario, created_at, total_fields,
                verified_fields, needs_review_fields, rejected_fields,
                abstained_fields, issues_count, report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                detail.id,
                detail.filename,
                detail.file_type,
                detail.file_size,
                detail.processing_status,
                detail.overall_status,
                detail.document_type,
                detail.inference_mode,
                1 if detail.demo_mode else 0,
                detail.model_id,
                detail.sample_scenario,
                detail.created_at,
                detail.counts.total,
                detail.counts.verified,
                detail.counts.needs_review,
                detail.counts.rejected,
                detail.counts.abstained,
                detail.issues_count,
                detail.model_dump_json(),
            ),
        )
        conn.commit()


def _row_to_summary(row: sqlite3.Row) -> DocumentSummary:
    return DocumentSummary(
        id=row["id"],
        filename=row["filename"],
        file_type=row["file_type"],
        file_size=row["file_size"],
        processing_status=row["processing_status"],
        overall_status=row["overall_status"],
        document_type=row["document_type"],
        inference_mode=row["inference_mode"],
        demo_mode=bool(row["demo_mode"]),
        model_id=row["model_id"],
        created_at=row["created_at"],
        sample_scenario=row["sample_scenario"],
        issues_count=row["issues_count"],
        counts=StatusCounts(
            total=row["total_fields"],
            verified=row["verified_fields"],
            needs_review=row["needs_review_fields"],
            rejected=row["rejected_fields"],
            abstained=row["abstained_fields"],
        ),
    )


def list_documents(limit: int = 100) -> List[DocumentSummary]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_row_to_summary(r) for r in rows]


def get_document(doc_id: str) -> Optional[DocumentDetail]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT report_json FROM documents WHERE id = ?",
            (doc_id,),
        ).fetchone()
    if not row:
        return None
    return DocumentDetail.model_validate(json.loads(row["report_json"]))


def delete_document(doc_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()
        return cur.rowcount > 0


def get_dashboard_aggregates() -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS documents_processed,
                COALESCE(SUM(verified_fields), 0) AS fields_verified,
                COALESCE(SUM(issues_count), 0) AS issues_detected,
                COALESCE(SUM(abstained_fields), 0) AS abstentions
            FROM documents
            """
        ).fetchone()
    return {
        "documents_processed": int(row["documents_processed"]),
        "fields_verified": int(row["fields_verified"]),
        "issues_detected": int(row["issues_detected"]),
        "abstentions": int(row["abstentions"]),
    }
