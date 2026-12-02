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

