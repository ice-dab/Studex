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
  /** s2ui7 (RUN_ID=s2ui7-20261207-owl): kontrak terkunci — venue indexing. */
  is_doaj?: boolean;
  venue_h_index?: number | null;
}

/** s2ui7 (RUN_ID=s2ui7-20261207-owl): tier venue dihitung FE (kontrak):
 * venue_h_index >= 40 High, >= 10 Moderate, 1-9 Low. */
export type VenueTier = "High" | "Moderate" | "Low";

export function venueTierOf(h: number | null | undefined): VenueTier | null {
  if (h == null || h < 1) return null;
  return h >= 40 ? "High" : h >= 10 ? "Moderate" : "Low";
}

/** s2ui7: null = field belum ada di response (kontrak optional) -> jangan render. */
export function venueBadgeOf(
  p: Pick<SourcesPaper, "is_doaj" | "venue_h_index">,
): { kind: "doaj" } | { kind: "tier"; tier: VenueTier } | { kind: "notIndexed" } | null {
  if (p.is_doaj === undefined && p.venue_h_index === undefined) return null;
  if (p.is_doaj) return { kind: "doaj" };
  const tier = venueTierOf(p.venue_h_index);
  if (tier) return { kind: "tier", tier };
  return { kind: "notIndexed" };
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

/** PRISMA flow + citation_stats (S1b #1: selalu sertakan citation_stats). */
export interface WorkspacePrisma {
  stages: { stage: string; count: number; exclude_reasons: string[] }[];
  citation_stats: Record<string, number>;
  counts: { total: number };
  per_source?: Record<string, number>;
}

export async function getWorkspacePrisma(
  wid: string,
  pid?: string,
): Promise<WorkspacePrisma> {
  const path = pid
    ? `/api/workspaces/${wid}/projects/${pid}/sources/prisma`
    : `/api/workspaces/${wid}/sources/prisma`;
  const body = await getJson<{
    stages?: WorkspacePrisma["stages"];
    citation_stats?: Record<string, number>;
    counts?: { total: number };
    per_source?: Record<string, number>;
  }>(path);
  return {
    stages: body.stages ?? [],
    citation_stats: body.citation_stats ?? {},
    counts: body.counts ?? { total: 0 },
    per_source: body.per_source,
  };
}

/** S1b #2: riset terpandu dalam project. */
export interface ResearchRunInput {
  title: string;
  detail_question?: string;
  method?: string;
  type: "full_scope_project";
}

export interface ResearchRunResult {
  query: string;
  count: number;
  papers: SourcesPaper[];
  prisma: { stages: WorkspacePrisma["stages"]; citation_stats: Record<string, number>; counts: { total: number } };
}

export async function runProjectResearch(
  wid: string,
  pid: string,
  input: ResearchRunInput,
): Promise<ResearchRunResult> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api/workspaces/${wid}/projects/${pid}/research/run`, {
      method: "POST",
      headers: { ...authHeaders(), "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
  } catch {
    throw new ApiError(0, "network");
  }
  if (res.status === 401) throw new ApiError(401, "unauthorized");
  if (!res.ok) throw new ApiError(res.status, `research ${res.status}`);
  const body = (await res.json()) as ResearchRunResult;
  return {
    query: body.query ?? "",
    count: body.count ?? 0,
    papers: body.papers ?? [],
    prisma: {
      stages: body.prisma?.stages ?? [],
      citation_stats: body.prisma?.citation_stats ?? {},
      counts: body.prisma?.counts ?? { total: 0 },
    },
  };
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
  /** S1b #1: citation_stats per tahun (cred>=75) dari endpoint prisma. */
  citationStats: Record<string, number>;
  prismaTotal: number | null;
  summaries: Record<string, { summary: string; degraded?: boolean } | null>;
  summarize: (sid: string) => Promise<{ summary: string; degraded?: boolean } | null>;
  reload: () => void;
}

export function useSources({ wid, pid }: { wid: string; pid?: string }): SourcesState {
  const [papers, setPapers] = useState<SourcesPaper[] | null>(null);
  const [error, setError] = useState(false);
  const [prisma, setPrisma] = useState<SourcesState["prisma"]>(null);
  const [citationStats, setCitationStats] = useState<Record<string, number>>({});
  const [prismaTotal, setPrismaTotal] = useState<number | null>(null);
  const [summaries, setSummaries] = useState<Record<string, { summary: string; degraded?: boolean } | null>>({});
  const [nonce, setNonce] = useState(0);
  const lastScope = useRef(`${wid}:${pid ?? ""}`);

  useEffect(() => {
    const scopeKey = `${wid}:${pid ?? ""}`;
    if (lastScope.current !== scopeKey) {
      lastScope.current = scopeKey;
      setPapers(null);
      setPrisma(null);
      setCitationStats({});
      setPrismaTotal(null);
    }
    let alive = true;
    setError(false);
    // PRISMA gagal = bagian PRISMA disembunyikan (degradasi), bukan error layar penuh.
    getWorkspacePrisma(wid, pid)
      .then((r) => {
        if (!alive) return;
        setPrisma(r.stages);
        setCitationStats(r.citation_stats);
        setPrismaTotal(r.counts.total);
      })
      .catch(() => { if (alive) { setPrisma(null); setCitationStats({}); setPrismaTotal(null); } });
    getWorkspaceSources(wid)
      .then((r) => { if (alive) { setPapers(r); setError(false); } })
      .catch(() => { if (alive) { setPapers([]); setError(true); } });
    return () => { alive = false; };
  }, [wid, pid, nonce]);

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

  return { papers, error, source_errors: [], prisma, citationStats, prismaTotal, summaries, summarize, reload };
}
