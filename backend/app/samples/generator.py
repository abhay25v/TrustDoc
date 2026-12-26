from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFilter

from app.config import SAMPLES_DIR
from app.schemas import SampleScenarioInfo

SCENARIOS: List[SampleScenarioInfo] = [
    SampleScenarioInfo(
        id="clean_bank_statement",
        title="Clean Financial Statement",
        subtitle="Indian bank disbursement advice with valid formats and exact line-item arithmetic.",
        filename="SBI_Clean_Disbursement_Statement_2026.pdf",
        expected_behavior="All extracted fields verified with page-level evidence and exact arithmetic match.",
        category="Clean",
    ),
    SampleScenarioInfo(
        id="missing_information",
        title="Missing Required Field",
        subtitle="Loan sanction letter where the borrower's Account Number is omitted.",
        filename="HDFC_Missing_Account_Sanction_2026.pdf",
        expected_behavior="TrustDoc abstains on Account Number instead of fabricating a value; remaining fields verified.",
        category="Completeness / Abstention",
    ),
    SampleScenarioInfo(
        id="contradictory_sections",
        title="Contradictory Sections",
        subtitle="Disbursement advice where Section 1 and Section 2 list conflicting Account Numbers.",
        filename="ICICI_Contradictory_Account_Advice_2026.pdf",
        expected_behavior="TrustDoc detects the cross-section conflict, shows both source snippets, and abstains.",
        category="Consistency",
    ),
    SampleScenarioInfo(
        id="incorrect_total",
        title="Incorrect Arithmetic Total",
        subtitle="GST tax invoice whose printed Total Payable does not match line items + 18% GST.",
        filename="BharatTech_Incorrect_Total_Invoice_2026.pdf",
        expected_behavior="TrustDoc recalculates line items + GST (INR 53,100.00) and rejects the printed INR 58,100.00 total.",
        category="Arithmetic",
    ),
    SampleScenarioInfo(
        id="blurred_unreadable_scan",
        title="Blurred / Unreadable Scan",
        subtitle="Severely out-of-focus mobile scan image where visual quality fails readability thresholds.",
        filename="Blurred_Receipt_Scan_2026.png",
        expected_behavior="Readability check flags the page as UNREADABLE and abstains on all noisy extractions.",
        category="Readability / Abstention",
    ),
]

SCENARIO_MAP: Dict[str, SampleScenarioInfo] = {s.id: s for s in SCENARIOS}


def _render_structured_pdf(
    out_path: Path,
    org_name: str,
    doc_title: str,
    subtitle: str,
    sections: List[Tuple[str, List[str]]],
    footer_note: str,
) -> Path:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4

    # Header bar (clean light grey border box)
    page.draw_rect(fitz.Rect(40, 36, 555, 114), color=(0.82, 0.84, 0.87), fill=(0.97, 0.98, 0.99), width=0.8)
    page.insert_text((56, 62), org_name, fontsize=14, fontname="helv", color=(0.07, 0.09, 0.15))
    page.insert_text((56, 82), doc_title, fontsize=11, fontname="helv", color=(0.22, 0.25, 0.32))
    page.insert_text((56, 100), subtitle, fontsize=9, fontname="helv", color=(0.42, 0.45, 0.50))

    y = 142
    for heading, lines in sections:
        page.insert_text((44, y), heading.upper(), fontsize=9.5, fontname="helv", color=(0.30, 0.33, 0.40))
        page.draw_line(fitz.Point(44, y + 5), fitz.Point(551, y + 5), color=(0.86, 0.88, 0.90), width=0.6)
        y += 22
        for line in lines:
            page.insert_text((50, y), line, fontsize=10.5, fontname="helv", color=(0.10, 0.12, 0.16))
            y += 20
        y += 14

    # Footer
    page.draw_line(fitz.Point(40, 780), fitz.Point(555, 780), color=(0.86, 0.88, 0.90), width=0.6)
    page.insert_text((44, 798), footer_note, fontsize=8.5, fontname="helv", color=(0.45, 0.48, 0.52))

    doc.save(str(out_path))
    doc.close()
    return out_path


def _render_blurred_scan_png(out_path: Path) -> Path:
    img = Image.new("RGB", (900, 1200), color=(236, 236, 234))
    draw = ImageDraw.Draw(img)
    lines = [
        "STATE COMMERCIAL BANK - RECEIPT",
        "Applicant Name: Rajesh K. Verma",
        "Account Number: 394810293847",
        "Document ID: DOC-IND-88412",
        "Issue Date: 14/02/2026",
        "Total Amount: INR 42,500.00",
        "Address: Sector 18, Gurugram, Haryana",
    ]
    y = 140
    for line in lines:
        draw.text((90, y), line, fill=(135, 135, 135))
        y += 90
    # Apply heavy Gaussian blur to simulate unreadable out-of-focus scan
    blurred = img.filter(ImageFilter.GaussianBlur(radius=7.5))
    blurred.save(str(out_path), format="PNG")
    return out_path


