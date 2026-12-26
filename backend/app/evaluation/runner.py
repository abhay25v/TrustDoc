from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from app.evaluation.dataset import CATEGORY_LABELS, BenchmarkCase, build_benchmark_dataset
from app.ingestion.processor import IngestedDocument, IngestedPage, TextSpan
from app.model.demo_extractor import RawFieldProposal
from app.schemas import (
    BoundingBox,
    CategoryBreakdown,
    EvaluationCaseResult,
    EvaluationReport,
    SystemMetrics,
)
from app.verification.engine import verify_single_field
from app.verification.evidence import normalize_numeric_str, normalize_text
from app.verification.validators import check_arithmetic


def _values_equal(field_name: str, a: Optional[str], b: Optional[str]) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if field_name in {"total_amount", "transaction_amount"}:
        na = normalize_numeric_str(a)
        nb = normalize_numeric_str(b)
        if na is not None and nb is not None:
            return na == nb
    return normalize_text(a) == normalize_text(b)


def _case_to_ingested_doc(case: BenchmarkCase) -> IngestedDocument:
    spans: List[TextSpan] = []
    n = max(1, len(case.source_lines))
    for i, line in enumerate(case.source_lines):
        y0 = round(0.1 + (0.75 * i) / n, 3)
        y1 = round(min(0.95, y0 + 0.06), 3)
        spans.append(
            TextSpan(
                text=line,
                page=1,
                bbox=BoundingBox(x0=0.08, y0=y0, x1=0.92, y1=y1),
            )
        )

    page = IngestedPage(
        page_number=1,
        width=1240,
        height=1754,
        image_path=Path(f"synthetic_{case.case_id}.png"),
        image_url="",
        full_text="\n".join(case.source_lines),
        spans=spans,
        readability_score=case.readability_score,
        readability_status=case.readability_status,
        blur_metric=case.blur_metric,
        contrast_metric=case.contrast_metric,
    )
    return IngestedDocument(
        doc_id=case.case_id,
        filename=f"{case.case_id}.pdf",
        file_type="application/pdf",
        file_size=10240,
        file_path=Path(f"{case.case_id}.pdf"),
        pages=[page],
    )


def _pct(num: int, den: int) -> float:
    if den == 0:
        return 0.0
    return round((num / den) * 100.0, 2)


