// RUN_ID=s2uifinalfe2 (s2uifinal-FE run-2)
// Adapter RouterPaper (BE _search_paper_out: credibility{score,tier,...} +
// credibility_score + tier) -> TopicJournal-like, lalu REUSE scoreOf/tierOf
// src/lib/results.ts — tanpa duplikasi logika skor/tier. File ini dipisah
// dari logic.ts supaya logic.ts tetap tanpa import (node --test murni).
import { scoreOf, tierOf } from "@/lib/results";
import type { RouterPaper } from "./logic";

export type PaperScoreTier = { score: number; tier: "High" | "Medium" | "Low" };

/** Adapter minimal: hanya field yang dibaca scoreOf/tierOf. */
function toTopicJournalLike(p: RouterPaper): { credibility_rubric?: unknown; score_tier?: string | null } {
  // prioritas: rubric penuh (skor + tier) > flat credibility_score/tier.
  const rubric =
    p.credibility && typeof p.credibility === "object" && !Array.isArray(p.credibility)
      ? (p.credibility as { score?: unknown; tier?: unknown })
      : null;
  const flat = { score: p.credibility_score, tier: p.tier };
  const source = rubric || (flat.score != null || flat.tier != null ? flat : null);
  return {
    credibility_rubric: source ?? undefined,
    score_tier: p.tier ?? ((rubric?.tier as string | null) ?? null),
  };
}

/** Skor+tier RouterPaper via scoreOf/tierOf results.ts. null bila BE kirim keduanya kosong. */
export function paperScoreTier(p: RouterPaper): PaperScoreTier | null {
  const j = toTopicJournalLike(p);
  const score = scoreOf(j as Parameters<typeof scoreOf>[0]);
  const tier = tierOf(j as Parameters<typeof tierOf>[0]);
  if (score === 0 && tier === "Low" && p.credibility == null && p.credibility_score == null) return null;
  return { score, tier };
}