def ensure_sample_file(scenario_id: str) -> Tuple[Path, str, SampleScenarioInfo]:
    if scenario_id not in SCENARIO_MAP:
        raise KeyError(f"Unknown sample scenario: {scenario_id}")
    info = SCENARIO_MAP[scenario_id]
    out_path = SAMPLES_DIR / info.filename

    if scenario_id == "clean_bank_statement":
        _render_structured_pdf(
            out_path,
            org_name="STATE BANK OF BHARAT (SYNTHETIC DEMO)",
            doc_title="Official Disbursement & Account Statement",
            subtitle="Branch: Mumbai Nariman Point | Digital Verification Copy",
            sections=[
                (
                    "1. Applicant & Account Details",
                    [
                        "Applicant Name: Aarav Mehta",
                        "Account Number: 401928374655",
                        "IFSC Code: SBIN0001428",
                        "Document ID: SBI-STMT-2026-8812",
                        "Issue Date: 18/02/2026",
                        "Address: 14 MG Road, Indiranagar, Bengaluru 560038",
                    ],
                ),
                (
                    "2. Itemized Disbursement Breakdown",
                    [
                        "1. Research Equipment Grant INR 35,000.00",
                        "2. Compute Credits Allocation INR 15,000.00",
                        "GST (18%): INR 9,000.00",
                    ],
                ),
                (
                    "3. Settlement Summary",
                    [
                        "Transaction Amount: INR 50,000.00",
                        "Total Payable: INR 59,000.00",
                    ],
                ),
            ],
            footer_note="Synthetic Indian financial document generated for TrustDoc AI verification testing.",
        )
        return out_path, "application/pdf", info

    if scenario_id == "missing_information":
        _render_structured_pdf(
            out_path,
            org_name="BHARAT RETAIL FINANCE CORP (SYNTHETIC DEMO)",
            doc_title="MSME Working Capital Sanction Advice",
            subtitle="Regional Credit Operations, Pune",
            sections=[
                (
                    "1. Borrower Identification",
                    [
                        "Applicant Name: Devika Kulkarni",
                        "Account Number: Not Provided",
                        "IFSC Code: HDFC0000240",
                        "Document ID: BRFC-LN-2026-3094",
                        "Issue Date: 11/02/2026",
                        "Address: Flat 402, Shivaji Nagar, Pune, Maharashtra 411005",
                    ],
                ),
                (
                    "2. Sanctioned Facility Breakdown",
                    [
                        "1. Working Capital Tranche INR 120,000.00",
                        "2. Processing & Stamp Charges INR 5,000.00",
                        "Total Amount: INR 125,000.00",
                    ],
                ),
            ],
            footer_note="Note: Account Number was omitted prior to issuance. Synthetic demo document.",
        )
        return out_path, "application/pdf", info

    if scenario_id == "contradictory_sections":
        _render_structured_pdf(
            out_path,
            org_name="NATIONAL INDUSTRIAL BANK (SYNTHETIC DEMO)",
            doc_title="NEFT/RTGS Disbursement & Verification Advice",
            subtitle="Central Settlement Desk, New Delhi",
            sections=[
                (
                    "1. Header Borrower Record",
                    [
                        "Applicant Name: Priya Nair",
                        "Account Number: 401928374655",
                        "IFSC Code: ICIC0000104",
                        "Document ID: NIB-ADV-2026-7741",
                        "Issue Date: 15/02/2026",
                        "Address: 22 Golf Course Road, Sector 42, Gurugram 122002",
                    ],
                ),
                (
                    "2. Itemized Credit Schedule",
                    [
                        "1. Vendor Milestone Payment INR 64,000.00",
                        "2. Documentation Reimbursement INR 6,000.00",
                        "Total Payable: INR 70,000.00",
                    ],
                ),
                (
                    "3. Settlement Mandate & Audit Footer",
                    [
                        "Declared Name: Priya Nair",
                        "Disbursement Account: 401928379911",
                        "Authorised Signatory: Automated Settlement Engine",
                    ],
                ),
            ],
            footer_note="Notice: Section 1 and Section 3 contain conflicting account numbers for conflict-detection testing.",
        )
        return out_path, "application/pdf", info

    if scenario_id == "incorrect_total":
        _render_structured_pdf(
            out_path,
            org_name="BHARATTECH ADVISORY SERVICES PVT LTD (SYNTHETIC DEMO)",
            doc_title="GST Tax Invoice (Original for Recipient)",
            subtitle="GSTIN: 27AABCB1234F1Z5 | Place of Supply: Maharashtra",
            sections=[
                (
                    "1. Billing & Client Reference",
                    [
                        "Applicant Name: Vikram Joshi",
                        "Account Number: 50200041982736",
                        "IFSC Code: HDFC0000240",
                        "Document ID: GST-INV-2026-4419",
                        "Issue Date: 19/02/2026",
                        "Address: Plot 88, Baner Road, Pune, Maharashtra 411045",
                    ],
                ),
                (
                    "2. Tax Invoice Line Items",
                    [
                        "1. Cloud Infrastructure Audit INR 30,000.00",
                        "2. Compliance & Security Advisory INR 15,000.00",
                        "GST (18%): INR 8,100.00",
                    ],
                ),
                (
                    "3. Invoice Total (Printed)",
                    [
                        "Transaction Amount: INR 45,000.00",
                        "Total Payable: INR 58,100.00",
                    ],
                ),
            ],
            footer_note="Synthetic invoice containing a deliberate INR 5,000.00 arithmetic discrepancy for TrustDoc verification.",
        )
        return out_path, "application/pdf", info

    # blurred_unreadable_scan
    _render_blurred_scan_png(out_path)
    return out_path, "image/png", info
