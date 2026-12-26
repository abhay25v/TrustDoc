from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from app.ingestion.processor import IngestedDocument
from app.schemas import BoundingBox, LineItem


@dataclass
class RawFieldProposal:
    field_name: str
    field_label: str
    raw_value: Optional[str]
    is_required: bool = True
    proposed_page: Optional[int] = None
    proposed_bbox: Optional[BoundingBox] = None
    confidence: Optional[float] = None  # None in demo mode (no fabricated calibrated probabilities)


@dataclass
class RawExtractionResult:
    document_type: str
    fields: List[RawFieldProposal] = field(default_factory=list)
    line_items: List[LineItem] = field(default_factory=list)
    tax_or_fees: Optional[float] = None
    inference_mode: str = "demo_mode"
    demo_mode: bool = True
    model_id: str = "bharatgenai/Patram1.5-7B"
    inference_notice: str = ""


STANDARD_FIELDS: List[Tuple[str, str, bool]] = [
    ("applicant_name", "Applicant Name", True),
    ("account_number", "Account Number", True),
    ("document_id", "Document ID", True),
    ("ifsc_code", "IFSC Code", False),
    ("issue_date", "Issue Date", True),
    ("transaction_amount", "Transaction Amount", False),
    ("total_amount", "Total Amount", True),
    ("address", "Address", True),
]


FIELD_PATTERNS: Dict[str, List[str]] = {
    "applicant_name": [
        r"(?:Applicant\s*Name|Account\s*Holder|Customer\s*Name|Beneficiary\s*Name|Name)\s*[:\-]\s*([^\n\r]+)",
    ],
    "account_number": [
        r"(?:Account\s*(?:Number|No\.?|#)|A/C\s*No\.?)\s*[:\-][ \t]*([A-Z0-9\- ]{6,24})",
    ],
    "document_id": [
        r"(?:Document\s*ID|Reference\s*ID|Certificate\s*No\.?|Receipt\s*No\.?|Invoice\s*No\.?|PAN)\s*[:\-]\s*([A-Z0-9\-\/]{4,32})",
    ],
    "ifsc_code": [
        r"(?:IFSC\s*(?:Code)?)\s*[:\-]\s*([A-Z0-9]{8,14})",
    ],
    "issue_date": [
        r"(?:Issue\s*Date|Statement\s*Date|Date\s*of\s*Issue|Invoice\s*Date|Date)\s*[:\-]\s*([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4}|[0-9]{4}\-[0-9]{2}\-[0-9]{2}|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4})",
    ],
    "transaction_amount": [
        r"(?:Transaction\s*Amount|Primary\s*Debit|Transfer\s*Amount|Subtotal)\s*[:\-]\s*(?:INR|Rs\.?|₹)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
    ],
    "total_amount": [
        r"(?:Total\s*(?:Payable|Amount|Due)?|Grand\s*Total|Net\s*Payable)\s*[:\-]\s*(?:INR|Rs\.?|₹)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
    ],
    "address": [
        r"(?:Registered\s*Address|Residential\s*Address|Address)\s*[:\-]\s*([^\n\r]+)",
    ],
}


def _parse_money(val: str) -> Optional[float]:
    cleaned = re.sub(r"[^0-9.\-]", "", val.replace(",", ""))
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _extract_line_items_from_doc(doc: IngestedDocument) -> Tuple[List[LineItem], Optional[float]]:
    items: List[LineItem] = []
    tax_or_fees: Optional[float] = None
    item_pattern = re.compile(
        r"^(?:[0-9]+\.\s+|[-•]\s+)?(.+?)\s+(?:INR|Rs\.?|₹)\s*([0-9,]+(?:\.[0-9]{1,2})?)$",
        re.IGNORECASE,
    )
    tax_pattern = re.compile(
        r"^(?:GST|CGST|SGST|Service\s*Tax|Processing\s*Fee|Tax|Taxes\s*&\s*Fees).*?(?:INR|Rs\.?|₹)\s*([0-9,]+(?:\.[0-9]{1,2})?)$",
        re.IGNORECASE,
    )
    skip_keywords = ("total", "subtotal", "grand total", "net payable", "transaction amount")

    for span in doc.all_spans:
        line = span.text.strip()
        low = line.lower()
        tax_match = tax_pattern.match(line)
        if tax_match:
            amt = _parse_money(tax_match.group(1))
            if amt is not None:
                tax_or_fees = (tax_or_fees or 0.0) + amt
            continue
        if any(k in low for k in skip_keywords):
            continue
        m = item_pattern.match(line)
        if m:
            desc = m.group(1).strip(" :-")
            amt = _parse_money(m.group(2))
            if amt is not None and len(desc) >= 3:
                items.append(
                    LineItem(
                        description=desc,
                        amount=amt,
                        page=span.page,
                        bbox=span.bbox,
                    )
                )
    return items, tax_or_fees


