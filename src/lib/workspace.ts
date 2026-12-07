// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7 frontend: Workspace -> Projects + persisted ask client.
// Reuse ApiError pattern from src/lib/api.ts via light local wrapper (api.ts
// keeps request() private; importing it wholesale would duplicate types).

// M1: import API_BASE dari api.ts — satu-satunya sumber base URL (fallback localhost dihapus).
import { API_BASE as BASE_URL } from "./api";

export { ApiError } from "./api";

import { ApiError } from "./api";

export interface WsWorkspace {
  id: string;
  name: string;
  type: string | null;
  description: string | null;
  output_language: string | null;
  citation_style: string | null;
  level: string | null;
  field_of_study: string | null;
  last_opened_at: string | null;
  created_at: string;
  updated_at: string;
  project_count: number;
}

/** W20: template saran project per tipe workspace (GET /api/workspaces/{wid}/templates). */
export interface WsTemplateItem {
  name: string;
}

export interface WsProject {
  id: string;
  name: string;
  created_at: string;
  document_count: number;
  ask_session_count: number;
}

export interface WsDocument {
  id: string;
  name: string;
  kind: "pdf" | "docx" | "txt" | "md" | "pptx" | "image" | "media" | string;
  size_bytes: number;
  source: string;
  paper_id: string | null;
  created_at: string;
}

export interface WsCitation {
  page: number | null;
  snippet: string;
  segment_index: number;
  file_id: string | null;
  file_name: string | null;
  project_id: string | null;
  project_name: string | null;
}

// M2: hasil literature search ringkas dari BE (tipe longgar — hanya field
// yang ditampilkan FE yang diketik; field lain diabaikan via index signature).
export interface WsSearchResultItem {
  title: string | null;
  doi?: string | null;
  url?: string | null;
  [key: string]: unknown;
}

export interface WsAskResponse {
  session_id: string;
  answer: string;
  mode: "ilmu" | "extractive" | "general";
  citations: WsCitation[];
  // M2 additive — BE lama tanpa field ini tetap kompatibel (optional).
  grounded?: boolean;
  degraded_reason?: null | "llm_unavailable" | "llm_timeout";
  search_results?: WsSearchResultItem[];
  /** M8b R3 B8: kutipan halaman URL ter-ingest server-side (opsional; BE lama tanpa ini). */
  web_ingest?: { url: string; title: string | null; quote: string } | null;
  // ---- Wave 3 S1 (router intent BE, opsional — FE lama tidak boleh rusak) ----
  /** Intent router BE: "chat"|"literature"|"assistant"|"advisor"|"clarify". */
  intent?: string;
  /** Metadata router: metode keputusan + confidence. */
  router?: { method: string; confidence: number };
  /** Alias search_results bila intent=literature (papers dari _search_paper_out). */
  papers?: WsSearchResultItem[];
  /** Pilihan intent bila intent=clarify (tombol pilihan FE). */
  clarify_options?: string[];
  /** Deep-link Sources (M8b poin 13, semua intent). */
  sources_link?: { href: string; label: string } | null;
  /** Skor advisor bila router memilih advisor + dokumen ada. */
  advisor_score?: number;
  advisor_total?: number;
  /** S1b #5: kebutuhan deklaratif BE (intent clarify) — label untuk FE render. */
  requirements?: { key: string; label: string }[];
  missing?: string[];
}

export interface WsSessionSummary {
  id: string;
  title: string;
  position?: number;
  created_at: string;
  result_count: number;
}

export interface WsSessionDetail {
  id: string;
  scope_type: "workspace" | "project";
  scope_id: string;
  title: string;
  created_at: string;
  results: {
    question: string;
    answer: string;
    mode: string;
    citations: WsCitation[];
    created_at: string;
    // s2uifinalfe2 (s2ui12 BE): paper per result — papers = alias kontrak FE,
    // search_results = kolom lama. Row lama null -> [] (aman).
    papers?: WsSearchResultItem[];
    search_results?: WsSearchResultItem[];
  }[];
}

function authHeaders(): Record<string, string> {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
  const h: Record<string, string> = {};
  if (token) h.Authorization = `Bearer ${token}`;
  return h;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const jsonBody = typeof init?.body === "string";
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: {
        ...(jsonBody ? { "Content-Type": "application/json" } : {}),
        ...authHeaders(),
        ...(init?.headers as Record<string, string> | undefined),
      },
    });
  } catch {
    // network gagal (offline / server tidak terjangkau) — bukan error parse
    throw new ApiError(0, "network");
  }
  if (!res.ok) {
    let code = "";
    let detail: unknown;
    try {
      const body = (await res.json()) as { detail?: unknown; code?: string };
      code = body.code ?? (typeof body.detail === "string" ? body.detail : "");
      detail = body.detail;
    } catch {
      /* body bukan JSON */
    }
    throw new ApiError(res.status, `API error ${res.status}: ${code}`, detail);
  }
  return res.json() as Promise<T>;
}

