// M8b R3 (RUN_ID=9d34721b-042e-4009-9ac1-37898f2635ef): mock deterministik
// POST /ask-relevance (kontrak R3) — modul MURNI tanpa import alias (bisa
// dites node --test langsung). Dipakai relevanceAdapter saat endpoint belum ada.
// Token overlap judul-vs-topik -> skor; alasan manusiawi; label MOCK jelas.
export interface AskRelevanceResponse {
  score: number | null;
  reason: string | null;
  covered_concepts: string[];
  missing_concepts: string[];
  recommendation: "Include" | "Skip" | null;
  degraded_reason: string | null;
}

export interface AskRelevanceInput {
  reference: string;
  topic: string;
  source_id?: string;
}

const STOP = new Set(["the", "and", "for", "are", "with", "this", "that", "dan", "yang", "kah"]);

function tokenize(s: string): Set<string> {
  return new Set(
    s.toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 2 && !STOP.has(w)),
  );
}

export function mockAskRelevance(inp: AskRelevanceInput): AskRelevanceResponse {
  const ref = tokenize(inp.reference);
  const top = tokenize(inp.topic);
  let hit = 0;
  const covered: string[] = [];
  const missing: string[] = [];
  for (const w of top) (ref.has(w) ? (hit++, covered.push(w)) : missing.push(w));
  const denom = Math.max(top.size, 1);
  const score = Math.max(8, Math.min(95, Math.round((hit / denom) * 100)));
  const include = score >= 60;
  return {
    score,
    reason: include
      ? `Konsep inti topik anda tercakup baik: ${covered.slice(0, 3).join(", ") || inp.topic}. ${missing.length ? `Yang belum tercakup: ${missing.slice(0, 3).join(", ")}.` : ""}`
      : `Kecocokan konsep dengan topik rendah. Yang tercakup: ${covered.slice(0, 3).join(", ") || "hampir tiada"}. Konsep utama yang hilang: ${missing.slice(0, 4).join(", ") || "tidak jelas"}.`,
    covered_concepts: covered.slice(0, 8),
    missing_concepts: missing.slice(0, 8),
    recommendation: include ? "Include" : "Skip",
    degraded_reason: null,
  };
}

/** Tier label konsisten (ambang sama dengan sourcesLogic.tierOf). */
export function tierOf(score: number | null | undefined): "High" | "Medium" | "Low" {
  if (score == null || Number.isNaN(score)) return "Low";
  if (score >= 75) return "High";
  if (score >= 50) return "Medium";
  return "Low";
}
