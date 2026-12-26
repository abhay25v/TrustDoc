"use client";

import { useEffect, useMemo, useState } from "react";
import { Download, Terminal } from "lucide-react";
import { EvaluationCharts } from "@/components/EvaluationCharts";
import { StatusBadge } from "@/components/StatusBadge";
import { getEvaluationExportUrl, getEvaluations } from "@/lib/api";
import type { EvaluationReport } from "@/lib/types";

export default function EvaluationsPage() {
  const [report, setReport] = useState<EvaluationReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState<string>("ALL");

  useEffect(() => {
    let active = true;
    getEvaluations()
      .then((res) => {
        if (active) setReport(res);
      })
      .catch((err) => {
        if (active)
          setError(
            err instanceof Error
              ? err.message
              : "Failed to run evaluation benchmark."
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filteredCases = useMemo(() => {
    if (!report) return [];
    if (categoryFilter === "ALL") return report.cases;
    return report.cases.filter((c) => c.category === categoryFilter);
  }, [report, categoryFilter]);

  if (loading) {
    return (
      <div className="py-12 text-center text-sm text-gray-500">
        Running 52-case reproducible reliability benchmark...
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
        {error || "Could not load evaluation report."}
      </div>
    );
  }

  const metricPairs = [
    {
      label: "Field Extraction Accuracy",
      baseVal: `${report.baseline.field_extraction_accuracy.toFixed(1)}%`,
      baseDetail: report.baseline.field_extraction_accuracy_detail,
      propVal: `${report.proposed.field_extraction_accuracy.toFixed(1)}%`,
      propDetail: report.proposed.field_extraction_accuracy_detail,
    },
    {
      label: "Unsupported Answer Rate",
      baseVal: `${report.baseline.unsupported_answer_rate.toFixed(1)}%`,
      baseDetail: report.baseline.unsupported_answer_rate_detail,
      propVal: `${report.proposed.unsupported_answer_rate.toFixed(1)}%`,
      propDetail: report.proposed.unsupported_answer_rate_detail,
      note: "Lower is better",
    },
    {
      label: "Error Detection Rate",
      baseVal: `${report.baseline.error_detection_rate.toFixed(1)}%`,
      baseDetail: report.baseline.error_detection_rate_detail,
      propVal: `${report.proposed.error_detection_rate.toFixed(1)}%`,
      propDetail: report.proposed.error_detection_rate_detail,
    },
    {
      label: "Correct Abstention Rate",
      baseVal: `${report.baseline.correct_abstention_rate.toFixed(1)}%`,
      baseDetail: report.baseline.correct_abstention_rate_detail,
      propVal: `${report.proposed.correct_abstention_rate.toFixed(1)}%`,
      propDetail: report.proposed.correct_abstention_rate_detail,
    },
    {
      label: "False Rejection Rate",
      baseVal: `${report.baseline.false_rejection_rate.toFixed(1)}%`,
      baseDetail: report.baseline.false_rejection_rate_detail,
      propVal: `${report.proposed.false_rejection_rate.toFixed(1)}%`,
      propDetail: report.proposed.false_rejection_rate_detail,
      note: "Lower is better",
    },
    {
      label: "Verification Coverage",
      baseVal: `${report.baseline.verification_coverage.toFixed(1)}%`,
      baseDetail: report.baseline.verification_coverage_detail,
      propVal: `${report.proposed.verification_coverage.toFixed(1)}%`,
      propDetail: report.proposed.verification_coverage_detail,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 border-b border-gray-200 pb-5">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-gray-900">
            Reliability Evaluation Benchmark
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            {report.benchmark_name} ({report.benchmark_size} cases) — Baseline
            raw extraction vs. TrustDoc independent verification.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <a
            href={getEvaluationExportUrl("csv")}
            className="inline-flex items-center gap-1.5 rounded-md border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Export CSV</span>
          </a>
          <a
            href={getEvaluationExportUrl("json")}
            className="inline-flex items-center gap-1.5 rounded-md border border-gray-900 bg-gray-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-gray-800"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Export JSON</span>
          </a>
        </div>
      </div>

      {/* Side-by-Side Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {metricPairs.map((m) => (
          <div
            key={m.label}
            className="rounded-lg border border-gray-200 bg-white p-4 space-y-3"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-gray-900">
                {m.label}
              </span>
              {m.note && (
                <span className="text-[10px] text-gray-500 border border-gray-200 rounded px-1.5 py-0.5 bg-gray-50">
                  {m.note}
                </span>
              )}
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1">
              <div className="rounded border border-gray-200 bg-gray-50/70 p-2.5">
                <div className="text-[11px] text-gray-500">Baseline (Raw)</div>
                <div className="mt-1 text-lg font-semibold font-mono text-gray-700">
                  {m.baseVal}
                </div>
                <div className="text-[11px] text-gray-500 font-mono mt-0.5">
                  {m.baseDetail}
                </div>
              </div>
              <div className="rounded border border-gray-900 bg-white p-2.5">
                <div className="text-[11px] text-gray-700 font-medium">
                  Proposed (TrustDoc)
                </div>
                <div className="mt-1 text-lg font-semibold font-mono text-gray-900">
                  {m.propVal}
                </div>
                <div className="text-[11px] text-gray-500 font-mono mt-0.5">
                  {m.propDetail}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Comparison Charts */}
      <EvaluationCharts
        baseline={report.baseline}
        proposed={report.proposed}
        categories={report.category_breakdown}
      />

      {/* Test-Case Breakdown Table */}
      <div className="rounded-lg border border-gray-200 bg-white overflow-hidden">
        <div className="px-5 py-3.5 border-b border-gray-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-gray-900">
              Test-Case Breakdown ({filteredCases.length} shown)
            </h2>
            <p className="text-xs text-gray-500 mt-0.5">
              Every case is executed live through the deterministic verification
              engine with ground-truth labels held strictly separate.
            </p>
          </div>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            aria-label="Filter test cases by category"
            className="rounded-md border border-gray-300 bg-white px-2.5 py-1.5 text-xs text-gray-700"
          >
            <option value="ALL">All categories ({report.benchmark_size})</option>
            {report.category_breakdown.map((cat) => (
              <option key={cat.category} value={cat.category}>
                {cat.label} ({cat.total_cases})
              </option>
            ))}
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50/70 text-[11px] font-medium uppercase tracking-wider text-gray-500">
                <th className="py-2.5 px-4">Case</th>
                <th className="py-2.5 px-3">Category</th>
                <th className="py-2.5 px-3">Field</th>
                <th className="py-2.5 px-3">Ground Truth</th>
                <th className="py-2.5 px-3">Baseline (Raw)</th>
                <th className="py-2.5 px-3">TrustDoc Decision</th>
                <th className="py-2.5 px-4">Reason</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 text-xs">
              {filteredCases.map((c) => (
                <tr key={c.case_id} className="hover:bg-gray-50/60">
                  <td className="py-2.5 px-4 font-mono font-medium text-gray-900 whitespace-nowrap">
                    {c.case_id}
                  </td>
                  <td className="py-2.5 px-3 text-gray-600 whitespace-nowrap">
                    {c.category.replace(/_/g, " ")}
                  </td>
                  <td className="py-2.5 px-3 text-gray-700 whitespace-nowrap">
                    {c.field_label}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-gray-700">
                    {c.ground_truth ?? (
                      <span className="italic text-gray-400">Unanswerable</span>
                    )}
                  </td>
                  <td className="py-2.5 px-3 font-mono">
                    <span
                      className={
                        c.baseline_unsupported
                          ? "text-red-700"
                          : "text-gray-700"
                      }
                    >
                      {c.baseline_output ?? "null"}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 whitespace-nowrap">
                    <StatusBadge status={c.proposed_status} />
                  </td>
                  <td className="py-2.5 px-4 text-gray-600 max-w-md">
                    {c.reason}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Methodology & Reproducibility */}
      <div className="rounded-lg border border-gray-200 bg-gray-50/60 p-5 space-y-4">
        <h2 className="text-sm font-semibold text-gray-900">
          Evaluation Methodology &amp; Reproducibility
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs text-gray-700 leading-relaxed">
          <div>
            <div className="font-semibold text-gray-900 mb-1">
              Benchmark Design
            </div>
            <p>{report.methodology.benchmark_design}</p>
          </div>
          <div>
            <div className="font-semibold text-gray-900 mb-1">
              Ground-Truth Separation
            </div>
            <p>{report.methodology.separation_of_concerns}</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 pt-2 border-t border-gray-200">
          {Object.entries(report.methodology.metric_definitions).map(
            ([name, desc]) => (
              <div
                key={name}
                className="rounded border border-gray-200 bg-white p-3 text-xs"
              >
                <div className="font-semibold text-gray-900">{name}</div>
                <p className="text-gray-600 mt-1 leading-relaxed">{desc}</p>
              </div>
            )
          )}
        </div>

        <div className="rounded-md border border-gray-200 bg-white px-3.5 py-2.5 flex items-center gap-2 text-xs font-mono text-gray-800">
          <Terminal className="h-3.5 w-3.5 text-gray-500 shrink-0" />
          <span>{report.methodology.reproducibility_command}</span>
        </div>
      </div>
    </div>
  );
}
