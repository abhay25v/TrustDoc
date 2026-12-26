from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional, Tuple

from app.ingestion.processor import IngestedDocument
from app.schemas import ArithmeticSummary, CheckResult, EvidenceRef, LineItem
from app.verification.evidence import (
    find_all_field_occurrences,
    normalize_numeric_str,
    normalize_text,
)


def parse_currency(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    cleaned = re.sub(r"[^0-9.\-]", "", value.replace(",", ""))
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def check_completeness(field_label: str, raw_value: Optional[str], is_required: bool) -> CheckResult:
    """B. Completeness verification."""
    if raw_value is None or not raw_value.strip():
        if is_required:
            return CheckResult(
                check_name="completeness",
                passed=False,
                severity="error",
                message=f"Required field '{field_label}' is missing or empty in the document.",
            )
        return CheckResult(
            check_name="completeness",
            passed=True,
            severity="info",
            message=f"Optional field '{field_label}' not present.",
        )
    return CheckResult(
        check_name="completeness",
        passed=True,
        severity="info",
        message=f"Value present for '{field_label}'.",
    )


def check_format(field_name: str, raw_value: Optional[str]) -> CheckResult:
    """D. Deterministic format validation for dates, IDs, account numbers, IFSC, and amounts."""
    if raw_value is None or not raw_value.strip():
        return CheckResult(
            check_name="format_validation",
            passed=True,
            severity="info",
            message="Format check skipped because value is absent.",
        )

    val = raw_value.strip()

    if field_name == "issue_date":
        date_formats = [
            "%d/%m/%Y",
            "%d-%m-%Y",
            "%Y-%m-%d",
            "%d.%m.%Y",
            "%d %b %Y",
            "%d %B %Y",
            "%d-%b-%Y",
        ]
        for fmt in date_formats:
            try:
                parsed = datetime.strptime(val, fmt)
                if 1990 <= parsed.year <= 2035:
                    return CheckResult(
                        check_name="format_validation",
                        passed=True,
                        severity="info",
                        message=f"Valid calendar date ({parsed.strftime('%Y-%m-%d')}).",
                    )
                return CheckResult(
                    check_name="format_validation",
                    passed=False,
                    severity="error",
                    message=f"Date year {parsed.year} is out of valid range (1990-2035).",
                )
            except ValueError:
                continue
        return CheckResult(
            check_name="format_validation",
            passed=False,
            severity="error",
            message=f"Invalid or non-existent calendar date format: '{val}'.",
        )

    if field_name == "account_number":
        digits_only = re.sub(r"[\s\-]", "", val)
        if not digits_only.isdigit():
            return CheckResult(
                check_name="format_validation",
                passed=False,
                severity="error",
                message=f"Account number '{val}' contains non-numeric characters.",
            )
        if not (9 <= len(digits_only) <= 18):
            return CheckResult(
                check_name="format_validation",
                passed=False,
                severity="error",
                message=f"Account number length ({len(digits_only)}) is outside standard Indian bank range (9-18 digits).",
            )
        return CheckResult(
            check_name="format_validation",
            passed=True,
            severity="info",
            message=f"Valid {len(digits_only)}-digit Indian bank account number format.",
        )

    if field_name == "ifsc_code":
        upper = val.upper().replace(" ", "")
        if re.match(r"^[A-Z]{4}0[A-Z0-9]{6}$", upper):
            return CheckResult(
                check_name="format_validation",
                passed=True,
                severity="info",
                message=f"Valid RBI IFSC format ({upper}).",
            )
        return CheckResult(
            check_name="format_validation",
            passed=False,
            severity="error",
            message=f"Invalid IFSC code '{val}'. Expected 11-char pattern [A-Z]{{4}}0[A-Z0-9]{{6}}.",
        )

    if field_name == "document_id":
        if re.match(r"^[A-Za-z0-9\-\/]{5,32}$", val) and re.search(r"[0-9]", val):
            return CheckResult(
                check_name="format_validation",
                passed=True,
                severity="info",
                message="Valid structured document identifier.",
            )
        return CheckResult(
            check_name="format_validation",
            passed=False,
            severity="error",
            message=f"Document ID '{val}' does not match expected alphanumeric identifier format.",
        )

    if field_name in {"transaction_amount", "total_amount"}:
        amt = parse_currency(val)
        if amt is None:
            return CheckResult(
                check_name="format_validation",
                passed=False,
                severity="error",
                message=f"Amount '{val}' could not be parsed as a valid number.",
            )
        if amt < 0:
            return CheckResult(
                check_name="format_validation",
                passed=False,
                severity="error",
                message=f"Amount '{val}' is negative.",
            )
        return CheckResult(
            check_name="format_validation",
            passed=True,
            severity="info",
            message=f"Valid currency amount (INR {amt:,.2f}).",
        )

    if field_name == "applicant_name":
        if len(val) >= 3 and re.match(r"^[A-Za-z][A-Za-z\s\.\-\']+$", val):
            return CheckResult(
                check_name="format_validation",
                passed=True,
                severity="info",
                message="Valid applicant name format.",
            )
        return CheckResult(
            check_name="format_validation",
            passed=False,
            severity="warning",
            message=f"Applicant name '{val}' contains unexpected characters or is too short.",
        )

    if field_name == "address":
        if len(val) >= 10:
            return CheckResult(
                check_name="format_validation",
                passed=True,
                severity="info",
                message="Valid address length.",
            )
        return CheckResult(
            check_name="format_validation",
            passed=False,
            severity="warning",
            message=f"Address '{val}' appears incomplete (too short).",
        )

    return CheckResult(
        check_name="format_validation",
        passed=True,
        severity="info",
        message="Format check passed.",
    )


def check_consistency(
    doc: IngestedDocument,
    field_name: str,
    raw_value: Optional[str],
) -> Tuple[CheckResult, List[EvidenceRef]]:
    """C. Consistency verification across multiple sections or pages of the document."""
    occurrences = find_all_field_occurrences(doc, field_name)
    if len(occurrences) < 2:
        return (
            CheckResult(
                check_name="consistency",
                passed=True,
                severity="info",
                message="No conflicting duplicate sections detected.",
            ),
            [],
        )

    def _canon(v: str) -> str:
        if field_name in {"total_amount", "transaction_amount"}:
            return normalize_numeric_str(v) or normalize_text(v)
        if field_name == "account_number":
            return re.sub(r"[^0-9]", "", v)
        return normalize_text(v)

    distinct_values: List[Tuple[str, EvidenceRef]] = []
    seen_canon: set[str] = set()
    for val, ref in occurrences:
        c = _canon(val)
        if c not in seen_canon:
            seen_canon.add(c)
            distinct_values.append((val, ref))

    if len(distinct_values) > 1:
        vals_str = " vs ".join(f"'{v}'" for v, _ in distinct_values[:3])
        secondary_refs = [ref for _, ref in distinct_values]
        return (
            CheckResult(
                check_name="consistency",
                passed=False,
                severity="error",
                message=f"Conflicting values found across document sections: {vals_str}.",
            ),
            secondary_refs,
        )

    return (
        CheckResult(
            check_name="consistency",
            passed=True,
            severity="info",
            message=f"Consistent across {len(occurrences)} document sections.",
        ),
        [],
    )


def check_arithmetic(
    line_items: List[LineItem],
    tax_or_fees: Optional[float],
    extracted_total_str: Optional[str],
) -> Tuple[ArithmeticSummary, Optional[CheckResult]]:
    """E. Arithmetic verification: recalculate line items + taxes/fees vs extracted total."""
    if not line_items:
        return (
            ArithmeticSummary(
                applicable=False,
                message="No itemized amounts detected for arithmetic cross-check.",
            ),
            None,
        )

    subtotal = round(sum(item.amount for item in line_items), 2)
    tax = round(tax_or_fees or 0.0, 2)
    calc_total = round(subtotal + tax, 2)
    ext_total = parse_currency(extracted_total_str)

    if ext_total is None:
        summary = ArithmeticSummary(
            applicable=True,
            line_item_count=len(line_items),
            calculated_subtotal=subtotal,
            tax_or_fees=tax if tax_or_fees is not None else None,
            calculated_total=calc_total,
            extracted_total=None,
            discrepancy=None,
            passed=False,
            message=f"Calculated total is INR {calc_total:,.2f} from {len(line_items)} items, but extracted total is missing.",
        )
        return (
            summary,
            CheckResult(
                check_name="arithmetic",
                passed=False,
                severity="error",
                message=summary.message,
            ),
        )

    diff = round(ext_total - calc_total, 2)
    passed = abs(diff) <= 0.01
    if passed:
        msg = (
            f"Arithmetic verified: {len(line_items)} line items"
            + (f" + tax/fees (INR {tax:,.2f})" if tax > 0 else "")
            + f" = INR {calc_total:,.2f}, matching extracted total."
        )
    else:
        msg = (
            f"Arithmetic mismatch: recalculated total is INR {calc_total:,.2f} "
            f"(subtotal INR {subtotal:,.2f}"
            + (f" + tax/fees INR {tax:,.2f}" if tax > 0 else "")
            + f"), but extracted total is INR {ext_total:,.2f} (discrepancy: INR {diff:+,.2f})."
        )

    summary = ArithmeticSummary(
        applicable=True,
        line_item_count=len(line_items),
        calculated_subtotal=subtotal,
        tax_or_fees=tax if tax_or_fees is not None else None,
        calculated_total=calc_total,
        extracted_total=ext_total,
        discrepancy=diff,
        passed=passed,
        message=msg,
    )
    return (
        summary,
        CheckResult(
            check_name="arithmetic",
            passed=passed,
            severity="info" if passed else "error",
            message=msg,
        ),
    )


def check_readability(doc: IngestedDocument, target_page: Optional[int] = None) -> CheckResult:
    """F. Readability verification based on image sharpness and contrast."""
    if not doc.pages:
        return CheckResult(
            check_name="readability",
            passed=False,
            severity="error",
            message="No readable document pages found.",
        )

    page = doc.pages[0]
    if target_page is not None:
        for p in doc.pages:
            if p.page_number == target_page:
                page = p
                break

    if page.readability_status == "UNREADABLE":
        return CheckResult(
            check_name="readability",
            passed=False,
            severity="error",
            message=(
                f"Page {page.page_number} is severely blurred or low-contrast "
                f"(readability {page.readability_score:.1f}/100, blur={page.blur_metric:.1f})."
            ),
        )
    if page.readability_status == "DEGRADED":
        return CheckResult(
            check_name="readability",
            passed=False,
            severity="warning",
            message=(
                f"Page {page.page_number} has degraded visual quality "
                f"(readability {page.readability_score:.1f}/100); manual review recommended."
            ),
        )
    return CheckResult(
        check_name="readability",
        passed=True,
        severity="info",
        message=f"Page {page.page_number} visual quality is good ({page.readability_score:.1f}/100).",
    )
