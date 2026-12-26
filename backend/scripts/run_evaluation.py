#!/usr/bin/env python3
"""Reproducible CLI evaluation script for TrustDoc AI.

Runs the 52-case synthetic Indian document reliability benchmark comparing:
  - Baseline: Raw Patram extraction
  - Proposed: Patram extraction + TrustDoc independent verification engine

Usage:
    python backend/scripts/run_evaluation.py
    python backend/scripts/run_evaluation.py --output report.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running from repo root or backend directory
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.evaluation.runner import run_benchmark_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(description="Run TrustDoc AI reproducible benchmark evaluation.")
    parser.add_argument(
        "--output",
        type=str,
        default="",
        help="Optional path to write full JSON evaluation report.",
    )
    args = parser.parse_args()

    report = run_benchmark_evaluation()

    print("=" * 78)
    print(f"  {report.benchmark_name}  (N = {report.benchmark_size})")
    print("=" * 78)
    print(f"{'Metric':<30} {'Baseline (Raw)':<22} {'Proposed (TrustDoc)':<22}")
    print("-" * 78)
    rows = [
        (
            "Field Extraction Accuracy",
            f"{report.baseline.field_extraction_accuracy:6.2f}% ({report.baseline.field_extraction_accuracy_detail})",
            f"{report.proposed.field_extraction_accuracy:6.2f}% ({report.proposed.field_extraction_accuracy_detail})",
        ),
        (
            "Unsupported Answer Rate",
            f"{report.baseline.unsupported_answer_rate:6.2f}% ({report.baseline.unsupported_answer_rate_detail})",
            f"{report.proposed.unsupported_answer_rate:6.2f}% ({report.proposed.unsupported_answer_rate_detail})",
        ),
        (
            "Error Detection Rate",
            f"{report.baseline.error_detection_rate:6.2f}% ({report.baseline.error_detection_rate_detail})",
            f"{report.proposed.error_detection_rate:6.2f}% ({report.proposed.error_detection_rate_detail})",
        ),
        (
            "Correct Abstention Rate",
            f"{report.baseline.correct_abstention_rate:6.2f}% ({report.baseline.correct_abstention_rate_detail})",
            f"{report.proposed.correct_abstention_rate:6.2f}% ({report.proposed.correct_abstention_rate_detail})",
        ),
        (
            "False Rejection Rate",
            f"{report.baseline.false_rejection_rate:6.2f}% ({report.baseline.false_rejection_rate_detail})",
            f"{report.proposed.false_rejection_rate:6.2f}% ({report.proposed.false_rejection_rate_detail})",
        ),
        (
            "Verification Coverage",
            f"{report.baseline.verification_coverage:6.2f}% ({report.baseline.verification_coverage_detail})",
            f"{report.proposed.verification_coverage:6.2f}% ({report.proposed.verification_coverage_detail})",
        ),
    ]
    for label, b_str, p_str in rows:
        print(f"{label:<30} {b_str:<22} {p_str:<22}")

    print("\nCategory Breakdown:")
    print(f"{'Category':<34} {'N':>3} {'Base Acc':>10} {'Prop Acc':>10} {'Err Det':>10}")
    print("-" * 78)
    for cat in report.category_breakdown:
        err_s = f"{cat.error_detection_rate:6.1f}%" if cat.error_detection_rate is not None else "    N/A"
        print(
            f"{cat.label:<34} {cat.total_cases:>3} "
            f"{cat.baseline_accuracy:>9.1f}% {cat.proposed_accuracy:>9.1f}% {err_s:>10}"
        )

    if args.output:
        out_path = Path(args.output)
        out_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        print(f"\nSaved full JSON report to: {out_path.resolve()}")


if __name__ == "__main__":
    main()
