"use client";
// M8b R3 (gelombang 3, RUN_ID=9d34721b-042e-4009-9ac1-37898f2635ef): poin 21 —
// "Tanya relevansi" satu paper/link terhadap topik project, SEBELUM masuk workspace.
// Kontrak endpoint: POST /ask-relevance (blok M8b-BE gelombang 3, RUN_ID 'R3',
// belum terpasang saat penulisan) -> mock adapter; selaraskan setelah backend
// commit (git pull --rebase, lalu cek shape di bawah).
// Sumber: (a) tombol per kartu paper di pop-up Sources; (b) chat "relevan kah: …".
import { ApiError, API_BASE } from "@/lib/api";
import { mockAskRelevance, tierOf, type AskRelevanceInput, type AskRelevanceResponse } from "./relevanceMock";

export type { AskRelevanceInput, AskRelevanceResponse };
export { mockAskRelevance };

export function isAskRelevanceMissing(e: unknown): boolean {
  return e instanceof ApiError && [404, 405, 501, 503].includes(e.status);
}

// Kontrak backend aktif (backend/app/main.py POST /api/ask-relevance, RUN_ID 473942a4):
//   req  {query, paper:{title, abstract?, doi?, link?, language?}}
//   resp {relevant, relevance_score, reasons[], covered_concepts[], missing[],
//         recommendation: 'include'|'skip', language, translated}
// Dipetakan ke shape UI (AskRelevanceResponse) di sini; komponen tidak tahu kontrak BE.
interface BeAskRelevance {
  relevant?: boolean;
  relevance_score?: number | null;
  reasons?: string[];
  covered_concepts?: string[];
  missing?: string[];
  recommendation?: "include" | "skip";
}

/** POST /api/ask-relevance; endpoint tak ada / gagal -> mock berlabel jelas (degraded_reason). */
export async function askRelevance(
  inp: AskRelevanceInput,
  onAuthError?: (e: unknown) => boolean,
): Promise<AskRelevanceResponse> {
  let res: Response;
  try {
    const token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
    res = await fetch(`${API_BASE}/api/ask-relevance`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ query: inp.topic, paper: { title: inp.reference } }),
    });
  } catch {
    return { ...mockAskRelevance(inp), degraded_reason: "mock: endpoint not reachable" };
  }
  if (res.status === 401) {
    const e = new ApiError(401, "unauthorized");
    onAuthError?.(e);
    throw e;
  }
  if (isAskRelevanceMissing(new ApiError(res.status, "")) || !res.ok) {
    return { ...mockAskRelevance(inp), degraded_reason: `mock: endpoint ${res.status}` };
  }
  try {
    const b = (await res.json()) as BeAskRelevance;
    const score = typeof b.relevance_score === "number" ? b.relevance_score : null;
    return {
      score,
      reason: (b.reasons ?? []).join(" ") || null,
      covered_concepts: b.covered_concepts ?? [],
      missing_concepts: b.missing ?? [],
      recommendation: b.recommendation === "include" ? "Include" : b.recommendation === "skip" ? "Skip" : null,
      degraded_reason: null,
    };
  } catch {
    return { ...mockAskRelevance(inp), degraded_reason: "mock: bad json" };
  }
}

/** Tier label konsisten (satu sumber kebenaran). */
export function relevanceTierOf(score: number | null): "High" | "Medium" | "Low" {
  return tierOf(score);
}
