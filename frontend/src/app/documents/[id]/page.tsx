"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  Calculator,
  Check,
  Download,
  FileSearch,
  X,
} from "lucide-react";
import { DocumentViewer } from "@/components/DocumentViewer";
import { StatusBadge } from "@/components/StatusBadge";
import {
  formatBytes,
  formatDateTime,
  getDocumentDetail,
  getDocumentReportUrl,
} from "@/lib/api";
import type { DocumentDetail, VerificationStatus } from "@/lib/types";

type FilterValue = "ALL" | VerificationStatus;

export default function DocumentDetailPage() {
  const params = useParams<{ id: string }>();
  const docId = params?.id;

  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterValue>("ALL");
  const [selectedField, setSelectedField] = useState<string | null>(null);

  useEffect(() => {
    if (!docId) return;
    let active = true;
    getDocumentDetail(docId)
      .then((res) => {
        if (active) {
          setDoc(res);
          setSelectedField(res.fields[0]?.field_name ?? null);
        }
      })
      .catch((err) => {
        if (active)
          setError(
            err instanceof Error ? err.message : "Failed to load document."
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [docId]);

  const filteredFields = useMemo(() => {
    if (!doc) return [];
    if (filter === "ALL") return doc.fields;
    return doc.fields.filter((f) => f.status === filter);
  }, [doc, filter]);

  if (loading) {
    return (
      <div className="py-12 text-center text-sm text-gray-500">
        Loading verification report...
      </div>
    );
  }

  if (error || !doc) {
    return (
      <div className="space-y-4">
        <Link
          href="/documents"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-600 hover:text-gray-900"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to Documents</span>
        </Link>
        <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error || "Document not found."}
        </div>
      </div>
    );
  }

  const filterTabs: Array<{ key: FilterValue; label: string; count: number }> = [
    { key: "ALL", label: "All fields", count: doc.counts.total },
    { key: "VERIFIED", label: "Verified", count: doc.counts.verified },
    { key: "NEEDS_REVIEW", label: "Needs review", count: doc.counts.needs_review },
    { key: "REJECTED", label: "Rejected", count: doc.counts.rejected },
    { key: "ABSTAINED", label: "Abstained", count: doc.counts.abstained },
  ];

  return (
    <div className="space-y-5">
      {/* Top Breadcrumb + Header */}
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4 border-b border-gray-200 pb-5">
        <div>
          <Link
            href="/documents"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-500 hover:text-gray-900 mb-2"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span>Documents</span>
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-lg font-semibold tracking-tight text-gray-900">
              {doc.filename}
            </h1>
            <StatusBadge status={doc.overall_status} />
          </div>
          <p className="text-xs text-gray-500 mt-1">
            {doc.document_type} · {doc.file_type} · {formatBytes(doc.file_size)}{" "}
            · Processed {formatDateTime(doc.created_at)}
          </p>
        </div>

        <a
          href={getDocumentReportUrl(doc.id)}
          className="inline-flex items-center gap-1.5 rounded-md border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50 self-start"
        >
          <Download className="h-3.5 w-3.5" />
          <span>Export JSON Report</span>
        </a>
      </div>

      {/* Summary Banner */}
      <div className="rounded-md border border-gray-200 bg-gray-50/70 px-4 py-3 text-xs text-gray-700 flex flex-wrap items-center justify-between gap-2">
        <span>{doc.verification_summary}</span>
        <span className="font-mono text-[11px] text-gray-500">
          Verified: {doc.counts.verified} · Review: {doc.counts.needs_review} ·
          Rejected: {doc.counts.rejected} · Abstained: {doc.counts.abstained}
        </span>
      </div>

      {/* Two-Column Detail Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Original Document Preview + Arithmetic Summary */}
        <div className="lg:col-span-5 space-y-4">
          <DocumentViewer
            pages={doc.pages}
            fields={doc.fields}
            selectedFieldName={selectedField}
            onSelectField={(name) => setSelectedField(name)}
          />

          {doc.arithmetic_summary.applicable && (
            <div className="rounded-lg border border-gray-200 bg-white p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-gray-900">
                  <Calculator className="h-4 w-4 text-gray-600" />
                  <span>Arithmetic Cross-Check</span>
                </div>
                <span
                  className={`text-xs font-medium px-2 py-0.5 rounded border ${
                    doc.arithmetic_summary.passed
                      ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                      : "bg-red-50 text-red-800 border-red-200"
                  }`}
                >
                  {doc.arithmetic_summary.passed ? "Matched" : "Mismatch"}
                </span>
              </div>

              <div className="text-xs text-gray-600 leading-relaxed">
                {doc.arithmetic_summary.message}
              </div>

              <div className="border-t border-gray-200 pt-2 space-y-1 text-xs">
                {doc.line_items.map((item, i) => (
                  <div
                    key={`${item.description}-${i}`}
                    className="flex items-center justify-between text-gray-600"
                  >
                    <span className="truncate pr-2">{item.description}</span>
                    <span className="font-mono">
                      INR {item.amount.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                    </span>
                  </div>
                ))}
                {doc.arithmetic_summary.tax_or_fees !== null &&
                  doc.arithmetic_summary.tax_or_fees > 0 && (
                    <div className="flex items-center justify-between text-gray-600">
                      <span>Taxes &amp; Fees</span>
                      <span className="font-mono">
                        INR{" "}
                        {doc.arithmetic_summary.tax_or_fees.toLocaleString("en-IN", {
                          minimumFractionDigits: 2,
                        })}
                      </span>
                    </div>
                  )}
                <div className="flex items-center justify-between font-medium text-gray-900 border-t border-gray-200 pt-1.5 mt-1.5">
                  <span>Recalculated Total</span>
                  <span className="font-mono">
                    INR{" "}
                    {(doc.arithmetic_summary.calculated_total ?? 0).toLocaleString(
                      "en-IN",
                      { minimumFractionDigits: 2 }
                    )}
                  </span>
                </div>
                <div className="flex items-center justify-between text-gray-700">
                  <span>Extracted Total</span>
                  <span className="font-mono">
                    {doc.arithmetic_summary.extracted_total !== null
                      ? `INR ${doc.arithmetic_summary.extracted_total.toLocaleString(
                          "en-IN",
                          { minimumFractionDigits: 2 }
                        )}`
                      : "Missing"}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right: Extracted Fields & Verification Decisions */}
        <div className="lg:col-span-7 space-y-4">
          {/* Filter Bar */}
          <div
            className="flex flex-wrap items-center gap-1.5 border-b border-gray-200 pb-3"
            role="tablist"
            aria-label="Filter fields by verification status"
          >
            {filterTabs.map((tab) => {
              const active = filter === tab.key;
              return (
                <button
                  key={tab.key}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setFilter(tab.key)}
                  className={`rounded-md px-2.5 py-1.5 text-xs font-medium border transition-colors ${
                    active
                      ? "bg-gray-900 text-white border-gray-900"
                      : "bg-white text-gray-600 border-gray-200 hover:bg-gray-50"
                  }`}
                >
                  {tab.label}{" "}
                  <span
                    className={`ml-1 font-mono ${
                      active ? "text-gray-300" : "text-gray-400"
                    }`}
                  >
                    {tab.count}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Field Cards */}
          {filteredFields.length === 0 ? (
            <div className="rounded-lg border border-gray-200 bg-gray-50 p-6 text-center text-xs text-gray-500">
              No fields match the selected status filter.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredFields.map((field) => {
                const isSelected = selectedField === field.field_name;
                return (
                  <div
                    key={field.field_name}
                    onClick={() => setSelectedField(field.field_name)}
                    className={`rounded-lg border bg-white p-4 cursor-pointer transition-colors ${
                      isSelected
                        ? "border-gray-900 ring-1 ring-gray-900"
                        : "border-gray-200 hover:border-gray-300"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="text-xs font-medium text-gray-500">
                          {field.field_label}
                        </div>
                        <div className="mt-1 text-sm font-semibold text-gray-900">
                          {field.verified_value !== null ? (
                            field.verified_value
                          ) : (
                            <span className="text-slate-600 italic font-normal">
                              {field.status === "ABSTAINED"
                                ? "Abstained — value withheld"
                                : "Rejected — value withheld"}
                            </span>
                          )}
                        </div>
                        {field.verified_value === null && field.raw_value && (
                          <div className="mt-0.5 text-xs text-gray-500">
                            Raw model proposal:{" "}
                            <span className="font-mono line-through text-gray-600">
                              {field.raw_value}
                            </span>
                          </div>
                        )}
                      </div>

                      <div className="flex flex-col items-end gap-1">
                        <StatusBadge status={field.status} />
                        {field.confidence !== null && (
                          <span className="text-[11px] font-mono text-gray-500">
                            Calibrated conf: {(field.confidence * 100).toFixed(0)}%
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Validation Reason */}
                    <div className="mt-3 text-xs text-gray-700 leading-relaxed">
                      <span className="font-medium text-gray-900">Reason: </span>
                      {field.reason}
                    </div>

                    {/* Source Evidence Snippet */}
                    {field.evidence && (
                      <div className="mt-2.5 rounded border border-gray-200 bg-gray-50 px-3 py-2 text-xs">
                        <div className="flex items-center justify-between text-[11px] text-gray-500 mb-1">
                          <span className="inline-flex items-center gap-1 font-medium text-gray-700">
                            <FileSearch className="h-3 w-3" />
                            Source Evidence (Page {field.evidence.page})
                          </span>
                          <span className="font-mono uppercase">
                            {field.evidence.match_type} (
                            {field.evidence.match_score.toFixed(2)})
                          </span>
                        </div>
                        <div className="font-mono text-[11px] text-gray-800 break-words">
                          &ldquo;{field.evidence.snippet}&rdquo;
                        </div>
                      </div>
                    )}

                    {/* Secondary Conflicting Evidence */}
                    {field.secondary_evidence.length > 0 && (
                      <div className="mt-2 rounded border border-red-200 bg-red-50/50 px-3 py-2 text-xs space-y-1">
                        <div className="text-[11px] font-medium text-red-800">
                          Conflicting Source Occurrences Detected:
                        </div>
                        {field.secondary_evidence.map((sec, idx) => (
                          <div
                            key={idx}
                            className="font-mono text-[11px] text-red-900"
                          >
                            Page {sec.page}: &ldquo;{sec.snippet}&rdquo;
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Deterministic Checks Summary */}
                    <div className="mt-3 pt-2.5 border-t border-gray-100 flex flex-wrap gap-1.5">
                      {field.checks.map((chk) => (
                        <span
                          key={chk.check_name}
                          title={chk.message}
                          className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[11px] border ${
                            chk.passed
                              ? "bg-gray-50 text-gray-600 border-gray-200"
                              : chk.severity === "error"
                              ? "bg-red-50 text-red-800 border-red-200"
                              : "bg-amber-50 text-amber-800 border-amber-200"
                          }`}
                        >
                          {chk.passed ? (
                            <Check className="h-3 w-3 text-emerald-700" />
                          ) : (
                            <X className="h-3 w-3 text-red-700" />
                          )}
                          <span>{chk.check_name.replace("_", " ")}</span>
                        </span>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
