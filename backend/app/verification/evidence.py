from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Tuple

from app.ingestion.processor import IngestedDocument, TextSpan
from app.schemas import EvidenceRef

FIELD_LABEL_HINTS: Dict[str, List[str]] = {
    "applicant_name": ["applicant name", "account holder", "customer name", "beneficiary", "name"],
    "account_number": ["account number", "account no", "a/c no", "account #"],
    "document_id": ["document id", "reference id", "certificate no", "receipt no", "invoice no", "pan"],
    "ifsc_code": ["ifsc"],
    "issue_date": ["issue date", "statement date", "date of issue", "invoice date", "date"],
    "transaction_amount": ["transaction amount", "primary debit", "transfer amount", "subtotal"],
    "total_amount": ["total amount", "total payable", "grand total", "net payable", "total due", "total"],
    "address": ["registered address", "residential address", "address"],
}

OCCURRENCE_PATTERNS: Dict[str, List[str]] = {
    "applicant_name": [
        r"(?:Applicant\s*Name|Account\s*Holder|Customer\s*Name|Beneficiary\s*Name|Declared\s*Name)\s*[:\-]\s*([^\n\r]+)",
    ],
    "account_number": [
        r"(?:Account\s*(?:Number|No\.?|#)|A/C\s*No\.?|Disbursement\s*Account)\s*[:\-][ \t]*([A-Z0-9\- ]{6,24})",
    ],
    "document_id": [
        r"(?:Document\s*ID|Reference\s*ID|Certificate\s*No\.?|Receipt\s*No\.?|Invoice\s*No\.?)\s*[:\-]\s*([A-Z0-9\-\/]{4,32})",
    ],
    "ifsc_code": [
        r"(?:IFSC\s*(?:Code)?)\s*[:\-]\s*([A-Z0-9]{8,14})",
    ],
    "issue_date": [
        r"(?:Issue\s*Date|Statement\s*Date|Date\s*of\s*Issue|Invoice\s*Date)\s*[:\-]\s*([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4}|[0-9]{4}\-[0-9]{2}\-[0-9]{2}|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4})",
    ],
    "total_amount": [
        r"(?:Total\s*(?:Payable|Amount|Due)?|Grand\s*Total|Net\s*Payable)\s*[:\-]\s*(?:INR|Rs\.?|₹)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
    ],
}


def normalize_text(value: str) -> str:
    s = value.strip().lower()
    s = re.sub(r"\b(?:inr|rs\.?)\b", "", s)
    s = s.replace("₹", "")
    s = re.sub(r"[\s,]+", " ", s)
    return s.strip(" .:-")


def normalize_numeric_str(value: str) -> Optional[str]:
    cleaned = re.sub(r"[^0-9.\-]", "", value.replace(",", ""))
    if not cleaned:
        return None
    try:
        return f"{float(cleaned):.2f}"
    except ValueError:
        return None


def _value_matches_span(field_name: str, raw_value: str, span_text: str) -> Tuple[str, float]:
    """Return (match_type, match_score) comparing raw_value against a document text span."""
    if not raw_value or not span_text:
        return "none", 0.0

    # 1. Exact substring match
    if raw_value.strip() in span_text:
        return "exact", 1.0

    # 2. Numeric normalization match for money/account fields
    if field_name in {"total_amount", "transaction_amount"}:
        target_num = normalize_numeric_str(raw_value)
        if target_num:
            for num_match in re.findall(r"[0-9][0-9,]*(?:\.[0-9]{1,2})?", span_text):
                if normalize_numeric_str(num_match) == target_num:
                    return "normalized", 0.96

    if field_name == "account_number":
        target_digits = re.sub(r"[^0-9]", "", raw_value)
        span_digits = re.sub(r"[^0-9]", "", span_text)
        if target_digits and len(target_digits) >= 6 and target_digits in span_digits:
            return "normalized", 0.96

    # 3. Normalized text substring match
    norm_val = normalize_text(raw_value)
    norm_span = normalize_text(span_text)
    if norm_val and norm_val in norm_span:
        return "normalized", 0.95

    # 4. Fuzzy similarity ONLY for free-text fields (never for strict IDs, dates, or currency)
    strict_fields = {
        "account_number",
        "ifsc_code",
        "document_id",
        "issue_date",
        "total_amount",
        "transaction_amount",
    }
    if field_name in strict_fields:
        return "none", 0.0

    candidate_portion = span_text.split(":", 1)[1].strip() if ":" in span_text else span_text
    norm_cand = normalize_text(candidate_portion)
    if norm_val and norm_cand:
        ratio = SequenceMatcher(None, norm_val, norm_cand).ratio()
        if ratio >= 0.85:
            return "fuzzy", round(ratio, 3)

    return "none", 0.0


