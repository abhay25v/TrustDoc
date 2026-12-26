"use client";

import { useRef, useState } from "react";
import { FileUp, Loader2, Play } from "lucide-react";
import { runSample, uploadDocument } from "@/lib/api";
import type { DocumentDetail, SampleScenarioInfo } from "@/lib/types";

interface DocumentUploadCardProps {
  samples: SampleScenarioInfo[];
  onProcessed: (doc: DocumentDetail) => void;
}

export function DocumentUploadCard({
  samples,
  onProcessed,
}: DocumentUploadCardProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [runningSample, setRunningSample] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  async function handleFile(file: File) {
    setError(null);
    setUploading(true);
    try {
      const result = await uploadDocument(file);
      onProcessed(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process file.");
    } finally {
      setUploading(false);
    }
  }

  async function handleSample(id: string) {
    setError(null);
    setRunningSample(id);
    try {
      const result = await runSample(id);
      onProcessed(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run sample scenario.");
    } finally {
      setRunningSample(null);
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* File Upload Dropzone */}
      <div className="lg:col-span-5 rounded-lg border border-gray-200 bg-white p-5 flex flex-col justify-between">
        <div>
          <h2 className="text-sm font-semibold text-gray-900">Upload Document</h2>
          <p className="text-xs text-gray-500 mt-1">
            Upload a PDF, JPG, or PNG document to extract structured fields and run
            independent verification.
          </p>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragActive(false);
            const file = e.dataTransfer.files?.[0];
            if (file) void handleFile(file);
          }}
          className={`mt-4 rounded-md border border-dashed p-6 text-center transition-colors ${
            dragActive
              ? "border-gray-900 bg-gray-50"
              : "border-gray-300 bg-gray-50/50"
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void handleFile(file);
              e.target.value = "";
            }}
          />
          <FileUp className="h-5 w-5 text-gray-500 mx-auto" />
          <p className="mt-2 text-sm font-medium text-gray-900">
            Drop a document here or browse
          </p>
          <p className="mt-1 text-xs text-gray-500">
            Supports PDF, JPG, JPEG, PNG
          </p>
          <button
            type="button"
            disabled={uploading}
            onClick={() => inputRef.current?.click()}
            className="mt-4 inline-flex items-center gap-2 rounded-md border border-gray-900 bg-gray-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-gray-800 disabled:opacity-50"
          >
            {uploading ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                <span>Extracting &amp; Verifying...</span>
              </>
            ) : (
              <span>Select File</span>
            )}
          </button>
        </div>

        {error && (
          <div className="mt-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {error}
          </div>
        )}
      </div>

      {/* Ready-to-run Sample Scenarios */}
      <div className="lg:col-span-7 rounded-lg border border-gray-200 bg-white p-5">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-gray-900">
              Sample Verification Scenarios
            </h2>
            <p className="text-xs text-gray-500 mt-1">
              Synthetic Indian financial documents that exercise live ingestion,
              extraction, verification, and abstention rules.
            </p>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
          {samples.map((sample) => {
            const busy = runningSample === sample.id;
            return (
              <div
                key={sample.id}
                className="rounded-md border border-gray-200 bg-gray-50/50 p-3 flex flex-col justify-between gap-2"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-gray-900">
                      {sample.title}
                    </span>
                    <span className="text-[10px] font-medium uppercase tracking-wide text-gray-500 border border-gray-200 bg-white rounded px-1.5 py-0.5">
                      {sample.category}
                    </span>
                  </div>
                  <p className="text-xs text-gray-600 mt-1 leading-relaxed">
                    {sample.subtitle}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={busy || uploading}
                  onClick={() => void handleSample(sample.id)}
                  className="inline-flex items-center justify-center gap-1.5 rounded border border-gray-300 bg-white px-2.5 py-1.5 text-xs font-medium text-gray-800 hover:bg-gray-100 disabled:opacity-50"
                >
                  {busy ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      <span>Processing...</span>
                    </>
                  ) : (
                    <>
                      <Play className="h-3.5 w-3.5" />
                      <span>Run Scenario</span>
                    </>
                  )}
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
