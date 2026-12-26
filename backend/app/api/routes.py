from __future__ import annotations

import csv
import io
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse

from app.config import UPLOADS_DIR
from app.database import (
    delete_document,
    get_dashboard_aggregates,
    get_document,
    list_documents,
    save_document,
)
from app.evaluation.runner import run_benchmark_evaluation
from app.ingestion.processor import ingest_document
from app.model.patram_adapter import patram_adapter
from app.samples.generator import SCENARIOS, ensure_sample_file
from app.schemas import (
    DashboardOverview,
    DocumentDetail,
    DocumentSummary,
    EvaluationReport,
    InferenceStatus,
    SampleScenarioInfo,
)
from app.verification.engine import verify_document

router = APIRouter(prefix="/api", tags=["trustdoc"])

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}


def process_and_store_document(
    file_path: Path,
    filename: str,
    file_type: str,
    sample_scenario: Optional[str] = None,
) -> DocumentDetail:
    doc_id = uuid.uuid4().hex[:12]
    dest_path = UPLOADS_DIR / f"{doc_id}_{filename}"
    shutil.copy2(file_path, dest_path)

    ingested = ingest_document(
        doc_id=doc_id,
        file_path=dest_path,
        filename=filename,
        file_type=file_type,
    )
    extraction = patram_adapter.extract(ingested, scenario_hint=sample_scenario)
    verified_fields, arith_summary, counts, overall_status, verification_summary = verify_document(
        ingested, extraction
    )

    issues_count = counts.needs_review + counts.rejected + counts.abstained
    detail = DocumentDetail(
        id=doc_id,
        filename=filename,
        file_type=file_type,
        file_size=ingested.file_size,
        processing_status="COMPLETED",
        overall_status=overall_status,
        document_type=extraction.document_type,
        inference_mode=extraction.inference_mode,  # type: ignore[arg-type]
        demo_mode=extraction.demo_mode,
        model_id=extraction.model_id,
        inference_notice=extraction.inference_notice,
        created_at=datetime.now(timezone.utc).isoformat(),
        counts=counts,
        issues_count=issues_count,
        sample_scenario=sample_scenario,
        pages=[p.to_artifact() for p in ingested.pages],
        fields=verified_fields,
        line_items=extraction.line_items,
        arithmetic_summary=arith_summary,
        verification_summary=verification_summary,
        raw_text_preview=ingested.full_text[:2500],
    )
    save_document(detail)
    return detail


@router.get("/health")
def health_check() -> dict:
    status: InferenceStatus = patram_adapter.get_status()
    return {
        "status": "ok",
        "service": "TrustDoc AI",
        "inference": status.model_dump(),
    }


@router.get("/dashboard", response_model=DashboardOverview)
def get_dashboard() -> DashboardOverview:
    agg = get_dashboard_aggregates()
    recent = list_documents(limit=15)
    return DashboardOverview(
        documents_processed=agg["documents_processed"],
        fields_verified=agg["fields_verified"],
        issues_detected=agg["issues_detected"],
        abstentions=agg["abstentions"],
        recent_documents=recent,
        inference_status=patram_adapter.get_status(),
    )


@router.get("/documents", response_model=List[DocumentSummary])
def get_documents() -> List[DocumentSummary]:
    return list_documents(limit=100)


@router.post("/documents/upload", response_model=DocumentDetail)
async def upload_document(file: UploadFile = File(...)) -> DocumentDetail:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, JPG, JPEG, PNG.",
        )

    tmp_path = UPLOADS_DIR / f"tmp_{uuid.uuid4().hex}{ext}"
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        tmp_path.write_bytes(content)
        mime = file.content_type or ("application/pdf" if ext == ".pdf" else f"image/{ext.lstrip('.')}")
        return process_and_store_document(
            file_path=tmp_path,
            filename=Path(file.filename).name,
            file_type=mime,
            sample_scenario=None,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Document processing failed: {exc}") from exc
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


@router.get("/documents/{doc_id}", response_model=DocumentDetail)
def get_document_detail(doc_id: str) -> DocumentDetail:
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.get("/documents/{doc_id}/report")
def export_document_report(doc_id: str) -> JSONResponse:
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return JSONResponse(
        content=doc.model_dump(),
        headers={
            "Content-Disposition": f'attachment; filename="trustdoc_report_{doc_id}.json"'
        },
    )


@router.delete("/documents/{doc_id}")
def remove_document(doc_id: str) -> dict:
    deleted = delete_document(doc_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"deleted": True, "id": doc_id}


@router.get("/samples", response_model=List[SampleScenarioInfo])
def list_samples() -> List[SampleScenarioInfo]:
    return SCENARIOS


@router.post("/samples/{scenario_id}/run", response_model=DocumentDetail)
def run_sample_scenario(scenario_id: str) -> DocumentDetail:
    try:
        sample_path, mime, info = ensure_sample_file(scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return process_and_store_document(
        file_path=sample_path,
        filename=info.filename,
        file_type=mime,
        sample_scenario=scenario_id,
    )


@router.get("/evaluations", response_model=EvaluationReport)
def get_evaluations() -> EvaluationReport:
    return run_benchmark_evaluation()


@router.get("/evaluations/export")
def export_evaluations(format: str = Query("json", pattern="^(json|csv)$")):
    report = run_benchmark_evaluation()
    if format == "json":
        return JSONResponse(
            content=report.model_dump(),
            headers={
                "Content-Disposition": 'attachment; filename="trustdoc_evaluation_report.json"'
            },
        )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "case_id",
            "category",
            "document_type",
            "field_name",
            "ground_truth",
            "is_answerable",
            "raw_extracted_value",
            "baseline_correct",
            "baseline_unsupported",
            "proposed_status",
            "proposed_output",
            "proposed_correct",
            "proposed_unsupported",
            "error_detected",
            "abstention_correct",
            "false_rejection",
            "reason",
        ]
    )
    for c in report.cases:
        writer.writerow(
            [
                c.case_id,
                c.category,
                c.document_type,
                c.field_name,
                c.ground_truth or "",
                c.is_answerable,
                c.raw_extracted_value or "",
                c.baseline_correct,
                c.baseline_unsupported,
                c.proposed_status,
                c.proposed_output or "",
                c.proposed_correct,
                c.proposed_unsupported,
                "" if c.error_detected is None else c.error_detected,
                "" if c.abstention_correct is None else c.abstention_correct,
                "" if c.false_rejection is None else c.false_rejection,
                c.reason,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="trustdoc_evaluation_cases.csv"'
        },
    )