export function getWorkspaces(): Promise<{ workspaces: WsWorkspace[] }> {
  return request<{ workspaces: WsWorkspace[] }>("/api/workspaces");
}

/** W20: detail workspace (backend men-touch last_opened_at). */
export function getWorkspace(wid: string): Promise<WsWorkspace> {
  return request<WsWorkspace>(`/api/workspaces/${wid}`);
}

/** W20: touch eksplisit last_opened_at workspace (preselect "New Project" global). */
export function openWorkspace(wid: string): Promise<WsWorkspace> {
  return request<WsWorkspace>(`/api/workspaces/${wid}/open`, { method: "POST" });
}

/** W20: template saran project per tipe workspace. */
export function getWorkspaceTemplates(wid: string): Promise<{ workspace_id: string; type: string; templates: WsTemplateItem[] }> {
  return request<{ workspace_id: string; type: string; templates: WsTemplateItem[] }>(`/api/workspaces/${wid}/templates`);
}

/** Kategori error spesifik (spec §3 + M2): not found / no permission / server /
 * offline + 4 kind Q&A baru (validation / timeout / llm_unavailable / no_documents).
 * `res` opsional = respons ask 200 yang sukses namun perlu label khusus (M2). */
export type ErrorKind =
  | "not_found" | "forbidden" | "server" | "offline"
  | "validation" | "timeout" | "llm_unavailable" | "no_documents";

export function errorKind(e: unknown, res?: WsAskResponse | null): ErrorKind {
  // M2: mode="general" -> grounded=false, BUKAN error — label informatif.
  if (res && res.mode === "general" && !res.citations?.length) {
    if (res.degraded_reason) return res.degraded_reason === "llm_timeout" ? "timeout" : "llm_unavailable";
    return "no_documents";
  }
  if (e instanceof ApiError) {
    if (e.status === 0) return "offline";
    if (e.status === 422) return "validation";
    if (e.status === 408 || e.status === 504) return "timeout";
    if (e.status === 404) return "not_found";
    if (e.status === 401 || e.status === 403) return "forbidden";
    return "server";
  }
  if (e instanceof Error && e.name === "AbortError") return "timeout";
  return "server";
}

export interface CreateWorkspaceInput {
  name: string;
  type: string;
  description?: string;
  output_language?: string;
  citation_style?: string;
  level?: string;
  field_of_study?: string;
}

