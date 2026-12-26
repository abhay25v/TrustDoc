import type { CategoryBreakdown, SystemMetrics } from "@/lib/types";

interface ComparisonRow {
  label: string;
  baseline: number;
  proposed: number;
  lowerIsBetter?: boolean;
}

export function EvaluationCharts({
  baseline,
  proposed,
  categories,
}: {
  baseline: SystemMetrics;
  proposed: SystemMetrics;
  categories: CategoryBreakdown[];
}) {
  const rows: ComparisonRow[] = [
    {
      label: "Field Extraction Accuracy",
      baseline: baseline.field_extraction_accuracy,
      proposed: proposed.field_extraction_accuracy,
    },
    {
      label: "Unsupported Answer Rate (lower is better)",
      baseline: baseline.unsupported_answer_rate,
      proposed: proposed.unsupported_answer_rate,
      lowerIsBetter: true,
    },
    {
      label: "Error Detection Rate",
      baseline: baseline.error_detection_rate,
      proposed: proposed.error_detection_rate,
    },
    {
      label: "Correct Abstention Rate",
      baseline: baseline.correct_abstention_rate,
      proposed: proposed.correct_abstention_rate,
    },
    {
      label: "False Rejection Rate (lower is better)",
      baseline: baseline.false_rejection_rate,
      proposed: proposed.false_rejection_rate,
      lowerIsBetter: true,
    },
    {
      label: "Verification Coverage",
      baseline: baseline.verification_coverage,
      proposed: proposed.verification_coverage,
    },
  ];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
      {/* Chart 1: Side-by-side Core Metrics */}
      <div className="rounded-lg border border-gray-200 bg-white p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-gray-900">
            Baseline vs. TrustDoc Core Metrics (%)
          </h3>
          <div className="flex items-center gap-3 text-xs text-gray-600">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-xs bg-gray-300 inline-block" />
              Baseline
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-xs bg-gray-900 inline-block" />
              TrustDoc
            </span>
          </div>
        </div>

        <div className="space-y-4">
          {rows.map((r) => (
            <div key={r.label} className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-gray-700">{r.label}</span>
                <span className="font-mono text-gray-600">
                  {r.baseline.toFixed(1)}% &rarr;{" "}
                  <strong className="text-gray-900">
                    {r.proposed.toFixed(1)}%
                  </strong>
                </span>
              </div>
              <div className="space-y-1">
                <div className="h-2 w-full rounded-xs bg-gray-100 overflow-hidden">
                  <div
                    className="h-full bg-gray-400"
                    style={{ width: `${Math.min(100, Math.max(0, r.baseline))}%` }}
                  />
                </div>
                <div className="h-2 w-full rounded-xs bg-gray-100 overflow-hidden">
                  <div
                    className={`h-full ${
                      r.lowerIsBetter ? "bg-emerald-600" : "bg-gray-900"
                    }`}
                    style={{ width: `${Math.min(100, Math.max(0, r.proposed))}%` }}
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Chart 2: Reliability by Failure Category */}
      <div className="rounded-lg border border-gray-200 bg-white p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-gray-900">
            Reliability Accuracy by Test Category (%)
          </h3>
          <span className="text-xs text-gray-500">N = 52 cases</span>
        </div>

        <div className="space-y-4">
          {categories.map((cat) => (
            <div key={cat.category} className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-gray-700">
                  {cat.label}{" "}
                  <span className="text-gray-400 font-normal">
                    (n={cat.total_cases})
                  </span>
                </span>
                <span className="font-mono text-gray-600">
                  {cat.baseline_accuracy.toFixed(0)}% &rarr;{" "}
                  <strong className="text-gray-900">
                    {cat.proposed_accuracy.toFixed(0)}%
                  </strong>
                </span>
              </div>
              <div className="space-y-1">
                <div className="h-2 w-full rounded-xs bg-gray-100 overflow-hidden">
                  <div
                    className="h-full bg-gray-400"
                    style={{
                      width: `${Math.min(100, Math.max(0, cat.baseline_accuracy))}%`,
                    }}
                  />
                </div>
                <div className="h-2 w-full rounded-xs bg-gray-100 overflow-hidden">
                  <div
                    className="h-full bg-emerald-700"
                    style={{
                      width: `${Math.min(100, Math.max(0, cat.proposed_accuracy))}%`,
                    }}
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
