// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M8b: logika murni tab Sources (tanpa import, bisa dites node --test).

/** Tier label konsisten dengan angka: >=75 High, 50-74 Medium, <50 Low. (Bug B4e) */
export function tierOf(score: number | null | undefined): "High" | "Medium" | "Low" {
  if (score == null || Number.isNaN(score)) return "Low";
  if (score >= 75) return "High";
  if (score >= 50) return "Medium";
  return "Low";
}

/** Relevansi + Kredibilitas dipisah; keduanya dinilai tier dengan ambang sama. */
export function scoreTiers(scores: { relevance?: number | null; credibility?: number | null }): {
  relevance: "High" | "Medium" | "Low";
  credibility: "High" | "Medium" | "Low";
} {
  return { relevance: tierOf(scores.relevance), credibility: tierOf(scores.credibility) };
}

/** Utuh = kredibilitas metadata saja (skor int di kontrak M8b-BE); B4: relevansi adalah komponen terpisah. */
export function sourceScores(p: {
  credibility?: number | { score?: number | null } | null;
  relevance?: number | null;
}): { relevance: number | null; credibility: number | null } {
  const cred = p.credibility;
  return {
    relevance: p.relevance ?? null,
    credibility: typeof cred === "number" ? cred : (cred?.score ?? null),
  };
}

/** Tier SERVER-side (kontrak M8b-BE poin B4d): tier string dikirim BE;
 *  fallback lokal hanya bila BE tidak menyertakan (BE lama). */
export function serverTierOf(
  tier: string | null | undefined,
  score: number | null,
): "High" | "Medium" | "Low" {
  if (tier === "High" || tier === "Medium" || tier === "Low") return tier;
  return tierOf(score);
}

/** Format sitasi dari metadata paper. Gaya: APA, MLA, IEEE, BibTeX. */
export function formatCitation(
  p: { title: string; authors: string[] | string | null; year: number | null; venue: string | null; doi: string | null; source_url: string | null },
  style: "apa" | "mla" | "ieee" | "bibtex",
): string {
  const authors = Array.isArray(p.authors) ? p.authors : (p.authors ?? "").split(/\s*[,;]\s*/).filter(Boolean);
  const year = p.year ?? null;
  const href = p.source_url ?? (p.doi ? `https://doi.org/${p.doi}` : null);

  const lastFirst = (a: string) => {
    const parts = a.trim().split(/\s+/);
    if (parts.length < 2) return a.trim();
    return `${parts[parts.length - 1]}, ${parts.slice(0, -1).join(" ")}`;
  };
  const initials = (a: string) => {
    const parts = a.trim().split(/\s+/);
    if (parts.length < 2) return a.trim();
    return `${parts[parts.length - 1]} ${parts.slice(0, -1).map((w) => `${w[0]}.`).join(" ")}`;
  };
  const yearS = year != null ? String(year) : "n.d.";
  const bibtexKey = (authors[0] ?? "anon").split(/\s+/).slice(-1)[0].replace(/\W/g, "").toLowerCase() + (year ?? "");

  switch (style) {
    case "apa": {
      // "Lusztig, G., & Lovelace, A. (2021). Title. Venue. https://doi.org/x"
      const apaName = (a: string) => {
        const parts = a.trim().split(/\s+/);
        if (parts.length < 2) return a.trim();
        return `${parts[parts.length - 1]}, ${parts.slice(0, -1).map((w) => `${w[0]}.`).join(" ")}`;
      };
      const names = authors.map(apaName);
      let a: string;
      if (names.length === 0) a = "";
      else if (names.length === 1) a = names[0];
      else a = `${names.slice(0, -1).join(", ")}, & ${names[names.length - 1]}`;
      return [a ? `${a} (${yearS}).` : `(${yearS}).`, `${p.title}.`, p.venue ? `${p.venue}.` : "", href ?? ""]
        .filter((s) => s.trim()).join(" ").replace(/\s+/g, " ").replace(/\.{2,}(?=\s|$)/g, ".").trim();
    }
    case "mla": {
      // 'Lusztig, Gema, et al. "Title." Venue, 2021, https://doi.org/x.'
      const first = authors[0] ?? "";
      const a = first ? `${first}.` : "";
      return [a, `"${p.title}."`, p.venue ? `${p.venue},` : "", yearS != null ? `${yearS},` : "", href ? `${href}.` : ""]
        .filter((s) => s.trim()).join(" ").replace(/\s+/g, " ").replace(/,(\s*)$/, "$1").trim();
    }
    case "ieee": {
      // 'G. Lusztig et al., "Title," Venue, 2021. [Online]. Available: https://doi.org/x'
      const a = authors[0] ? initials(authors[0]) : "";
      const withEtAl = authors.length > 1 ? `${a} et al.` : a;
      return [withEtAl ? `${withEtAl},` : "", `"${p.title},"`, p.venue ? `${p.venue},` : "", year != null ? `${year}.` : "", href ? `[Online]. Available: ${href}` : ""]
        .filter((s) => s.trim()).join(" ").replace(/\s+/g, " ").trim();
    }
    case "bibtex": {
      const a = authors.length ? `  author      = {${authors.join(" and ")}},\n` : "";
      const y = year != null ? `  year        = {${year}},\n` : "";
      const v = p.venue ? `  journal     = {${p.venue}},\n` : "";
      const u = href ? `  url         = {${href}},\n` : "";
      const d = p.doi ? `  doi         = {${p.doi}},\n` : "";
      return `@article{${bibtexKey || "entry"},\n${a}  title       = {${p.title}},\n${y}${v}${d}${u}}`;
    }
  }
}

export const CITE_STYLES = ["apa", "mla", "ieee", "bibtex"] as const;
export type CiteStyle = (typeof CITE_STYLES)[number];
