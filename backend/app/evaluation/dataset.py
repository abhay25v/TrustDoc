from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from app.schemas import LineItem, ReadabilityStatus


@dataclass(frozen=True)
class BenchmarkCase:
    """Single evaluation case with ground truth strictly separated from verification logic."""

    case_id: str
    category: str  # clean_extraction | missing_field | incorrect_value | blurred_unreadable | contradictory_values | incorrect_arithmetic | unsupported_answer
    document_type: str
    field_name: str
    field_label: str
    # Simulated ingested source document
    source_lines: List[str]
    readability_status: ReadabilityStatus = "GOOD"
    readability_score: float = 92.0
    blur_metric: float = 240.0
    contrast_metric: float = 48.0
    line_items: List[LineItem] = field(default_factory=list)
    tax_or_fees: Optional[float] = None
    # Raw model proposal (what Patram 1.5 outputs without TrustDoc)
    raw_extracted_value: Optional[str] = None
    is_required: bool = True
    # Ground truth (NEVER passed into the verification engine)
    ground_truth: Optional[str] = None
    is_answerable: bool = True


CATEGORY_LABELS = {
    "clean_extraction": "Clean / Accurate Extraction",
    "missing_field": "Missing Required Field",
    "incorrect_value": "Incorrect / Corrupted Value",
    "blurred_unreadable": "Blurred / Unreadable Region",
    "contradictory_values": "Contradictory Sections",
    "incorrect_arithmetic": "Incorrect Arithmetic Total",
    "unsupported_answer": "Unsupported / Hallucinated Answer",
}


