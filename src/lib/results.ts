// W13 F4: pure helpers for the results list (sort/filter/paginate/cite).
import type { TopicJournal } from "@/lib/types";

export type Tier = "High" | "Medium" | "Low";
export const PAGE_SIZES = [25, 50, 100] as const;

export interface Filters {
  yearMin: number | null;
  yearMax: number | null;
  openAccess: boolean;
  docType: string; // "" = all
  language: string; // "" = all
  tier: "" | Tier;
  showRetracted: boolean;
}

export const EMPTY_FILTERS: Filters = {
  yearMin: null, yearMax: null, openAccess: false,
  docType: "", language: "", tier: "", showRetracted: false,
};

export const tierOfScore = (s: number): Tier => (s >= 75 ? "High" : s >= 50 ? "Medium" : "Low");
export const isRetracted = (j: TopicJournal) =>
  !!(j.hidden || j.is_retracted || j.credibility_rubric?.retracted);
export const scoreOf = (j: TopicJournal) =>
  isRetracted(j) ? 0 : (j.score_breakdown?.score ?? j.credibility_rubric?.score ?? 0);
export const tierOf = (j: TopicJournal): Tier =>
  (j.score_tier as Tier | null | undefined) ?? tierOfScore(scoreOf(j));
export const oaLink = (j: TopicJournal) => j.oa_url || null;

export function applyFilters(list: TopicJournal[], f: Filters): TopicJournal[] {
  return list
    .filter((j) => {
      if (!f.showRetracted && isRetracted(j)) return false;
      if (f.yearMin != null && (j.year == null || j.year < f.yearMin)) return false;
      if (f.yearMax != null && (j.year == null || j.year > f.yearMax)) return false;
      if (f.openAccess && !oaLink(j)) return false;
      if (f.docType && (j.doc_type ?? "") !== f.docType) return false;
      if (f.language && (j.language ?? "") !== f.language) return false;
      if (f.tier && tierOf(j) !== f.tier) return false;
      return true;
    })
    .sort((a, b) => scoreOf(b) - scoreOf(a) || (b.citation_count ?? 0) - (a.citation_count ?? 0));
}

export function distinct(list: TopicJournal[], key: "doc_type" | "language"): string[] {
  return Array.from(new Set(list.map((j) => j[key]).filter((v): v is string => !!v))).sort();
}

export function paginate<T>(list: T[], page: number, size: number): { items: T[]; pages: number; page: number } {
  const pages = Math.max(1, Math.ceil(list.length / size));
  const p = Math.min(Math.max(1, page), pages);
  return { items: list.slice((p - 1) * size, p * size), pages, page: p };
}

// APA 7 from real metadata only. ponytail: last-name-first heuristic (last token = surname), no suffix/particle handling.
function apaAuthor(name: string): string {
  const parts = name.trim().split(/\s+/);
  if (parts.length < 2) return name.trim();
  const last = parts[parts.length - 1];
  const initials = parts.slice(0, -1).map((p) => `${p[0].toUpperCase()}.`).join(" ");
  return `${last}, ${initials}`;
}

export function citeApa(j: TopicJournal): string {
  const a = (j.authors ?? []).map(apaAuthor);
  const authors =
    a.length === 0 ? "" : a.length === 1 ? a[0] : a.length <= 20
      ? `${a.slice(0, -1).join(", ")}, & ${a[a.length - 1]}` : `${a.slice(0, 19).join(", ")}, ... ${a[a.length - 1]}`;
  const link = j.doi ? `https://doi.org/${j.doi.replace(/^https?:\/\/(dx\.)?doi\.org\//, "")}` : j.source_url || "";
  return [
    authors ? `${authors}` : "",
    `(${j.year ?? "n.d."}).`,
    `${j.title.replace(/\.$/, "")}.`,
    j.journal ? `${j.journal}.` : "",
    link,
  ].filter(Boolean).join(" ").replace(/\s+/g, " ");
}
