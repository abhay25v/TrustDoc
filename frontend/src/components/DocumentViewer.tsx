"use client";

import { useState } from "react";
import { ChevronLeft, ChevronRight, Eye } from "lucide-react";
import { getAssetUrl } from "@/lib/api";
import type { ExtractedField, PageArtifact } from "@/lib/types";

interface DocumentViewerProps {
  pages: PageArtifact[];
  fields: ExtractedField[];
  selectedFieldName: string | null;
  onSelectField: (fieldName: string) => void;
}

const BOX_COLORS: Record<string, string> = {
  VERIFIED: "border-emerald-600 bg-emerald-500/15",
  NEEDS_REVIEW: "border-amber-600 bg-amber-500/20",
  REJECTED: "border-red-600 bg-red-500/20",
  ABSTAINED: "border-slate-600 bg-slate-500/20",
};

export function DocumentViewer({
  pages,
  fields,
  selectedFieldName,
  onSelectField,
}: DocumentViewerProps) {
  const [pageIdx, setPageIdx] = useState(0);
  const currentPage = pages[pageIdx] ?? pages[0];

  if (!currentPage) {
    return (
      <div className="rounded-lg border border-gray-200 bg-gray-50 p-8 text-center text-sm text-gray-500">
        No rendered page preview available.
      </div>
    );
  }

  // Collect all evidence boxes on the active page
  const overlays: Array<{
    key: string;
    fieldName: string;
    label: string;
    status: string;
    x0: number;
    y0: number;
    x1: number;
    y1: number;
    isSelected: boolean;
  }> = [];

  for (const field of fields) {
    const isSelected = selectedFieldName === field.field_name;
    if (field.evidence?.bbox && field.evidence.page === currentPage.page_number) {
      overlays.push({
        key: `${field.field_name}-primary`,
        fieldName: field.field_name,
        label: field.field_label,
        status: field.status,
        ...field.evidence.bbox,
        isSelected,
      });
    }
    field.secondary_evidence.forEach((sec, idx) => {
      if (sec.bbox && sec.page === currentPage.page_number) {
        overlays.push({
          key: `${field.field_name}-sec-${idx}`,
          fieldName: field.field_name,
          label: `${field.field_label} (conflict)`,
          status: "REJECTED",
          ...sec.bbox,
          isSelected,
        });
      }
    });
  }

  return (
    <div className="rounded-lg border border-gray-200 bg-white overflow-hidden">
      {/* Viewer Toolbar */}
      <div className="px-4 py-2.5 border-b border-gray-200 bg-gray-50 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs text-gray-700">
          <Eye className="h-3.5 w-3.5 text-gray-500" />
          <span className="font-medium">
            Page {currentPage.page_number} of {pages.length}
          </span>
          <span className="text-gray-400">|</span>
          <span>
            Readability:{" "}
            <strong
              className={
                currentPage.readability_status === "GOOD"
                  ? "text-emerald-700"
                  : currentPage.readability_status === "DEGRADED"
                  ? "text-amber-700"
                  : "text-red-700"
              }
            >
              {currentPage.readability_status} ({currentPage.readability_score}/100)
            </strong>
          </span>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            disabled={pageIdx <= 0}
            onClick={() => setPageIdx((i) => Math.max(0, i - 1))}
            className="rounded border border-gray-200 bg-white p-1 text-gray-700 hover:bg-gray-100 disabled:opacity-40"
            aria-label="Previous page"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            disabled={pageIdx >= pages.length - 1}
            onClick={() => setPageIdx((i) => Math.min(pages.length - 1, i + 1))}
            className="rounded border border-gray-200 bg-white p-1 text-gray-700 hover:bg-gray-100 disabled:opacity-40"
            aria-label="Next page"
          >
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Rendered Page + Interactive Bounding Boxes */}
      <div className="p-4 bg-gray-100/70">
        <div className="relative mx-auto w-full border border-gray-300 bg-white shadow-2xs">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={getAssetUrl(currentPage.image_url)}
            alt={`Document page ${currentPage.page_number}`}
            className="w-full h-auto block select-none"
          />

          {overlays.map((box) => {
            const colorClass = BOX_COLORS[box.status] ?? BOX_COLORS.NEEDS_REVIEW;
            return (
              <button
                key={box.key}
                type="button"
                title={box.label}
                onClick={() => onSelectField(box.fieldName)}
                style={{
                  left: `${box.x0 * 100}%`,
                  top: `${box.y0 * 100}%`,
                  width: `${Math.max(1.5, (box.x1 - box.x0) * 100)}%`,
                  height: `${Math.max(1.5, (box.y1 - box.y0) * 100)}%`,
                }}
                className={`absolute border transition-opacity ${colorClass} ${
                  box.isSelected
                    ? "ring-2 ring-gray-900 border-2 opacity-100 z-20"
                    : "opacity-65 hover:opacity-100 z-10"
                }`}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
}
