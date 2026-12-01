import type {
  AuthResponse,
  CredibilityResult,
  Draft,
  DraftSectionName,
  ExportResponse,
  HealthResponse,
  HistoryResponse,
  Paper,
  Profile,
  ProfileInput,
  ResearchRunResponse,
  ResearchStartResponse,
  SearchResponse,
  SummaryResponse,
  TopicDetail,
} from "./types";

// ponytail: base URL via env only; no retry logic until a real backend requires it.
const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

function authHeaders(): Record<string, string> {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
  const h: Record<string, string> = { "Content-Type": "application/json" };
  if (token) h.Authorization = `Bearer ${token}`;
  return h;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: { ...authHeaders(), ...(init?.headers as Record<string, string> | undefined) },
  });
  if (!res.ok) {
    throw new ApiError(res.status, `API error ${res.status}: ${await res.text()}`);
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

// Auth

export function postSignup(email: string, password: string, name?: string): Promise<AuthResponse> {
  return request<AuthResponse>("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify({ email, password, ...(name ? { name } : {}) }),
  });
}

export function postLogin(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

// Profile (F06)

export function getProfile(): Promise<Profile> {
  return request<Profile>("/api/profile");
}

export function postProfile(profile: ProfileInput): Promise<Profile> {
  return request<Profile>("/api/profile", {
    method: "POST",
    body: JSON.stringify(profile),
  });
}

// History (F05)

export function getHistory(params: { recent?: boolean; page?: number; size?: number } = {}): Promise<HistoryResponse> {
  const q = new URLSearchParams();
  if (params.recent) q.set("recent", "true");
  if (params.page) q.set("page", String(params.page));
  if (params.size) q.set("size", String(params.size));
  const qs = q.toString();
  return request<HistoryResponse>(`/api/history${qs ? `?${qs}` : ""}`);
}

// Topics (F05/F07)

export function getTopic(topicId: string): Promise<TopicDetail> {
  return request<TopicDetail>(`/api/topics/${topicId}`);
}

export function postResearchStart(purpose: string, title?: string): Promise<ResearchStartResponse> {
  return request<ResearchStartResponse>("/api/research/start", {
    method: "POST",
    body: JSON.stringify({ purpose, ...(title ? { title } : {}) }),
  });
}

export function postResearchRun(topicId: string): Promise<ResearchRunResponse> {
  return request<ResearchRunResponse>(`/api/research/${topicId}/run`, {
    method: "POST",
    body: "{}",
  });
}

export function getSummary(topicId: string): Promise<SummaryResponse> {
  return request<SummaryResponse>(`/api/research/${topicId}/summary`);
}

// Drafts (F08)

export function postDraft(topicId: string, style: "ieee" | "apa"): Promise<Draft> {
  return request<Draft>(`/api/research/${topicId}/draft`, {
    method: "POST",
    body: JSON.stringify({ style }),
  });
}

export function getDraft(draftId: string): Promise<Draft> {
  return request<Draft>(`/api/drafts/${draftId}`);
}

export function patchDraft(
  draftId: string,
  body: { sections?: Partial<Record<DraftSectionName, string>>; style?: "ieee" | "apa" },
): Promise<Draft> {
  return request<Draft>(`/api/drafts/${draftId}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}
