import type {
  CredibilityResult,
  ExportResponse,
  HealthResponse,
  Paper,
  SearchResponse,
} from "./types";

// ponytail: base URL via env only; no retry/auth logic until a real backend requires it.
const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/api/health");
}

export function postSearch(query: string): Promise<SearchResponse> {
  return request<SearchResponse>("/api/search", {
    method: "POST",
    body: JSON.stringify({ query }),
  });
}

export function postCredibility(paper: Omit<Paper, "credibility">): Promise<CredibilityResult> {
  return request<CredibilityResult>("/api/credibility", {
    method: "POST",
    body: JSON.stringify(paper),
  });
}

export function getExport(format: "md" | "pdf"): Promise<ExportResponse> {
  return request<ExportResponse>(`/api/export?format=${format}`);
}
