from __future__ import annotations

from typing import List, Optional, Tuple

from app.ingestion.processor import IngestedDocument
from app.model.demo_extractor import RawExtractionResult, RawFieldProposal
from app.schemas import (
    ArithmeticSummary,
    CheckResult,
    DocumentStatus,
    EvidenceRef,
    ExtractedField,
    StatusCounts,
    VerificationStatus,
)
from app.verification.evidence import find_evidence
from app.verification.validators import (
    check_arithmetic,
    check_completeness,
    check_consistency,
    check_format,
    check_readability,
)


def verify_single_field(
    doc: IngestedDocument,
    proposal: RawFieldProposal,
    arithmetic_check: Optional[CheckResult] = None,
) -> ExtractedField:
    """Run independent deterministic checks A-G on a single extracted field."""
    checks: List[CheckResult] = []

    # B. Completeness
    comp_check = check_completeness(proposal.field_label, proposal.raw_value, proposal.is_required)
    checks.append(comp_check)

    # A. Evidence matching
    evidence: Optional[EvidenceRef] = find_evidence(doc, proposal.field_name, proposal.raw_value)
    has_text_layer = len(doc.full_text.strip()) >= 20

    if proposal.raw_value and proposal.raw_value.strip():
        if evidence is not None and evidence.match_type in {"exact", "normalized"}:
            ev_check = CheckResult(
                check_name="evidence",
                passed=True,
                severity="info",
                message=f"Supported by {evidence.match_type} match on page {evidence.page} (score {evidence.match_score:.2f}).",
            )
        elif evidence is not None and evidence.match_type == "fuzzy":
            ev_check = CheckResult(
                check_name="evidence",
                passed=False,
                severity="warning",
                message=f"Only partial/fuzzy match on page {evidence.page} (similarity {evidence.match_score:.2f}); manual review needed.",
            )
        else:
            ev_check = CheckResult(
                check_name="evidence",
                passed=False,
                severity="error",
                message=(
                    "No supporting evidence found in source document text."
                    if has_text_layer
                    else "Document has no verifiable text layer to substantiate the extracted value."
                ),
            )
        checks.append(ev_check)

    # F. Readability
    target_page = evidence.page if evidence else (proposal.proposed_page or 1)
    read_check = check_readability(doc, target_page=target_page)
    checks.append(read_check)

    # D. Format validation
    fmt_check = check_format(proposal.field_name, proposal.raw_value)
    checks.append(fmt_check)

    # C. Consistency across sections
    cons_check, secondary_evidence = check_consistency(doc, proposal.field_name, proposal.raw_value)
    checks.append(cons_check)

    # E. Arithmetic (applied to total_amount)
    if arithmetic_check is not None and proposal.field_name == "total_amount":
        checks.append(arithmetic_check)

    # G. Final decision & abstention logic
    status: VerificationStatus
    verified_value: Optional[str]
    reason: str

    # 1. Missing required field -> ABSTAINED
    if not comp_check.passed:
        status = "ABSTAINED"
        verified_value = None
        reason = f"Abstained: {comp_check.message} TrustDoc refuses to fabricate missing values."
    # 2. Unreadable source page -> ABSTAINED
    elif not read_check.passed and read_check.severity == "error":
        status = "ABSTAINED"
        verified_value = None
        reason = f"Abstained: {read_check.message} Unreliable extraction suppressed."
    # 3. Cross-section contradiction -> ABSTAINED (conflicting evidence in source document)
    elif not cons_check.passed:
        status = "ABSTAINED"
        verified_value = None
        reason = f"Abstained due to source contradiction: {cons_check.message}"
    # 4. Arithmetic failure -> REJECTED
    elif arithmetic_check is not None and proposal.field_name == "total_amount" and not arithmetic_check.passed:
        status = "REJECTED"
        verified_value = None
        reason = f"Rejected: {arithmetic_check.message}"
    # 5. Definitive format validation error -> REJECTED
    elif not fmt_check.passed and fmt_check.severity == "error":
        status = "REJECTED"
        verified_value = None
        reason = f"Rejected: {fmt_check.message}"
    # 6. Missing supporting evidence
    elif evidence is None:
        if has_text_layer:
            status = "REJECTED"
            verified_value = None
            reason = (
                f"Rejected: extracted value '{proposal.raw_value}' is not supported by any span "
                "in the readable source document (possible hallucination or extraction error)."
            )
        else:
            status = "ABSTAINED"
            verified_value = None
            reason = (
                "Abstained: insufficient verifiable text evidence in the uploaded image to confirm "
                "this field reliably."
            )
    # 7. Partial/fuzzy evidence, degraded readability, or format warning -> NEEDS_REVIEW
    elif (
        evidence.match_type == "fuzzy"
        or (not read_check.passed and read_check.severity == "warning")
        or (not fmt_check.passed and fmt_check.severity == "warning")
    ):
        warnings = [c.message for c in checks if not c.passed]
        status = "NEEDS_REVIEW"
        verified_value = proposal.raw_value
        reason = "Needs review: " + " ".join(warnings)
    # 8. All checks passed -> VERIFIED
    else:
        status = "VERIFIED"
        verified_value = proposal.raw_value
        reason = (
            f"Verified against page {evidence.page} ({evidence.match_type} match) "
            "and passed format, consistency, and readability checks."
        )
        if arithmetic_check is not None and proposal.field_name == "total_amount" and arithmetic_check.passed:
            reason = f"Verified against page {evidence.page} and confirmed by line-item arithmetic recalculation."

    return ExtractedField(
        field_name=proposal.field_name,
        field_label=proposal.field_label,
        raw_value=proposal.raw_value,
        verified_value=verified_value,
        status=status,
        reason=reason,
        evidence=evidence,
        secondary_evidence=secondary_evidence,
        checks=checks,
        confidence=proposal.confidence,
        is_required=proposal.is_required,
    )


