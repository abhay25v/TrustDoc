import type {
  DashboardOverview,
  DocumentDetail,
  DocumentSummary,
  EvaluationReport,
  SampleScenarioInfo,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export function getDashboard(): Promise<DashboardOverview> {
  return fetchJson<DashboardOverview>("/api/dashboard");
}

export function getDocuments(): Promise<DocumentSummary[]> {
  return fetchJson<DocumentSummary[]>("/api/documents");
}

export function getDocumentDetail(id: string): Promise<DocumentDetail> {
  return fetchJson<DocumentDetail>(`/api/documents/${encodeURIComponent(id)}`);
}

export async function uploadDocument(file: File): Promise<DocumentDetail> {
  const form = new FormData();
  form.append("file", file);
  return fetchJson<DocumentDetail>("/api/documents/upload", {
    method: "POST",
    body: form,
  });
}

export function deleteDocument(id: string): Promise<{ deleted: boolean; id: string }> {
  return fetchJson(`/api/documents/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
}

export function getSamples(): Promise<SampleScenarioInfo[]> {
  return fetchJson<SampleScenarioInfo[]>("/api/samples");
}

export function runSample(scenarioId: string): Promise<DocumentDetail> {
  return fetchJson<DocumentDetail>(
    `/api/samples/${encodeURIComponent(scenarioId)}/run`,
    { method: "POST" }
  );
}

export function getEvaluations(): Promise<EvaluationReport> {
  return fetchJson<EvaluationReport>("/api/evaluations");
}

export function getDocumentReportUrl(id: string): string {
  return `${API_BASE}/api/documents/${encodeURIComponent(id)}/report`;
}

export function getEvaluationExportUrl(format: "json" | "csv"): string {
  return `${API_BASE}/api/evaluations/export?format=${format}`;
}

export function getAssetUrl(relativePath: string): string {
  if (!relativePath) return "";
  if (relativePath.startsWith("http")) return relativePath;
  return `${API_BASE}${relativePath}`;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatDateTime(iso: string): string {
  try {
    return new Intl.DateTimeFormat("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}
