from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.evaluation.runner import run_benchmark_evaluation
from app.main import app


def test_benchmark_evaluation_reproducible() -> None:
    report = run_benchmark_evaluation()
    assert report.benchmark_size == 52
    assert report.baseline.verification_coverage == 0.0
    assert report.proposed.verification_coverage == 100.0
    # TrustDoc must dramatically reduce unsupported answers and detect errors without rejecting clean fields
    assert report.proposed.unsupported_answer_rate < report.baseline.unsupported_answer_rate
    assert report.proposed.error_detection_rate > 90.0
    assert report.proposed.false_rejection_rate == 0.0


def test_end_to_end_scenarios_via_api() -> None:
    with TestClient(app) as client:
        # Health & Dashboard
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        dash = client.get("/api/dashboard")
        assert dash.status_code == 200
        assert dash.json()["documents_processed"] >= 4

        # Scenario 1: Clean document -> all fields VERIFIED
        r_clean = client.post("/api/samples/clean_bank_statement/run")
        assert r_clean.status_code == 200
        d_clean = r_clean.json()
        assert d_clean["overall_status"] == "VERIFIED"
        assert d_clean["arithmetic_summary"]["passed"] is True
        assert d_clean["demo_mode"] is True

        # Scenario 2: Missing information -> Account Number ABSTAINED
        r_missing = client.post("/api/samples/missing_information/run")
        assert r_missing.status_code == 200
        d_missing = r_missing.json()
        acct = next(f for f in d_missing["fields"] if f["field_name"] == "account_number")
        assert acct["status"] == "ABSTAINED"
        assert acct["verified_value"] is None

        # Scenario 3: Contradictory sections -> Account Number ABSTAINED with 2 conflicting snippets
        r_contra = client.post("/api/samples/contradictory_sections/run")
        assert r_contra.status_code == 200
        d_contra = r_contra.json()
        acct_c = next(f for f in d_contra["fields"] if f["field_name"] == "account_number")
        assert acct_c["status"] == "ABSTAINED"
        assert len(acct_c["secondary_evidence"]) >= 2

        # Scenario 4: Incorrect arithmetic total -> Total Amount REJECTED
        r_arith = client.post("/api/samples/incorrect_total/run")
        assert r_arith.status_code == 200
        d_arith = r_arith.json()
        tot = next(f for f in d_arith["fields"] if f["field_name"] == "total_amount")
        assert tot["status"] == "REJECTED"
        assert d_arith["arithmetic_summary"]["passed"] is False
        assert d_arith["arithmetic_summary"]["discrepancy"] == 5000.0

        # Scenario 5: Blurred scan -> UNREADABLE + ABSTAINED
        r_blur = client.post("/api/samples/blurred_unreadable_scan/run")
        assert r_blur.status_code == 200
        d_blur = r_blur.json()
        assert d_blur["pages"][0]["readability_status"] == "UNREADABLE"
        assert all(f["status"] == "ABSTAINED" for f in d_blur["fields"])

        # Evaluations endpoint & CSV export
        eval_res = client.get("/api/evaluations")
        assert eval_res.status_code == 200
        assert eval_res.json()["benchmark_size"] == 52

        csv_res = client.get("/api/evaluations/export?format=csv")
        assert csv_res.status_code == 200
        assert "case_id,category" in csv_res.text
