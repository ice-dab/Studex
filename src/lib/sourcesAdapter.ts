"use client";
// RUN_ID=c9b507e8-58f5-4148-aa77-3ed1c21502f5
// M8b: state sources bersama (scope workspace) — KONTRAK AKTIF M8b-BE
// (RUN_ID=6f9b461d, backend/app/projects.py poin 12-14):
//   GET  /api/workspaces/{wid}/sources              -> {scope, sources[]}
//   GET  /api/workspaces/{wid}/sources/prisma       -> {scope, stages[], per_source, counts}
//   POST /api/workspaces/{wid}/sources/{sid}/summarize -> {source_id, mode, cached, degraded_reason, summary{objective,method,findings,limitations}, key_data}
//   GET  /api/workspaces/{wid}/sources/{sid}/citation  -> {source_id, citations{apa,mla,ieee,bibtex}}
// Tier + urutan dari SERVER (poin B4d: satu sumber kebenaran; FE tidak menderivasi).
// FE menjaga fallback degradasi jelas (error state, retry), tanpa hasil palsu.
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, API_BASE } from "@/lib/api";

export interface SourcesPaper {
  id: string;
  title: string;
  authors: string[] | string | null;
  year: number | null;
  /** venue = journal di kontrak BE */
  venue: string | null;
  doi: string | null;
  source_url: string | null;
  citation_count?: number | null;
  relevance?: number | null;
  /** kontrak BE: credibility = skor int + tier string terpisah */
  credibility?: number | null;
  tier?: "High" | "Medium" | "Low" | null;
  citations?: Record<string, string> | null;
  /** M8b R3 B7: label bahasa asli paper non-EN + terjemahan server-side. */
  language?: string | null;
  title_translated?: string | null;
  abstract_translated?: string | null;
}

function authHeaders(): Record<string, string> {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function getJson<T>(path: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { headers: authHeaders() });
  } catch {
    throw new ApiError(0, "network");
  }
  if (res.status === 401) throw new ApiError(401, "unauthorized");
  if (!res.ok) throw new ApiError(res.status, `sources ${res.status}`);
  return (await res.json()) as T;
}

/** Daftar source scope workspace (urutan relevansi-kredibilitas dari server). */
export async function getWorkspaceSources(wid: string): Promise<SourcesPaper[]> {
  const body = await getJson<{ sources: SourcesPaper[] }>(`/api/workspaces/${wid}/sources`);
  return body.sources ?? [];
}

/** PRISMA flow scope workspace (poin 12). */
export async function getWorkspacePrisma(
  wid: string,
): Promise<{ stage: string; count: number; exclude_reasons: string[] }[]> {
  const body = await getJson<{ stages: { stage: string; count: number; exclude_reasons: string[] }[] }>(
    `/api/workspaces/${wid}/sources/prisma`,
  );
  return body.stages ?? [];
}

/** Ringkasan on-demand per source (poin 14). degraded jujur via degraded_reason. */
export async function summarizeSource(
  wid: string,
  sid: string,
): Promise<{ summary: string; degraded?: boolean }> {
  const body = await getJson<{
    mode: string;
    cached: boolean;
    degraded_reason: string | null;
    summary: Partial<Record<"objective" | "method" | "findings" | "limitations", string>>;
  }>(`/api/workspaces/${wid}/sources/${sid}/summarize`);
  const keys: ("objective" | "method" | "findings" | "limitations")[] = [
    "objective", "method", "findings", "limitations",
  ];
  const text = keys.map((k) => body.summary?.[k]).filter(Boolean).join("\n\n");
  return { summary: text, degraded: body.degraded_reason != null };
}

export interface SourcesState {
  papers: SourcesPaper[] | null;
  error: boolean;
  source_errors: string[];
  prisma: { stage: string; count: number; exclude_reasons: string[] }[] | null;
  summaries: Record<string, { summary: string; degraded?: boolean } | null>;
  summarize: (sid: string) => Promise<{ summary: string; degraded?: boolean } | null>;
  reload: () => void;
}

export function useSources({ wid }: { wid: string }): SourcesState {
  const [papers, setPapers] = useState<SourcesPaper[] | null>(null);
  const [error, setError] = useState(false);
  const [prisma, setPrisma] = useState<SourcesState["prisma"]>(null);
  const [summaries, setSummaries] = useState<Record<string, { summary: string; degraded?: boolean } | null>>({});
  const [nonce, setNonce] = useState(0);
  const lastWid = useRef(wid);

  useEffect(() => {
    if (lastWid.current !== wid) {
      lastWid.current = wid;
      setPapers(null);
      setPrisma(null);
    }
    let alive = true;
    setError(false);
    // PRISMA gagal = bagian PRISMA disembunyikan (degradasi), bukan error layar penuh.
    getWorkspacePrisma(wid)
      .then((r) => { if (alive) setPrisma(r); })
      .catch(() => { if (alive) setPrisma(null); });
    getWorkspaceSources(wid)
      .then((r) => { if (alive) { setPapers(r); setError(false); } })
      .catch(() => { if (alive) { setPapers([]); setError(true); } });
    return () => { alive = false; };
  }, [wid, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);

  const summarize = useCallback(
    async (sid: string) => {
      try {
        const out = await summarizeSource(wid, sid);
        setSummaries((s) => ({ ...s, [sid]: out }));
        return out;
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) throw e;
        return null; // layar error + retry di kartu (state "error").
      }
    },
    [wid],
  );

  return { papers, error, source_errors: [], prisma, summaries, summarize, reload };
}
