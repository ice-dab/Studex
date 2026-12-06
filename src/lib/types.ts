export interface Paper {
  id: string;
  title: string;
  authors: string[];
  year: number;
  citation_count: number;
  is_retracted: boolean;
  doi: string | null;
  source_url: string | null;
  credibility: CredibilityResult;
}

export interface CredibilityResult {
  score: number;
  citation_band: "low" | "medium" | "high";
  retracted: boolean;
  predatory_flags: string[];
  metadata_complete: boolean;
  reasons: string[];
  narrative: string;
  /** M8b B4: tier server-side (High>=75, Medium 50-74, Low<50) — satu sumber
   *  kebenaran; FE tidak boleh menderivasi tier dari citation_band. */
  tier?: "High" | "Medium" | "Low";
  /** S1 W4 FIX-3: breakdown v2 dari BE (score_paper_v2) — JANGAN baca
   *  `c.breakdown` polos; BE menaruh komponen di score_v2.breakdown. */
  score_v2?: ScoreV2;
}

export interface SearchRequest {
  query: string;
  /** S1: limit BE default 25, maks 100 (validasi BE). */
  limit?: number;
}

export interface SearchResponse {
  query: string;
  /** S1 (kontrak terkunci): query hasil terjemahan BE, null bila tidak diterjemahkan. */
  translated_query?: string | null;
  /** S1 (kontrak terkunci): kode bahasa terdeteksi BE, null bila tidak diketahui. */
  detected_language?: string | null;
  results: Paper[];
  /** M8b B4f: sumber gagal/terdegradasi ({source, reason}) — FE menampilkan
   *  "sumber X tidak tersedia", bukan fallback sampah. */
  source_errors?: { source: string; reason: string }[];
  queries?: string[];
}

export interface HealthResponse {
  status: string;
}

export interface ExportResponse {
  filename: string;
  content: string;
}

// Wave 2 additions — shapes from .lead/wave2-20261201/api-contract.json

export interface AuthResponse {
  token: string;
  user_id: string;
  email: string;
}

export interface Profile {
  user_id: string;
  field: string;
  department: string;
  research_topic: string;
  level: string;
  study_year: string;
  preferred_language: string;
  extra_answers: Record<string, string> | null;
}

export interface ProfileInput {
  field: string;
  department: string;
  research_topic: string;
  level: string;
  study_year: string;
  preferred_language: string;
  extra_answers?: Record<string, string> | null;
}

export interface HistoryItem {
  id: string;
  title: string;
  purpose: string;
  derived_query: string;
  status: string;
  created_at: string | null;
}

// Human labels for raw API enums (i18n key names kept in sync with src/i18n).
export const PURPOSE_LABEL: Record<string, { en: string; ms: string }> = {
  assignment: { en: "Assignment", ms: "Tugasan" },
  literature_review: { en: "Literature Review", ms: "Kajian Literatur" },
  thesis_chapter: { en: "Thesis Chapter", ms: "Bab Tesis" },
  presentation: { en: "Presentation", ms: "Pembentangan" },
};

export const STATUS_LABEL: Record<string, { en: string; ms: string }> = {
  completed: { en: "Completed", ms: "Selesai" },
  running: { en: "Running", ms: "Sedang berjalan" },
  failed: { en: "Failed", ms: "Gagal" },
  created: { en: "Created", ms: "Dicipta" },
};

export interface HistoryResponse {
  items: HistoryItem[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface ScoreBreakdownComponent {
  name: string;
  weight: number;
  points: number;
  reasons: string[];
}

export interface ScoreV2 {
  score: number;
  tier: "High" | "Medium" | "Low";
  badges: string[];
  hidden: boolean;
  breakdown: ScoreBreakdownComponent[];
  weights: Record<string, number>;
}

export interface TopicJournal {
  id: string;
  title: string;
  authors: string[];
  year: number | null;
  citation_count: number;
  is_retracted: boolean;
  doi: string | null;
  source: string;
  source_url: string | null;
  journal: string | null;
  credibility_rubric: CredibilityResult;
  // W13 backend: explainable score v2 (null on rows from before W13)
  score_breakdown?: ScoreV2 | null;
  score_tier?: "High" | "Medium" | "Low" | null;
  doc_type?: string | null;
  language?: string | null;
  oa_url?: string | null;
  hidden?: boolean;
  prisma_stage: "identified" | "screened" | "eligible" | "included";
}

export interface PrismaStage {
  stage: string;
  count: number;
  exclude_reasons: string[];
}

export interface TopicDetail {
  topic: HistoryItem;
  journals: TopicJournal[];
  prisma: PrismaStage[];
  citation_stats: Record<string, number> | null;
  draft_id: string | null;
}

export interface ResearchStartResponse {
  id: string;
  purpose: string;
  purpose_options: string[];
}

export interface ResearchRunResponse {
  topic_id: string;
  derived_query: string;
  sources_used: string[];
  errors: string[];
  prisma: PrismaStage[];
  journals: TopicJournal[];
  citation_stats: Record<string, number>;
}

export interface SummaryResponse {
  topic_id: string;
  summary: string | null;
  reason: string | null;
  claims: { marker: string; journal_id: string }[];
}

export type DraftSectionName =
  | "abstract"
  | "introduction"
  | "related_work"
  | "methodology"
  | "results"
  | "discussion"
  | "references";

export interface Draft {
  id: string;
  topic_id: string;
  style: "ieee" | "apa";
  sections: Record<DraftSectionName, string>;
  citations: string[];
  created_at: string | null;
  updated_at: string | null;
}
