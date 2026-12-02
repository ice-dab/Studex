// W14 frontend — AI research F5/F6/F7 API client (contract .lead/w14/api-contract.md).
// Reuse ApiError from lib/api (satu definisi error baku untuk seluruh app).
import { ApiError } from "./api";

const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function authHeaders(): Record<string, string> {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
  const h: Record<string, string> = {};
  if (token) h.Authorization = `Bearer ${token}`;
  return h;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const jsonBody = typeof init?.body === "string";
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: {
      ...(jsonBody ? { "Content-Type": "application/json" } : {}),
      ...authHeaders(),
      ...(init?.headers as Record<string, string> | undefined),
    },
  });
  if (!res.ok) {
    throw new ApiError(res.status, `API error ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

// ---- F5: POST /api/library/papers/{file_id}/ai ----

export interface PaperAiSummary {
  objective: string;
  method: string;
  findings: string;
  limitations: string;
}

export interface PaperAiKeyDatum {
  type: string;
  value: string;
}

export interface PaperAiResponse {
  paper_file_id: string;
  title: string;
  summary: PaperAiSummary;
  relevance: { score: number; reason: string };
  key_data: PaperAiKeyDatum[];
  mode: string;
  cached: boolean;
  disclaimer: string;
}

export function postPaperAi(
  fileId: string,
  opts: { project_context?: string; refresh?: boolean } = {},
): Promise<PaperAiResponse> {
  const q = new URLSearchParams();
  if (opts.project_context) q.set("project_context", opts.project_context);
  if (opts.refresh) q.set("refresh", "true");
  const qs = q.toString();
  return request<PaperAiResponse>(`/api/library/papers/${fileId}/ai${qs ? `?${qs}` : ""}`, {
    method: "POST",
    body: "{}",
  });
}

// ---- F6: POST /api/research/advisor/grounded ----

export interface GroundedCitation {
  n: number;
  file_id: string;
  title: string;
  authors: string | null;
  year: number | null;
  venue: string | null;
  doi: string | null;
  doi_status: "verified" | "unverified" | null;
  url: string | null;
}

export interface GroundedResponse {
  answer: string;
  mode: string;
  citations: GroundedCitation[];
  offer_search: boolean;
  language: "en" | "ms";
  disclaimer: string;
}

export function postGroundedAdvisor(
  question: string,
  language: "en" | "ms",
): Promise<GroundedResponse> {
  return request<GroundedResponse>("/api/research/advisor/grounded", {
    method: "POST",
    body: JSON.stringify({ question, language }),
  });
}

// ---- F7: synthesis + export ----

export type ExportStyle = "apa7" | "ieee" | "harvard" | "bibtex" | "ris";

export interface ExportResponse {
  style: ExportStyle;
  mode: string;
  references: string[];
  disclaimer: string;
}

export function postLibraryExport(fileIds: string[], style: ExportStyle): Promise<ExportResponse> {
  return request<ExportResponse>("/api/library/export", {
    method: "POST",
    body: JSON.stringify({ file_ids: fileIds, style }),
  });
}

export interface CompareRow {
  n: number;
  paper_id: string;
  title: string;
  year: number | null;
  venue: string | null;
  method: string;
  findings: string;
  citation: string;
}

export interface CompareResponse {
  columns: string[];
  rows: CompareRow[];
  mode: string;
}

export function postLibraryCompare(
  fileIds: string[],
  style: "apa7" | "ieee" | "harvard",
): Promise<CompareResponse> {
  return request<CompareResponse>("/api/library/compare", {
    method: "POST",
    body: JSON.stringify({ file_ids: fileIds, style }),
  });
}

export interface ReviewResponse {
  review: string;
  research_gap: {
    stated_limitations: { n: number; title: string; limitation: string }[];
    year_min: number | null;
    year_max: number | null;
    n_papers: number;
  };
  mode: string;
  disclaimer: string;
}

export function postLibraryReview(
  fileIds: string[],
  topic: string,
  style: ExportStyle,
): Promise<ReviewResponse> {
  return request<ReviewResponse>("/api/library/review", {
    method: "POST",
    body: JSON.stringify({ file_ids: fileIds, topic, style }),
  });
}


// ---- F7d: POST /api/library/references/check ----

export interface RefCheckResult {
  doi: string;
  exists: boolean;
  status: "verified" | "missing" | "error";
  title: string | null;
}

export function postReferencesCheck(dois: string[]): Promise<{ results: RefCheckResult[] }> {
  return request<{ results: RefCheckResult[] }>("/api/library/references/check", {
    method: "POST",
    body: JSON.stringify({ dois }),
  });
}
