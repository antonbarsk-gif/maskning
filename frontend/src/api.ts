import type { DocumentSummary, ExportResult, Finding, FindingStatus, PageText, RedactionRect } from "./types";

const API = "http://127.0.0.1:8000/api";
const TOKEN = "local-dev-token";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init,
    headers: {
      "X-Local-Token": TOKEN,
      ...(init.headers || {})
    }
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Fel ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function uploadDocument(file: File): Promise<DocumentSummary> {
  const body = new FormData();
  body.append("file", file);
  return request<DocumentSummary>("/documents", { method: "POST", body });
}

export const getDocument = (documentId: string) => request<DocumentSummary>(`/documents/${documentId}`);
export const getFindings = (documentId: string) => request<Finding[]>(`/documents/${documentId}/findings`);
export const getPages = (documentId: string) => request<PageText[]>(`/documents/${documentId}/pages`);
export const pageImageUrl = (documentId: string, page: number) => `${API}/documents/${documentId}/pages/${page}/image?local_token=${TOKEN}`;

export function updateFinding(documentId: string, findingId: string, patch: { status?: FindingStatus; category?: string; reason?: string }) {
  return request<Finding>(`/documents/${documentId}/findings/${findingId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch)
  });
}

export function createManualFinding(documentId: string, rect: RedactionRect, category: string, reason: string) {
  return request<Finding>(`/documents/${documentId}/findings/manual`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ page: rect.page, rect, category, reason })
  });
}

export const exportDocument = (documentId: string) => request<ExportResult>(`/documents/${documentId}/export`, { method: "POST" });
export const exportUrl = (documentId: string) => `${API}/documents/${documentId}/export?local_token=${TOKEN}`;