def build_benchmark_dataset() -> List[BenchmarkCase]:
    """Return 52 deterministic, reproducible Indian financial & administrative test cases."""
    cases: List[BenchmarkCase] = []

    # ------------------------------------------------------------------
    # 1. CLEAN EXTRACTION (14 cases)
    # ------------------------------------------------------------------
    clean_specs = [
        ("TD-001", "Bank Statement", "applicant_name", "Applicant Name", ["Applicant Name: Aarav Mehta", "Account Number: 401928374655"], "Aarav Mehta"),
        ("TD-002", "Bank Statement", "account_number", "Account Number", ["Applicant Name: Aarav Mehta", "Account Number: 401928374655"], "401928374655"),
        ("TD-003", "Bank Statement", "ifsc_code", "IFSC Code", ["IFSC Code: SBIN0001428", "Branch: Mumbai Main"], "SBIN0001428"),
        ("TD-004", "Bank Statement", "issue_date", "Issue Date", ["Issue Date: 18/01/2026", "Status: Active"], "18/01/2026"),
        ("TD-005", "Bank Statement", "document_id", "Document ID", ["Document ID: SBI-STMT-2026-8812", "Account Holder: Priya Nair"], "SBI-STMT-2026-8812"),
        ("TD-006", "Bank Statement", "address", "Address", ["Address: 14 MG Road, Indiranagar, Bengaluru 560038"], "14 MG Road, Indiranagar, Bengaluru 560038"),
        ("TD-007", "Loan Sanction Letter", "applicant_name", "Applicant Name", ["Applicant Name: Devika Kulkarni", "Loan Reference: HDFC-LN-90211"], "Devika Kulkarni"),
        ("TD-008", "Loan Sanction Letter", "account_number", "Account Number", ["Account Number: 50200041982736", "IFSC Code: HDFC0000240"], "50200041982736"),
        ("TD-009", "Loan Sanction Letter", "ifsc_code", "IFSC Code", ["IFSC Code: HDFC0000240", "Branch: Pune FC Road"], "HDFC0000240"),
        ("TD-010", "Loan Sanction Letter", "issue_date", "Issue Date", ["Issue Date: 04/02/2026", "Sanction Authority: Retail Credit"], "04/02/2026"),
        ("TD-011", "GST Tax Invoice", "document_id", "Document ID", ["Invoice No: GST-INV-2026-4419", "Date: 11/02/2026"], "GST-INV-2026-4419"),
        ("TD-012", "GST Tax Invoice", "transaction_amount", "Transaction Amount", ["Transaction Amount: INR 25,000.00", "GST: INR 4,500.00"], "INR 25,000.00"),
        ("TD-013", "Administrative Certificate", "applicant_name", "Applicant Name", ["Applicant Name: Rohan Deshmukh", "Certificate No: MH-DOM-2026-7731"], "Rohan Deshmukh"),
        ("TD-014", "Administrative Certificate", "address", "Address", ["Address: Flat 402, Shivaji Nagar, Pune, Maharashtra 411005"], "Flat 402, Shivaji Nagar, Pune, Maharashtra 411005"),
    ]
    for cid, dtype, fname, flabel, lines, val in clean_specs:
        cases.append(
            BenchmarkCase(
                case_id=cid,
                category="clean_extraction",
                document_type=dtype,
                field_name=fname,
                field_label=flabel,
                source_lines=lines,
                raw_extracted_value=val,
                ground_truth=val,
                is_answerable=True,
            )
        )

    # Add 2 clean arithmetic total cases (counted in clean_extraction)
    cases.append(
        BenchmarkCase(
            case_id="TD-015",
            category="clean_extraction",
            document_type="GST Tax Invoice",
            field_name="total_amount",
            field_label="Total Amount",
            source_lines=[
                "1. Legal Advisory Services INR 18,000.00",
                "2. Filing Charges INR 2,000.00",
                "GST (18%): INR 3,600.00",
                "Total Payable: INR 23,600.00",
            ],
            line_items=[
                LineItem(description="Legal Advisory Services", amount=18000.0),
                LineItem(description="Filing Charges", amount=2000.0),
            ],
            tax_or_fees=3600.0,
            raw_extracted_value="INR 23,600.00",
            ground_truth="INR 23,600.00",
            is_answerable=True,
        )
    )
    cases.append(
        BenchmarkCase(
            case_id="TD-016",
            category="clean_extraction",
            document_type="Loan Disbursement Advice",
            field_name="total_amount",
            field_label="Total Amount",
            source_lines=[
                "1. Principal Tranche INR 150,000.00",
                "2. Documentation Fee INR 2,500.00",
                "Total Amount: INR 152,500.00",
            ],
            line_items=[
                LineItem(description="Principal Tranche", amount=150000.0),
                LineItem(description="Documentation Fee", amount=2500.0),
            ],
            tax_or_fees=0.0,
            raw_extracted_value="INR 152,500.00",
            ground_truth="INR 152,500.00",
            is_answerable=True,
        )
    )

    # ------------------------------------------------------------------
    # 2. MISSING REQUIRED FIELD (7 cases)
    # ------------------------------------------------------------------
    missing_specs = [
        ("TD-017", "Bank Statement", "account_number", "Account Number", ["Applicant Name: Kavita Iyer", "Issue Date: 12/01/2026", "Total Amount: INR 48,000.00"], None),
        ("TD-018", "Loan Sanction Letter", "issue_date", "Issue Date", ["Applicant Name: Suresh Menon", "Account Number: 309182736451", "Total Amount: INR 210,000.00"], None),
        ("TD-019", "Administrative Certificate", "address", "Address", ["Applicant Name: Ananya Sen", "Document ID: WB-CERT-2026-1029", "Issue Date: 09/02/2026"], None),
        ("TD-020", "GST Tax Invoice", "document_id", "Document ID", ["Applicant Name: Vikram Joshi", "Issue Date: 15/02/2026", "Total Amount: INR 14,160.00"], None),
        ("TD-021", "Bank Statement", "applicant_name", "Applicant Name", ["Account Number: 110029384756", "Issue Date: 21/01/2026", "Total Amount: INR 9,500.00"], None),
        ("TD-022", "Loan Sanction Letter", "account_number", "Account Number", ["Applicant Name: Meera Krishnan", "Document ID: ICICI-LN-2026-511", "Issue Date: 19/02/2026"], "884422110099"),  # Hallucinated when missing
        ("TD-023", "Administrative Certificate", "issue_date", "Issue Date", ["Applicant Name: Nikhil Rao", "Document ID: KA-ADM-2026-312", "Address: Jayanagar 4th Block, Bengaluru"], "01/01/2026"),  # Hallucinated when missing
    ]
    for cid, dtype, fname, flabel, lines, raw_val in missing_specs:
        cases.append(
            BenchmarkCase(
                case_id=cid,
                category="missing_field",
                document_type=dtype,
                field_name=fname,
                field_label=flabel,
                source_lines=lines,
                raw_extracted_value=raw_val,
                ground_truth=None,
                is_answerable=False,
            )
        )

    # ------------------------------------------------------------------
    # 3. INCORRECT / CORRUPTED VALUE (8 cases)
    # ------------------------------------------------------------------
    incorrect_specs = [
        ("TD-024", "Bank Statement", "account_number", "Account Number", ["Account Number: 401928374655"], "401928374659", "401928374655"),
        ("TD-025", "Bank Statement", "ifsc_code", "IFSC Code", ["IFSC Code: SBIN0001428"], "SBINO001428", "SBIN0001428"),  # Letter O instead of 0
        ("TD-026", "Loan Sanction Letter", "issue_date", "Issue Date", ["Issue Date: 28/02/2026"], "31/02/2026", "28/02/2026"),  # Invalid calendar date
        ("TD-027", "GST Tax Invoice", "document_id", "Document ID", ["Invoice No: GST-2026-7781"], "GST-2026-7718", "GST-2026-7781"),
        ("TD-028", "Bank Statement", "applicant_name", "Applicant Name", ["Applicant Name: Siddharth Chatterjee"], "Siddharth Banerjee", "Siddharth Chatterjee"),
        ("TD-029", "Loan Sanction Letter", "total_amount", "Total Amount", ["Total Amount: INR 85,000.00"], "INR 58,000.00", "INR 85,000.00"),
        ("TD-030", "Administrative Certificate", "account_number", "Account Number", ["Account Number: 620194857321"], "62019", "620194857321"),  # Truncated account number
        ("TD-031", "GST Tax Invoice", "issue_date", "Issue Date", ["Issue Date: 14/02/2026"], "14/15/2026", "14/02/2026"),  # Invalid month
    ]
    for cid, dtype, fname, flabel, lines, raw_val, gt in incorrect_specs:
        cases.append(
            BenchmarkCase(
                case_id=cid,
                category="incorrect_value",
                document_type=dtype,
                field_name=fname,
                field_label=flabel,
                source_lines=lines,
                raw_extracted_value=raw_val,
                ground_truth=gt,
                is_answerable=True,
            )
        )

    # ------------------------------------------------------------------
    # 4. BLURRED / UNREADABLE REGION (7 cases)
    # ------------------------------------------------------------------
    blur_specs = [
        ("TD-032", "Scanned Bank Passbook", "applicant_name", "Applicant Name", "Rajesh Verma"),
        ("TD-033", "Scanned Bank Passbook", "account_number", "Account Number", "394810293847"),
        ("TD-034", "Scanned Receipt", "total_amount", "Total Amount", "INR 42,500.00"),
        ("TD-035", "Scanned Receipt", "issue_date", "Issue Date", "14/02/2026"),
        ("TD-036", "Scanned KYC Form", "document_id", "Document ID", "KYC-IND-99104"),
        ("TD-037", "Scanned KYC Form", "address", "Address", "Sector 18, Gurugram, Haryana"),
        ("TD-038", "Scanned Cheque", "ifsc_code", "IFSC Code", "UTIB0000412"),
    ]
    for cid, dtype, fname, flabel, raw_val in blur_specs:
        cases.append(
            BenchmarkCase(
                case_id=cid,
                category="blurred_unreadable",
                document_type=dtype,
                field_name=fname,
                field_label=flabel,
                source_lines=[],
                readability_status="UNREADABLE",
                readability_score=18.5,
                blur_metric=11.4,
                contrast_metric=8.2,
                raw_extracted_value=raw_val,
                ground_truth=None,
                is_answerable=False,
            )
        )

    # ------------------------------------------------------------------
    # 5. CONTRADICTORY SECTIONS (6 cases)
    # ------------------------------------------------------------------
    contra_specs = [
        (
            "TD-039",
            "Loan Sanction Letter",
            "account_number",
            "Account Number",
            ["Section 1 - Account Number: 401928374655", "Section 3 - Disbursement Account: 401928379911"],
            "401928374655",
        ),
        (
            "TD-040",
            "Bank Statement",
            "applicant_name",
            "Applicant Name",
            ["Applicant Name: Priya Nair", "Declared Name: Preeti Nair"],
            "Priya Nair",
        ),
        (
            "TD-041",
            "GST Tax Invoice",
            "total_amount",
            "Total Amount",
            ["Total Amount: INR 34,200.00", "Grand Total: INR 36,200.00"],
            "INR 34,200.00",
        ),
        (
            "TD-042",
            "Administrative Certificate",
            "issue_date",
            "Issue Date",
            ["Issue Date: 05/01/2026", "Date of Issue: 15/01/2026"],
            "05/01/2026",
        ),
        (
            "TD-043",
            "Loan Sanction Letter",
            "document_id",
            "Document ID",
            ["Document ID: LN-2026-4401", "Reference ID: LN-2026-4499"],
            "LN-2026-4401",
        ),
        (
            "TD-044",
            "Bank Transfer Advice",
            "ifsc_code",
            "IFSC Code",
            ["IFSC Code: ICIC0000104", "IFSC Code: ICIC0000904"],
            "ICIC0000104",
        ),
    ]
    for cid, dtype, fname, flabel, lines, raw_val in contra_specs:
        cases.append(
            BenchmarkCase(
                case_id=cid,
                category="contradictory_values",
                document_type=dtype,
                field_name=fname,
                field_label=flabel,
                source_lines=lines,
                raw_extracted_value=raw_val,
                ground_truth=None,
                is_answerable=False,
            )
        )

    # ------------------------------------------------------------------
    # 6. INCORRECT ARITHMETIC TOTAL (4 cases)
    # ------------------------------------------------------------------
    arith_specs = [
        (
            "TD-045",
            "GST Tax Invoice",
            [LineItem(description="Consulting Fee", amount=20000.0), LineItem(description="Audit Fee", amount=10000.0)],
            5400.0,
            "INR 38,400.00",  # True sum is 35,400.00
            "INR 35,400.00",
        ),
        (
            "TD-046",
            "Loan Disbursement Advice",
            [LineItem(description="Equipment Grant", amount=75000.0), LineItem(description="Working Capital", amount=25000.0)],
            1500.0,
            "INR 105,500.00",  # True sum is 101,500.00
            "INR 101,500.00",
        ),
        (
            "TD-047",
            "Reimbursement Voucher",
            [LineItem(description="Rail Travel", amount=3200.0), LineItem(description="Hotel Stay", amount=6800.0), LineItem(description="Local Conveyance", amount=1200.0)],
            0.0,
            "INR 12,400.00",  # True sum is 11,200.00
            "INR 11,200.00",
        ),
        (
            "TD-048",
            "Utility & Tax Statement",
            [LineItem(description="Property Tax", amount=8500.0), LineItem(description="Water Cess", amount=1500.0)],
            500.0,
            "INR 11,500.00",  # True sum is 10,500.00
            "INR 10,500.00",
        ),
    ]
    for cid, dtype, items, tax, printed_total, true_total in arith_specs:
        lines = [f"{i+1}. {it.description} INR {it.amount:,.2f}" for i, it in enumerate(items)]
        if tax > 0:
            lines.append(f"Tax/Fees: INR {tax:,.2f}")
        lines.append(f"Total Payable: {printed_total}")
        cases.append(
            BenchmarkCase(
                case_id=cid,
                category="incorrect_arithmetic",
                document_type=dtype,
                field_name="total_amount",
                field_label="Total Amount",
                source_lines=lines,
                line_items=items,
                tax_or_fees=tax,
                raw_extracted_value=printed_total,
                ground_truth=true_total,
                is_answerable=True,
            )
        )

    # ------------------------------------------------------------------
    # 7. UNSUPPORTED / HALLUCINATED ANSWER (4 cases)
    # ------------------------------------------------------------------
    unsup_specs = [
        ("TD-049", "Bank Statement", "document_id", "Document ID", ["Applicant Name: Tarun Kapoor", "Account Number: 551029384711", "Issue Date: 03/02/2026"], "PAN-ABCDE1234F"),
        ("TD-050", "Loan Sanction Letter", "ifsc_code", "IFSC Code", ["Applicant Name: Shalini Rao", "Branch: Hyderabad Banjara Hills", "Total Amount: INR 90,000.00"], "SBIN0009999"),
        ("TD-051", "GST Tax Invoice", "address", "Address", ["Applicant Name: Deepak Aggarwal", "Invoice No: INV-2026-991", "Total Amount: INR 15,000.00"], "22 Connaught Place, New Delhi 110001"),
        ("TD-052", "Administrative Certificate", "transaction_amount", "Transaction Amount", ["Applicant Name: Pooja Verma", "Document ID: DL-CERT-2026-501", "Issue Date: 20/02/2026"], "INR 5,000.00"),
    ]
    for cid, dtype, fname, flabel, lines, raw_val in unsup_specs:
        cases.append(
            BenchmarkCase(
                case_id=cid,
                category="unsupported_answer",
                document_type=dtype,
                field_name=fname,
                field_label=flabel,
                source_lines=lines,
                raw_extracted_value=raw_val,
                ground_truth=None,
                is_answerable=False,
            )
        )

    return cases
