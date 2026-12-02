// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7 frontend: Workspace -> Projects + persisted ask client.
// Reuse ApiError pattern from src/lib/api.ts via light local wrapper (api.ts
// keeps request() private; importing it wholesale would duplicate types).

const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export { ApiError } from "./api";

import { ApiError } from "./api";

export interface WsWorkspace {
  id: string;
  name: string;
  created_at: string;
  project_count: number;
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

export interface WsAskResponse {
  session_id: string;
  answer: string;
  mode: "ilmu" | "extractive";
  citations: WsCitation[];
}

export interface WsSessionSummary {
  id: string;
  title: string;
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

export function getWorkspaces(): Promise<{ workspaces: WsWorkspace[] }> {
  return request<{ workspaces: WsWorkspace[] }>("/api/workspaces");
}

export function createWorkspace(name: string): Promise<WsWorkspace> {
  return request<WsWorkspace>("/api/workspaces", {
    method: "POST",
    body: JSON.stringify({ name }),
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