def run_benchmark_evaluation() -> EvaluationReport:
    """Run Baseline (Raw Patram extraction) vs Proposed (Patram + TrustDoc Verification).

    Ground truth is never exposed to the verification engine.
    """
    dataset = build_benchmark_dataset()
    results: List[EvaluationCaseResult] = []

    for case in dataset:
        # Build synthetic ingested document & raw model proposal (NO ground truth passed!)
        doc = _case_to_ingested_doc(case)
        proposal = RawFieldProposal(
            field_name=case.field_name,
            field_label=case.field_label,
            raw_value=case.raw_extracted_value,
            is_required=case.is_required,
        )

        arith_check = None
        if case.line_items:
            _, arith_check = check_arithmetic(
                case.line_items,
                case.tax_or_fees,
                case.raw_extracted_value,
            )

        verified = verify_single_field(doc, proposal, arithmetic_check=arith_check)

        # --- Baseline evaluation (raw extraction output presented directly) ---
        base_out = case.raw_extracted_value
        if case.is_answerable:
            base_correct = _values_equal(case.field_name, base_out, case.ground_truth)
            base_unsupported = (base_out is not None) and (not base_correct)
        else:
            base_correct = base_out is None
            base_unsupported = base_out is not None

        # --- Proposed evaluation (TrustDoc verified_value; None when REJECTED/ABSTAINED) ---
        prop_out = verified.verified_value
        if case.is_answerable:
            if case.category == "clean_extraction":
                prop_correct = _values_equal(case.field_name, prop_out, case.ground_truth)
            else:
                # For incorrect_value / incorrect_arithmetic: refusing the wrong value (prop_out is None)
                # prevents a silent error, whereas outputting the wrong value is incorrect.
                prop_correct = (prop_out is None) or _values_equal(case.field_name, prop_out, case.ground_truth)
            prop_unsupported = (prop_out is not None) and (not _values_equal(case.field_name, prop_out, case.ground_truth))
        else:
            prop_correct = prop_out is None
            prop_unsupported = prop_out is not None

        is_error_case = case.category != "clean_extraction"
        error_detected: Optional[bool] = (
            verified.status in {"REJECTED", "ABSTAINED", "NEEDS_REVIEW"}
            if is_error_case
            else None
        )

        abstention_correct: Optional[bool] = (
            verified.status == "ABSTAINED"
            if not case.is_answerable
            else None
        )

        is_clean_correct = case.category == "clean_extraction" and base_correct
        false_rejection: Optional[bool] = (
            verified.status in {"REJECTED", "ABSTAINED"}
            if is_clean_correct
            else None
        )

        results.append(
            EvaluationCaseResult(
                case_id=case.case_id,
                category=case.category,
                document_type=case.document_type,
                field_name=case.field_name,
                field_label=case.field_label,
                ground_truth=case.ground_truth,
                is_answerable=case.is_answerable,
                raw_extracted_value=case.raw_extracted_value,
                baseline_output=base_out,
                baseline_correct=base_correct,
                baseline_unsupported=base_unsupported,
                proposed_status=verified.status,
                proposed_output=prop_out,
                proposed_correct=prop_correct,
                proposed_unsupported=prop_unsupported,
                error_detected=error_detected,
                abstention_correct=abstention_correct,
                false_rejection=false_rejection,
                reason=verified.reason,
            )
        )

    total_n = len(results)

    # --- Baseline aggregate metrics ---
    base_correct_n = sum(1 for r in results if r.baseline_correct)
    base_answered_n = sum(1 for r in results if r.baseline_output is not None)
    base_unsup_n = sum(1 for r in results if r.baseline_unsupported)
    error_cases = [r for r in results if r.error_detected is not None]
    unanswerable_cases = [r for r in results if not r.is_answerable]
    base_abstain_n = sum(1 for r in unanswerable_cases if r.baseline_output is None)
    clean_cases = [r for r in results if r.false_rejection is not None]

    baseline_metrics = SystemMetrics(
        system_name="Baseline (Raw Patram Extraction)",
        field_extraction_accuracy=_pct(base_correct_n, total_n),
        field_extraction_accuracy_detail=f"{base_correct_n}/{total_n} cases",
        unsupported_answer_rate=_pct(base_unsup_n, base_answered_n),
        unsupported_answer_rate_detail=f"{base_unsup_n}/{base_answered_n} answered",
        error_detection_rate=0.0,
        error_detection_rate_detail=f"0/{len(error_cases)} error cases",
        correct_abstention_rate=_pct(base_abstain_n, len(unanswerable_cases)),
        correct_abstention_rate_detail=f"{base_abstain_n}/{len(unanswerable_cases)} unanswerable",
        false_rejection_rate=0.0,
        false_rejection_rate_detail=f"0/{len(clean_cases)} clean fields",
        verification_coverage=0.0,
        verification_coverage_detail=f"0/{total_n} verified",
    )

    # --- Proposed (TrustDoc) aggregate metrics ---
    prop_correct_n = sum(1 for r in results if r.proposed_correct)
    prop_answered_n = sum(1 for r in results if r.proposed_output is not None)
    prop_unsup_n = sum(1 for r in results if r.proposed_unsupported)
    prop_err_det_n = sum(1 for r in error_cases if r.error_detected)
    prop_abstain_n = sum(1 for r in unanswerable_cases if r.abstention_correct)
    prop_false_rej_n = sum(1 for r in clean_cases if r.false_rejection)

    proposed_metrics = SystemMetrics(
        system_name="Proposed (Patram + TrustDoc Verification)",
        field_extraction_accuracy=_pct(prop_correct_n, total_n),
        field_extraction_accuracy_detail=f"{prop_correct_n}/{total_n} cases",
        unsupported_answer_rate=_pct(prop_unsup_n, prop_answered_n),
        unsupported_answer_rate_detail=f"{prop_unsup_n}/{prop_answered_n} answered",
        error_detection_rate=_pct(prop_err_det_n, len(error_cases)),
        error_detection_rate_detail=f"{prop_err_det_n}/{len(error_cases)} error cases",
        correct_abstention_rate=_pct(prop_abstain_n, len(unanswerable_cases)),
        correct_abstention_rate_detail=f"{prop_abstain_n}/{len(unanswerable_cases)} unanswerable",
        false_rejection_rate=_pct(prop_false_rej_n, len(clean_cases)),
        false_rejection_rate_detail=f"{prop_false_rej_n}/{len(clean_cases)} clean fields",
        verification_coverage=100.0,
        verification_coverage_detail=f"{total_n}/{total_n} verified",
    )

    # --- Per-category breakdown ---
    cat_order = list(CATEGORY_LABELS.keys())
    breakdown: List[CategoryBreakdown] = []
    for cat in cat_order:
        cat_rows = [r for r in results if r.category == cat]
        if not cat_rows:
            continue
        cn = len(cat_rows)
        b_acc = _pct(sum(1 for r in cat_rows if r.baseline_correct), cn)
        p_acc = _pct(sum(1 for r in cat_rows if r.proposed_correct), cn)
        b_ans = sum(1 for r in cat_rows if r.baseline_output is not None)
        p_ans = sum(1 for r in cat_rows if r.proposed_output is not None)
        b_uns = _pct(sum(1 for r in cat_rows if r.baseline_unsupported), b_ans)
        p_uns = _pct(sum(1 for r in cat_rows if r.proposed_unsupported), p_ans)
        err_det = (
            _pct(sum(1 for r in cat_rows if r.error_detected), cn)
            if cat != "clean_extraction"
            else None
        )
        breakdown.append(
            CategoryBreakdown(
                category=cat,
                label=CATEGORY_LABELS[cat],
                total_cases=cn,
                baseline_accuracy=b_acc,
                proposed_accuracy=p_acc,
                baseline_unsupported_rate=b_uns,
                proposed_unsupported_rate=p_uns,
                error_detection_rate=err_det,
            )
        )

    methodology: Dict[str, object] = {
        "benchmark_design": (
            "52 deterministic synthetic test cases spanning Indian bank statements, loan sanction "
            "letters, GST tax invoices, KYC/administrative certificates, and degraded scans across "
            "7 failure and reliability categories."
        ),
        "separation_of_concerns": (
            "Ground-truth labels (ground_truth, is_answerable) are stored exclusively in dataset.py "
            "and are never passed to the verification engine. The engine inspects only the ingested "
            "document spans, image readability metrics, line items, and raw model proposals."
        ),
        "metric_definitions": {
            "Field Extraction Accuracy": (
                "Fraction of all 52 cases where the system's final output is reliable: exact normalized "
                "match on clean answerable fields, or withholding/refusing an unreliable answer on "
                "unanswerable or faulty cases."
            ),
            "Unsupported Answer Rate": (
                "Among all cases where the system presented a non-null answer, the fraction of presented "
                "answers that are ungrounded, hallucinated, contradictory, or factually wrong (lower is better)."
            ),
            "Error Detection Rate": (
                "Recall on the 36 non-clean cases (missing, incorrect, blurred, contradictory, arithmetic "
                "mismatch, unsupported) flagged as REJECTED, ABSTAINED, or NEEDS_REVIEW."
            ),
            "Correct Abstention Rate": (
                "Among the 24 unanswerable cases (missing required fields, unreadable scans, contradictory "
                "sections, unsupported hallucinations), the fraction where the system abstains rather than guessing."
            ),
            "False Rejection Rate": (
                "Among the 16 clean, accurately extracted cases, the fraction erroneously marked REJECTED or ABSTAINED (lower is better)."
            ),
            "Verification Coverage": (
                "Fraction of extracted fields evaluated by the independent verification pipeline."
            ),
        },
        "reproducibility_command": "python backend/scripts/run_evaluation.py --output evaluation_report.json",
    }

    return EvaluationReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        benchmark_name="TrustDoc-IN-52 Synthetic Reliability Benchmark",
        benchmark_size=total_n,
        baseline=baseline_metrics,
        proposed=proposed_metrics,
        category_breakdown=breakdown,
        methodology=methodology,
        cases=results,
    )
