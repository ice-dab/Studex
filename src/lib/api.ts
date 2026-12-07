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

// M1: single source of truth untuk base URL API. Default produksi https://api.situdex.space;
// override dev lewat NEXT_PUBLIC_API_BASE_URL (lihat .env.example).
export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "https://api.situdex.space";
const BASE_URL = API_BASE;

export class ApiError extends Error {
  status: number;
  /** S2-UI 7a: body error (parsed) — detail.message dipakai failMsg ChatPane/AskPanel. */
  detail?: unknown;
  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.status = status;
    this.detail = detail;
    this.name = "ApiError";
  }
  /** S2-UI 7a: detail.message bila detail objek (mis. 400 no readable input). */
  detailMessage(): string | null {
    const d = this.detail;
    return typeof d === "object" && d !== null && typeof (d as { message?: unknown }).message === "string"
      ? (d as { message: string }).message
      : null;
  }
}

const USE_NEON_AUTH = process.env.NEXT_PUBLIC_AUTH_PROVIDER === "neon";

async function authHeaders(): Promise<Record<string, string>> {
  const h: Record<string, string> = { "Content-Type": "application/json" };
  let token: string | null = null;
  if (USE_NEON_AUTH && typeof window !== "undefined") {
    // dynamic import: api.ts dipakai banyak halaman; jangan sertakan bundel auth di alur lama.
    const { authClient } = await import("@/lib/auth/client");
    const { data } = await authClient.token();
    token = data?.token ?? null;
  } else {
    token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
  }
  if (token) h.Authorization = `Bearer ${token}`;
  return h;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: { ...(await authHeaders()), ...(init?.headers as Record<string, string> | undefined) },
  });
  if (!res.ok) {
    throw new ApiError(res.status, `API error ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/api/health");
}

/** S1: body {query, limit} — kontrak terkunci (BE gelombang paralel mengikuti). */
export function postSearch(query: string, limit = 25): Promise<SearchResponse> {
  return request<SearchResponse>("/api/search", {
    method: "POST",
    body: JSON.stringify({ query, limit }),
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

/** S1 W4 FIX-3: params paper-spesifik untuk /api/export (kontrak BE wave ini:
 *  title/authors/year/doi/url). BE lama mengabaikan query tak dikenal —
 *  fallback ke laporan topik tetap bekerja sampai BE beralih. */
export interface ExportPaperParams {
  title?: string;
  authors?: string[];
  year?: number;
  doi?: string | null;
  url?: string | null;
}

export function getExportPaper(format: "md" | "pdf", paper: ExportPaperParams): Promise<ExportResponse> {
  const q = new URLSearchParams({ format });
  if (paper.title) q.set("title", paper.title);
  if (paper.authors?.length) q.set("authors", paper.authors.join(", "));
  if (paper.year) q.set("year", String(paper.year));
  if (paper.doi) q.set("doi", paper.doi);
  if (paper.url) q.set("url", paper.url);
  return request<ExportResponse>(`/api/export?${q.toString()}`);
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

// Wave 4 (M-A/M-B/M-C) — Workspace files, PDF Studio, Chat-with-PDF, Media, Matrix

export interface WorkspaceFile {
  id: string;
  name: string;
  kind: "pdf" | "docx" | "txt" | "image" | "media";
  size_bytes: number;
  source: "upload" | "generated" | "search_saved";
  paper_id: string | null;
  created_at: string;
}

export interface FilesResponse {
  files: WorkspaceFile[];
}

export interface Citation {
  page: number;
  text: string;
}

export interface ChatPdfResponse {
  answer: string;
  citations: Citation[];
}

export interface MatrixRow {
  paper_id: string;
  title: string;
  authors: string;
  badge: "high" | "medium" | "low";
  methodology: string;
  sample: string;
  key_findings: string;
  research_gap: string;
}

export interface MatrixResponse {
  rows: MatrixRow[];
  row_source: "llm" | "cache" | "mock";
}

const MAX_UPLOAD = 25 * 1024 * 1024;

export function getFiles(): Promise<FilesResponse> {
  return request<FilesResponse>("/api/files");
}

export function fileDownloadUrl(fileId: string): string {
  return `${BASE_URL}/api/files/download/${fileId}`;
}

async function upload(path: string, file: File, query = ""): Promise<{ file_id: string; kind: string }> {
  if (file.size > MAX_UPLOAD) {
    throw new ApiError(413, `File exceeds 25MB limit (${file.name})`);
  }
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${BASE_URL}${path}${query}`, {
    method: "POST",
    headers: { Authorization: (await authHeaders()).Authorization ?? "" },
    body: fd,
  });
  if (!res.ok) {
    throw new ApiError(res.status, `API error ${res.status}: ${await res.text()}`);
  }
  return res.json();
}

export function uploadFile(file: File): Promise<{ file_id: string; kind: string }> {
  return upload("/api/files/upload", file);
}

