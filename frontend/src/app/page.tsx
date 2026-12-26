"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  CircleSlash,
  FileText,
  Upload,
} from "lucide-react";
import { StatusBadge } from "@/components/StatusBadge";
import { formatDateTime, getDashboard } from "@/lib/api";
import type { DashboardOverview } from "@/lib/types";

export default function OverviewPage() {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    getDashboard()
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active)
          setError(
            err instanceof Error
              ? err.message
              : "Could not connect to TrustDoc backend."
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 border-b border-gray-200 pb-5">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-gray-900">
            Document Reliability Dashboard
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Extract, verify and evaluate AI-generated document intelligence.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Link
            href="/evaluations"
            className="inline-flex items-center gap-1.5 rounded-md border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
          >
            <span>View Benchmark</span>
          </Link>
          <Link
            href="/documents"
            className="inline-flex items-center gap-1.5 rounded-md border border-gray-900 bg-gray-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-gray-800"
          >
            <Upload className="h-3.5 w-3.5" />
            <span>Upload / Run Sample</span>
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error} — Ensure the FastAPI backend is running on{" "}
          <code className="font-mono text-xs">http://127.0.0.1:8000</code>.
        </div>
      )}

      {/* Four Compact Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Documents processed"
          value={loading ? "—" : String(data?.documents_processed ?? 0)}
          icon={FileText}
        />
        <MetricCard
          label="Fields verified"
          value={loading ? "—" : String(data?.fields_verified ?? 0)}
          icon={CheckCircle2}
          tone="emerald"
        />
        <MetricCard
          label="Issues detected"
          value={loading ? "—" : String(data?.issues_detected ?? 0)}
          icon={AlertTriangle}
          tone="amber"
        />
        <MetricCard
          label="Abstentions"
          value={loading ? "—" : String(data?.abstentions ?? 0)}
          icon={CircleSlash}
          tone="slate"
        />
      </div>

      {/* Recent Documents Table */}
      <div className="rounded-lg border border-gray-200 bg-white overflow-hidden">
        <div className="px-5 py-3.5 border-b border-gray-200 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-gray-900">
              Recent Documents
            </h2>
            <p className="text-xs text-gray-500 mt-0.5">
              Click any document to inspect source evidence, validation checks,
              and abstention reasons.
            </p>
          </div>
          <Link
            href="/documents"
            className="text-xs font-medium text-gray-700 hover:text-gray-900 inline-flex items-center gap-1"
          >
            <span>All documents</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50/70 text-[11px] font-medium uppercase tracking-wider text-gray-500">
                <th className="py-2.5 px-5">Document name</th>
                <th className="py-2.5 px-4">Processing date</th>
                <th className="py-2.5 px-4 text-right">Fields extracted</th>
                <th className="py-2.5 px-4 text-right">Verified fields</th>
                <th className="py-2.5 px-4 text-right">Issues</th>
                <th className="py-2.5 px-5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 text-sm">
              {loading ? (
                <tr>
                  <td
                    colSpan={6}
                    className="py-8 text-center text-xs text-gray-500"
                  >
                    Loading dashboard...
                  </td>
                </tr>
              ) : !data || data.recent_documents.length === 0 ? (
                <tr>
                  <td
                    colSpan={6}
                    className="py-8 text-center text-xs text-gray-500"
                  >
                    No documents processed yet. Upload a document or run a
                    sample scenario.
                  </td>
                </tr>
              ) : (
                data.recent_documents.map((doc) => (
                  <tr
                    key={doc.id}
                    className="hover:bg-gray-50/80 transition-colors"
                  >
                    <td className="py-3 px-5">
                      <Link
                        href={`/documents/${doc.id}`}
                        className="font-medium text-gray-900 hover:underline block"
                      >
                        {doc.filename}
                      </Link>
                      <span className="text-xs text-gray-500">
                        {doc.document_type}
                        {doc.demo_mode ? " · Demo Mode" : ""}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-xs text-gray-600 whitespace-nowrap">
                      {formatDateTime(doc.created_at)}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-xs text-gray-700">
                      {doc.counts.total}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-xs text-emerald-700">
                      {doc.counts.verified}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-xs text-gray-700">
                      {doc.issues_count}
                    </td>
                    <td className="py-3 px-5">
                      <StatusBadge status={doc.overall_status} />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function MetricCard({
  label,
  value,
  icon: Icon,
  tone = "neutral",
}: {
  label: string;
  value: string;
  icon: typeof FileText;
  tone?: "neutral" | "emerald" | "amber" | "slate";
}) {
  const iconTone = {
    neutral: "text-gray-600",
    emerald: "text-emerald-700",
    amber: "text-amber-700",
    slate: "text-slate-600",
  }[tone];

  return (
    <div className="rounded-lg border border-gray-200 bg-white px-4 py-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-gray-500">{label}</span>
        <Icon className={`h-4 w-4 ${iconTone}`} />
      </div>
      <div className="mt-2 text-2xl font-semibold tracking-tight text-gray-900 font-mono">
        {value}
      </div>
    </div>
  );
}