def verify_document(
    doc: IngestedDocument,
    extraction: RawExtractionResult,
) -> Tuple[List[ExtractedField], ArithmeticSummary, StatusCounts, DocumentStatus, str]:
    """Verify all extracted fields for a document and compute aggregate reliability status."""
    extracted_total_str: Optional[str] = None
    for p in extraction.fields:
        if p.field_name == "total_amount":
            extracted_total_str = p.raw_value
            break

    arith_summary, arith_check = check_arithmetic(
        extraction.line_items,
        extraction.tax_or_fees,
        extracted_total_str,
    )

    verified_fields: List[ExtractedField] = [
        verify_single_field(doc, proposal, arithmetic_check=arith_check)
        for proposal in extraction.fields
    ]

    counts = StatusCounts(
        total=len(verified_fields),
        verified=sum(1 for f in verified_fields if f.status == "VERIFIED"),
        needs_review=sum(1 for f in verified_fields if f.status == "NEEDS_REVIEW"),
        rejected=sum(1 for f in verified_fields if f.status == "REJECTED"),
        abstained=sum(1 for f in verified_fields if f.status == "ABSTAINED"),
    )

    if counts.rejected > 0:
        overall: DocumentStatus = "REJECTED"
    elif counts.abstained > 0:
        overall = "ABSTAINED"
    elif counts.needs_review > 0:
        overall = "NEEDS_REVIEW"
    else:
        overall = "VERIFIED"

    issues = counts.needs_review + counts.rejected + counts.abstained
    if issues == 0:
        summary = f"All {counts.verified} extracted fields passed independent source verification."
    else:
        parts = []
        if counts.rejected:
            parts.append(f"{counts.rejected} rejected")
        if counts.abstained:
            parts.append(f"{counts.abstained} abstained")
        if counts.needs_review:
            parts.append(f"{counts.needs_review} needing review")
        summary = (
            f"{counts.verified}/{counts.total} fields verified; "
            f"TrustDoc flagged {', '.join(parts)} to prevent silent errors."
        )

    return verified_fields, arith_summary, counts, overall, summary