/** W20: satu-satunya pintu create workspace — modal "Start a workspace". */
export function createWorkspace(input: CreateWorkspaceInput): Promise<WsWorkspace> {
  return request<WsWorkspace>("/api/workspaces", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function getProjects(wid: string): Promise<{ projects: WsProject[] }> {
  return request<{ projects: WsProject[] }>(`/api/workspaces/${wid}/projects`);
}

export function createProject(wid: string, name: string): Promise<WsProject> {
  return request<WsProject>(`/api/workspaces/${wid}/projects`, {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function renameProject(wid: string, pid: string, name: string): Promise<WsProject> {
  return request<WsProject>(`/api/workspaces/${wid}/projects/${pid}`, {
    method: "PATCH",
    body: JSON.stringify({ name }),
  });
}

export function getProjectDetail(
  wid: string,
  pid: string,
): Promise<{ project: WsProject; documents: WsDocument[] }> {
  return request<{ project: WsProject; documents: WsDocument[] }>(
    `/api/workspaces/${wid}/projects/${pid}`,
  );
}

export function uploadProjectFile(
  wid: string,
  pid: string,
  file: File,
): Promise<{ file_id: string; kind: string }> {
  const fd = new FormData();
  fd.append("file", file);
  return request<{ file_id: string; kind: string }>(
    `/api/workspaces/${wid}/projects/${pid}/upload`,
    { method: "POST", body: fd },
  );
}

export function detachProjectFile(wid: string, pid: string, fileId: string): Promise<{ ok: boolean }> {
  return request<{ ok: boolean }>(`/api/workspaces/${wid}/projects/${pid}/documents/${fileId}`, {
    method: "DELETE",
  });
}

export function askWorkspace(wid: string, question: string, sessionId?: string): Promise<WsAskResponse> {
  return request<WsAskResponse>(`/api/workspaces/${wid}/ask`, {
    method: "POST",
    body: JSON.stringify({ question, ...(sessionId ? { session_id: sessionId } : {}) }),
  });
}

export function askProject(
  wid: string,
  pid: string,
  question: string,
  sessionId?: string,
): Promise<WsAskResponse> {
  return request<WsAskResponse>(`/api/workspaces/${wid}/projects/${pid}/ask`, {
    method: "POST",
    body: JSON.stringify({ question, ...(sessionId ? { session_id: sessionId } : {}) }),
  });
}

export function getSessionSummaries(wid: string, pid?: string): Promise<{ sessions: WsSessionSummary[] }> {
  const path = pid
    ? `/api/workspaces/${wid}/projects/${pid}/ask/sessions`
    : `/api/workspaces/${wid}/ask/sessions`;
  return request<{ sessions: WsSessionSummary[] }>(path);
}

export function getSessionDetail(sid: string): Promise<WsSessionDetail> {
  return request<WsSessionDetail>(`/api/ask/sessions/${sid}`);
}

// ---- M8: hapus (backend DELETE endpoints) ----

export function deleteWorkspace(wid: string): Promise<{ ok: boolean }> {
  return request<{ ok: boolean }>(`/api/workspaces/${wid}`, { method: "DELETE" });
}

export function deleteProject(wid: string, pid: string): Promise<{ ok: boolean }> {
  return request<{ ok: boolean }>(`/api/workspaces/${wid}/projects/${pid}`, { method: "DELETE" });
}

export function deleteSession(sid: string): Promise<{ ok: boolean }> {
  return request<{ ok: boolean }>(`/api/ask/sessions/${sid}`, { method: "DELETE" });
}

export function deleteLibraryItem(fileId: string): Promise<{ ok: boolean }> {
  return request<{ ok: boolean }>(`/api/library/${fileId}`, { method: "DELETE" });
}

/** Route DELETE belum ada di server (405, atau 404 bawaan FastAPI "Not Found") vs galat lain. */
export function deleteUnavailable(e: unknown): boolean {
  return e instanceof ApiError && (e.status === 405 || (e.status === 404 && /: Not Found$/.test(e.message)));
}

export interface WsTarget { ext: string; label: string; description: string; description_bm: string }

/** M8: target pop-up. null = endpoint belum ada (404/405) -> FE pakai fallback lokal. */
export async function getTargets(kind: "convert" | "transcribe", ext: string): Promise<{ source_ext: string; targets: WsTarget[] } | null> {
  try {
    return await request<{ source_ext: string; targets: WsTarget[] }>(`/api/${kind}/targets?ext=${encodeURIComponent(ext)}`);
  } catch (e) {
    if (e instanceof ApiError && (e.status === 404 || e.status === 405)) return null;
    throw e;
  }
}

export function deleteAccount(password: string): Promise<{ ok: boolean }> {
  return request<{ ok: boolean }>("/api/account", {
    method: "DELETE",
    body: JSON.stringify({ password, confirm: true }),
  });
}

/** M8: semua file user (agregat lintas workspace) untuk My Library. */
export interface WsLibFile { id: string; name: string; kind: string; size_bytes: number; source: string; created_at: string }
export function getAllFiles(): Promise<{ files: WsLibFile[] }> {
  return request<{ files: WsLibFile[] }>("/api/files");
}

// ---- Wave 10: research advisor (rule-based checklist backend) ----

export interface AdvisorCitation {
  source: string;
  slide: number;
}

export interface AdvisorCriterion {
  criterion: string;
  present: boolean;
  score: number; // 0 | 1
  quote: string | null;
  document_citation: AdvisorCitation | null;
  corpus_citations: AdvisorCitation[];
  guidance: string;
}

export interface AdvisorResponse {
  mode: string;
  criteria: AdvisorCriterion[];
  total_score: number;
}

export function evaluateAdvisor(fileId: string): Promise<AdvisorResponse> {
  return request<AdvisorResponse>("/api/research/advisor", {
    method: "POST",
    body: JSON.stringify({ file_id: fileId }),
  });
}

// ---- Wave 10: literature search result -> project document ----

export interface PaperSaveInput {
  title: string;
  abstract?: string;
  text?: string;
  authors?: string[];
  year?: number | null;
  venue?: string | null;
  url?: string | null;
}

export interface PaperSaveResult {
  file_id: string;
  project_id: string;
  name: string;
  kind: string;
  size_bytes: number;
  source: string;
  paper: {
    title: string;
    authors: string | null;
    year: number | null;
    venue: string | null;
    url: string | null;
  };
}

export function savePaperToProject(pid: string, paper: PaperSaveInput): Promise<PaperSaveResult> {
  return request<PaperSaveResult>(`/api/projects/${pid}/documents/from-paper`, {
    method: "POST",
    body: JSON.stringify({
      title: paper.title,
      text: paper.text ?? paper.abstract,
      authors: paper.authors?.join(", ") || undefined,
      year: paper.year ?? undefined,
      venue: paper.venue ?? undefined,
      url: paper.url ?? undefined,
    }),
  });
}
