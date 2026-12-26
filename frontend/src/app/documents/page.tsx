"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Trash2 } from "lucide-react";
import { DocumentUploadCard } from "@/components/DocumentUploadCard";
import { StatusBadge } from "@/components/StatusBadge";
import {
  deleteDocument,
  formatBytes,
  formatDateTime,
  getDocuments,
  getSamples,
} from "@/lib/api";
import type { DocumentSummary, SampleScenarioInfo } from "@/lib/types";

export default function DocumentsPage() {
  const router = useRouter();
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [samples, setSamples] = useState<SampleScenarioInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const [docs, smps] = await Promise.all([getDocuments(), getSamples()]);
      setDocuments(docs);
      setSamples(smps);
      setError(null);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load documents."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function handleDelete(id: string) {
    try {
      await deleteDocument(id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="border-b border-gray-200 pb-5">
        <h1 className="text-xl font-semibold tracking-tight text-gray-900">
          Documents
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Upload financial or administrative documents or run built-in test
          scenarios to inspect verification decisions.
        </p>
      </div>

      {error && (
        <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {error}
        </div>
      )}

      <DocumentUploadCard
        samples={samples}
        onProcessed={(doc) => {
          router.push(`/documents/${doc.id}`);
        }}
      />

      <div className="rounded-lg border border-gray-200 bg-white overflow-hidden">
        <div className="px-5 py-3.5 border-b border-gray-200">
          <h2 className="text-sm font-semibold text-gray-900">
            Processed Documents ({documents.length})
          </h2>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50/70 text-[11px] font-medium uppercase tracking-wider text-gray-500">
                <th className="py-2.5 px-5">Document</th>
                <th className="py-2.5 px-4">Type &amp; Size</th>
                <th className="py-2.5 px-4">Processed</th>
                <th className="py-2.5 px-4 text-right">Verified / Total</th>
                <th className="py-2.5 px-4 text-right">Issues</th>
                <th className="py-2.5 px-4">Status</th>
                <th className="py-2.5 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 text-sm">
              {loading ? (
                <tr>
                  <td
                    colSpan={7}
                    className="py-8 text-center text-xs text-gray-500"
                  >
                    Loading documents...
                  </td>
                </tr>
              ) : documents.length === 0 ? (
                <tr>
                  <td
                    colSpan={7}
                    className="py-8 text-center text-xs text-gray-500"
                  >
                    No documents yet. Upload a PDF/image or run a sample above.
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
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
                      <div>{doc.file_type}</div>
                      <div className="text-gray-400">
                        {formatBytes(doc.file_size)}
                      </div>
                    </td>
                    <td className="py-3 px-4 text-xs text-gray-600 whitespace-nowrap">
                      {formatDateTime(doc.created_at)}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-xs text-gray-700">
                      {doc.counts.verified}/{doc.counts.total}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-xs text-gray-700">
                      {doc.issues_count}
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={doc.overall_status} />
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="inline-flex items-center gap-2">
                        <Link
                          href={`/documents/${doc.id}`}
                          className="rounded border border-gray-300 bg-white px-2.5 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50"
                        >
                          Inspect
                        </Link>
                        <button
                          type="button"
                          onClick={() => void handleDelete(doc.id)}
                          aria-label={`Delete ${doc.filename}`}
                          className="rounded border border-gray-200 p-1 text-gray-400 hover:text-red-700 hover:border-red-200 hover:bg-red-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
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