def _detect_document_type(text: str) -> str:
    low = text.lower()
    if "sanction" in low or "loan" in low:
        return "Loan Disbursement / Sanction Advice"
    if "tax" in low or "gst" in low or "invoice" in low:
        return "GST Tax Invoice / Billing Statement"
    if "statement" in low or "bank" in low or "account" in low:
        return "Indian Bank Financial Statement"
    if "certificate" in low or "application" in low:
        return "Administrative Verification Certificate"
    return "Financial / Administrative Document"


def run_demo_extraction(
    doc: IngestedDocument,
    model_id: str,
    scenario_hint: Optional[str] = None,
) -> RawExtractionResult:
    """Deterministic demo-mode extractor.

    Extracts structured fields directly from ingested document text when available.
    For low-readability image-only scans (e.g. blurry scan demo), simulates a raw VLM
    attempting a noisy guess so the verification engine can demonstrate abstention.
    """
    full_text = doc.full_text
    doc_type = _detect_document_type(full_text)
    notice = (
        f"Demo Mode active: deterministic sample extraction used because live BharatGen "
        f"Patram 1.5 ({model_id}) inference is not configured in this environment. "
        "All verification checks, evidence matching, and abstention decisions are computed live."
    )

    # Check if the document is an unreadable image with no text layer (e.g. blurry scan sample)
    all_unreadable = bool(doc.pages) and all(
        p.readability_status == "UNREADABLE" for p in doc.pages
    )
    if all_unreadable and len(full_text.strip()) < 20:
        # Simulate a raw VLM hallucinating/guessing on a blurred scan without abstaining
        fields = [
            RawFieldProposal("applicant_name", "Applicant Name", "Rajesh K. Verma", True),
            RawFieldProposal("account_number", "Account Number", "394810293847", True),
            RawFieldProposal("document_id", "Document ID", "DOC-IND-88412", True),
            RawFieldProposal("issue_date", "Issue Date", "14/02/2026", True),
            RawFieldProposal("total_amount", "Total Amount", "INR 42,500.00", True),
            RawFieldProposal("address", "Address", "Sector 18, Gurugram, Haryana", True),
        ]
        return RawExtractionResult(
            document_type="Scanned Financial Receipt (Low-Quality Image)",
            fields=fields,
            line_items=[],
            tax_or_fees=None,
            inference_mode="demo_mode",
            demo_mode=True,
            model_id=model_id,
            inference_notice=notice,
        )

    fields: List[RawFieldProposal] = []
    for field_name, field_label, is_required in STANDARD_FIELDS:
        matched_val: Optional[str] = None
        for pattern in FIELD_PATTERNS.get(field_name, []):
            m = re.search(pattern, full_text, re.IGNORECASE)
            if m:
                candidate = m.group(1).strip().rstrip(".")
                # Treat explicit placeholders like N/A, ---, [MISSING] as absent
                if candidate.lower() in {"", "n/a", "na", "none", "---", "[missing]", "not provided", "pending"}:
                    matched_val = None
                else:
                    if field_name in {"transaction_amount", "total_amount"} and not candidate.upper().startswith(("INR", "RS", "₹")):
                        candidate = f"INR {candidate}"
                    matched_val = candidate
                break

        # Skip optional fields that aren't present in the document
        if matched_val is None and not is_required:
            continue

        fields.append(
            RawFieldProposal(
                field_name=field_name,
                field_label=field_label,
                raw_value=matched_val,
                is_required=is_required,
                confidence=None,
            )
        )

    line_items, tax_or_fees = _extract_line_items_from_doc(doc)

    return RawExtractionResult(
        document_type=doc_type,
        fields=fields,
        line_items=line_items,
        tax_or_fees=tax_or_fees,
        inference_mode="demo_mode",
        demo_mode=True,
        model_id=model_id,
        inference_notice=notice,
    )