def find_evidence(
    doc: IngestedDocument,
    field_name: str,
    raw_value: Optional[str],
) -> Optional[EvidenceRef]:
    """Locate the strongest supporting span in the ingested document for an extracted value."""
    if not raw_value or not raw_value.strip():
        return None

    hints = FIELD_LABEL_HINTS.get(field_name, [])
    best_ref: Optional[EvidenceRef] = None
    best_rank: Tuple[float, int] = (0.0, 0)

    for span in doc.all_spans:
        m_type, m_score = _value_matches_span(field_name, raw_value, span.text)
        if m_type == "none":
            continue
        low_span = span.text.lower()
        has_hint = 1 if any(h in low_span for h in hints) else 0
        rank = (m_score, has_hint)
        if rank > best_rank:
            best_rank = rank
            best_ref = EvidenceRef(
                page=span.page,
                snippet=span.text[:220],
                bbox=span.bbox,
                match_type=m_type,  # type: ignore[arg-type]
                match_score=m_score,
            )

    # Fallback: check full page text if spans were unavailable
    if best_ref is None:
        norm_val = normalize_text(raw_value)
        for page in doc.pages:
            if not page.full_text:
                continue
            if raw_value.strip() in page.full_text:
                idx = page.full_text.find(raw_value.strip())
                snippet = page.full_text[max(0, idx - 40) : idx + len(raw_value) + 60].replace("\n", " ")
                return EvidenceRef(
                    page=page.page_number,
                    snippet=snippet.strip(),
                    bbox=None,
                    match_type="exact",
                    match_score=1.0,
                )
            if norm_val and norm_val in normalize_text(page.full_text):
                return EvidenceRef(
                    page=page.page_number,
                    snippet=page.full_text[:200].replace("\n", " "),
                    bbox=None,
                    match_type="normalized",
                    match_score=0.92,
                )

    return best_ref


def find_all_field_occurrences(
    doc: IngestedDocument,
    field_name: str,
) -> List[Tuple[str, EvidenceRef]]:
    """Find all explicit labeled occurrences of a field across all spans/sections.

    Used by Consistency Verification (C) to detect contradictions between sections.
    """
    patterns = OCCURRENCE_PATTERNS.get(field_name, [])
    if not patterns:
        return []

    found: List[Tuple[str, EvidenceRef]] = []
    seen_spans: set[Tuple[int, str]] = set()

    for span in doc.all_spans:
        for pat in patterns:
            m = re.search(pat, span.text, re.IGNORECASE)
            if not m:
                continue
            val = m.group(1).strip().rstrip(".")
            if not val or val.lower() in {"n/a", "na", "none", "---", "[missing]"}:
                continue
            key = (span.page, span.text)
            if key in seen_spans:
                continue
            seen_spans.add(key)
            found.append(
                (
                    val,
                    EvidenceRef(
                        page=span.page,
                        snippet=span.text[:220],
                        bbox=span.bbox,
                        match_type="conflict",
                        match_score=1.0,
                    ),
                )
            )
    return found