export function savePaper(paperId: string): Promise<{ file_id: string; kind: string; note: string | null }> {
  return request<{ file_id: string; kind: string; note: string | null }>("/api/files/save-paper", {
    method: "POST",
    body: JSON.stringify({ paper_id: paperId }),
  });
}

export function mergePdfs(fileIds: string[]): Promise<{ file_id: string; download_url: string }> {
  return request<{ file_id: string; download_url: string }>("/api/pdf/merge", {
    method: "POST",
    body: JSON.stringify({ file_ids: fileIds }),
  });
}

export function splitPdf(
  fileId: string,
  pages: string,
): Promise<{ file_id: string; download_url: string }> {
  return request<{ file_id: string; download_url: string }>("/api/pdf/split", {
    method: "POST",
    body: JSON.stringify({ file_id: fileId, pages }),
  });
}

export function compressPdf(
  fileId: string,
  level: "light" | "standard" | "strong",
): Promise<{ file_id: string; download_url: string; before_bytes: number; after_bytes: number }> {
  return request<{ file_id: string; download_url: string; before_bytes: number; after_bytes: number }>(
    "/api/pdf/compress",
    { method: "POST", body: JSON.stringify({ file_id: fileId, level }) },
  );
}

export function convertPdf(
  fileId: string,
  target: "md" | "txt" | "docx" | "html" | "images" | "pdf",
): Promise<{
  target: string;
  file_id: string | null;
  download_url: string | null;
  file_ids?: string[];
}> {
  return request<{ target: string; file_id: string | null; download_url: string | null; file_ids?: string[] }>(
    "/api/pdf/convert",
    { method: "POST", body: JSON.stringify({ file_id: fileId, target }) },
  );
}

export function chatPdf(
  fileId: string,
  body: { question: string; action?: "eli5"; page?: number },
): Promise<ChatPdfResponse> {
  return request<ChatPdfResponse>(`/api/chat/pdf/${fileId}`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function translatePdf(
  fileId: string,
  direction: "en_id" | "id_en",
  page?: number,
): Promise<{ translation: string }> {
  return request<{ translation: string }>(`/api/chat/pdf/${fileId}/translate`, {
    method: "POST",
    body: JSON.stringify({ direction, ...(page !== undefined ? { page } : {}) }),
  });
}

export interface SttJobResponse {
  job_id: string;
  status: "queued" | "processing" | "done" | "failed";
  progress: number;
  eta_seconds: number | null;
  transcript_id: string | null;
  segments: { start: number; end: number; text: string; speaker: string }[] | null;
  error: string | null;
}

export function transcribeMedia(
  file?: File,
  fileId?: string,
): Promise<{ job_id: string }> {
  const query = fileId ? `?file_id=${encodeURIComponent(fileId)}` : "";
  if (file) {
    if (file.size > MAX_UPLOAD) {
      throw new ApiError(413, `File exceeds 25MB limit (${file.name})`);
    }
    const fd = new FormData();
    fd.append("file", file);
    return (async () => {
      const res = await fetch(`${BASE_URL}/api/media/transcribe${query}`, {
        method: "POST",
        headers: { Authorization: (await authHeaders()).Authorization ?? "" },
        body: fd,
      });
      if (!res.ok) {
        throw new ApiError(res.status, `API error ${res.status}: ${await res.text()}`);
      }
      return res.json() as Promise<{ job_id: string }>;
    })();
  }
  if (!fileId) {
    throw new ApiError(400, "Provide a file or a workspace file_id");
  }
  return request<{ job_id: string }>(`/api/media/transcribe${query}`, {
    method: "POST",
    body: "{}",
  });
}

export function getSttJob(jobId: string): Promise<SttJobResponse> {
  return request<SttJobResponse>(`/api/media/jobs/${jobId}`);
}

export function summarizeTranscript(
  transcriptId: string,
  actions: string[],
): Promise<{ summary: string; key_quotes: string[] }> {
  return request<{ summary: string; key_quotes: string[] }>(`/api/media/${transcriptId}/summarize`, {
    method: "POST",
    body: JSON.stringify({ actions }),
  });
}

export function exportTranscript(
  transcriptId: string,
  format: "docx" | "txt",
): Promise<{ file_id: string; download_url: string }> {
  return request<{ file_id: string; download_url: string }>(`/api/media/${transcriptId}/export`, {
    method: "POST",
    body: JSON.stringify({ format }),
  });
}

export interface CleanupResult {
  deleted: number;
  ttl_hours: number;
}

export function cleanupFiles(): Promise<CleanupResult> {
  return request<CleanupResult>("/api/files/cleanup", { method: "POST", body: "{}" });
}

export function getMatrix(topicId: string, refresh = false): Promise<MatrixResponse> {
  return request<MatrixResponse>("/api/literature/matrix", {
    method: "POST",
    body: JSON.stringify({ topic_id: topicId, ...(refresh ? { refresh: true } : {}) }),
  });
}
