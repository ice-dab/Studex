// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7: logika murni halaman proyek (tanpa import runtime, bisa dites node --test).
// RUN_ID=s1-20261206-owl Wave 3: dropdown mode dihapus; logika mode lama
// (MODES/needsDoc/needsText/eligibleDocs) dihapus — router BE memutuskan.

export type ProjectRoute = { wid: string; pid: string } | null;

// RUN_ID=s2ui-20261207-owl: /research = halaman terpisah dalam scope project —
// segmen 3 opsional (hanya "research"), resolve tetap {wid, pid}.

/** /workspace/{wid}/project/{pid}[/research] -> ids; selain itu null. */
export function parseProjectPath(pathname: string | null): ProjectRoute {
  const m = /^\/workspace\/([^/]+)\/project\/([^/]+)(\/research)?\/?$/.exec(pathname ?? "");
  return m ? { wid: m[1], pid: m[2] } : null;
}

/** Teks dropzone dari GET /api/filetypes: "PDF, DOCX, ... · Max 25MB". */
export function typesLabel(exts: readonly string[], maxMb: number): string {
  return `${exts.map((e) => e.toUpperCase()).join(", ")} · Max ${maxMb}MB`;
}

/** null = lolos; selain itu kode galat (UI yang menerjemahkan). */
export function validateUpload(
  name: string,
  sizeBytes: number,
  exts: readonly string[],
  maxMb: number,
): { code: "type" | "size"; ext: string } | null {
  const i = name.lastIndexOf(".");
  const ext = i > 0 ? name.slice(i + 1).toLowerCase() : "";
  if (!exts.includes(ext)) return { code: "type", ext };
  if (sizeBytes > maxMb * 1024 * 1024) return { code: "size", ext };
  return null;
}

export function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/** Tanggal terbaru dari proyek + dokumen (ISO string) atau null. */
export function lastUpdated(createdAt: string | null | undefined, docDates: readonly string[]): string | null {
  const all = [createdAt, ...docDates].filter((d): d is string => !!d);
  if (!all.length) return null;
  return all.reduce((a, b) => (new Date(b).getTime() > new Date(a).getTime() ? b : a));
}

/** Ekstensi yang diterima endpoint /api/research/ask (backend research_assistant.ask). */
export const ASK_KINDS = ["pdf", "txt", "docx", "pptx", "xlsx"] as const;

/** Heuristik FE: backend tak punya tag dokumen instruksi (WsDocument.kind = tipe file saja). */
const INSTRUCTION_RE = /rubric|rubrik|guideline|garis[\s_-]*panduan|panduan|instruction|arahan|assignment|brief|marking|grading|syllabus|requirement/i;
export function isInstructionDoc(d: { name: string; source?: string }): boolean {
  return (d.source ?? "upload") === "upload" && INSTRUCTION_RE.test(d.name);
}

/** Kode galat unggah dari status HTTP (0 = jaringan putus). */
export function uploadErrorCode(status: number | null): "offline" | "rejected" | "server" {
  if (status === 0) return "offline";
  if (status === 400 || status === 413 || status === 415 || status === 422) return "rejected";
  return "server";
}

// ---- Wave 3 S1 F1: mapping respons router intent (backend memutuskan) ----
// Respons _do_ask Wave 2 (backend/app/projects.py): field lama tetap +
// intent ("chat"|"literature"|"assistant"|"advisor"|"clarify"),
// router {method, confidence}, papers bila literature (alias search_results),
// clarify_options bila clarify, advisor_score/advisor_total bila advisor+docs.

/** Paper ringkas dari BE router (search_results/_search_paper_out). */
export interface RouterPaper {
  title: string | null;
  doi?: string | null;
  url?: string | null;
  year?: number | null;
  authors?: string[] | null;
  venue?: string | null;
  citation_count?: number | null;
  relevance?: number | null;
  credibility_score?: number | null;
  tier?: "High" | "Medium" | "Low" | null;
  source_url?: string | null;
  [key: string]: unknown;
}

export interface RouterResponse {
  session_id: string;
  answer: string;
  mode: string;
  citations: unknown[];
  intent?: string;
  router?: { method: string; confidence: number };
  search_results?: RouterPaper[];
  papers?: RouterPaper[];
  clarify_options?: string[];
  sources_link?: { href: string; label: string } | null;
  advisor_score?: number;
  advisor_total?: number;
  [key: string]: unknown;
}

/** View tipis untuk routeAsk: WsAskResponse (interface tanpa index) cast aman. */
export function routeAskView(r: { session_id: string; answer: string; mode: string; citations: unknown[] }): RouteDecision {
  return routeAsk(r as unknown as RouterResponse);
}

export type RouteDecision = {
  intent: "chat" | "literature" | "clarify" | "advisor";
  papers: RouterPaper[];
  clarify: string[] | null;
  sourcesLink: { href: string; label: string } | null;
};

/**
 * Mapping respons ask -> keputusan render FE. FE TIDAK menambah heuristik
 * mode sendiri (kontrak S1 F1): murni membaca field router BE.
 * - literature -> papers (search_results; field papers = alias)
 * - clarify -> clarify_options (tombol pilihan)
 * - advisor dengan hasil (advisor_total > 0) -> advisor; tanpa dokumen
 *   (field skor hilang) -> chat jujur (jawaban BE sudah jujur)
 * - assistant/chat/tak dikenal/respons lama tanpa router -> chat biasa
 */
export function routeAsk(r: RouterResponse): RouteDecision {
  const papers = r.papers ?? r.search_results ?? [];
  const intent = r.intent;
  if (intent === "literature") {
    return { intent: "literature", papers, clarify: null, sourcesLink: r.sources_link ?? null };
  }
  if (intent === "clarify") {
    return { intent: "clarify", papers: [], clarify: r.clarify_options ?? [], sourcesLink: r.sources_link ?? null };
  }
  // advisor: hanya bila BE benar-benar menjalankan evaluasi (skor ada);
  // tanpa dokumen respons BE jujur -> render sebagai chat biasa.
  if (intent === "advisor" && (r.advisor_total ?? 0) > 0) {
    return { intent: "advisor", papers: [], clarify: null, sourcesLink: r.sources_link ?? null };
  }
  return { intent: "chat", papers: [], clarify: null, sourcesLink: r.sources_link ?? null };
}

/** Label tombol clarify (i18n C.modeX). */
export function intentLabel(option: string): "modeLit" | "modeAsst" | "modeAdv" | "modeChat" {
  switch (option) {
    case "literature": return "modeLit";
    case "assistant": return "modeAsst";
    case "advisor": return "modeAdv";
    default: return "modeChat";
  }
}

/**
 * Normalisasi paper router -> Paper FE (tampilan + tombol simpan).
 * Id stabil dari doi/url/judul (BE tidak mengirim id paper).
 */
export function toRouterPaper(p: RouterPaper): PaperLite {
  const url = p.url ?? p.source_url ?? null;
  return {
    id: p.doi || url || (p.title ?? "paper"),
    title: p.title ?? "",
    authors: p.authors ?? [],
    year: p.year ?? 0,
    citation_count: p.citation_count ?? 0,
    is_retracted: false,
    doi: p.doi ?? null,
    source_url: url,
    // s2uifinalfe2: bawa skor/tier (rubric penuh atau flat) supaya badge
    // PaperList + localStorage /search/{id} keduanya jalan.
    credibility: (p.credibility && typeof p.credibility === "object" && !Array.isArray(p.credibility))
      ? p.credibility as { score?: number | null; tier?: "High" | "Medium" | "Low" | null }
      : null,
    credibility_score: p.credibility_score ?? null,
    tier: p.tier ?? null,
  };
}
export function toRouterPapers(ps: RouterPaper[]): PaperLite[] {
  return ps.map(toRouterPaper);
}

/**
 * Subset Paper yang dipakai lit bubble. s2uifinalfe2: credibility optional —
 * BE router kirim credibility{score,tier,..} atau credibility_score+tier;
 * PaperList badge skor/tier baca dari sini (paperScore.ts adapter).
 */
export interface PaperLite {
  id: string;
  title: string;
  authors: string[];
  year: number;
  citation_count: number;
  is_retracted: boolean;
  doi: string | null;
  source_url: string | null;
  credibility?: { score?: number | null; tier?: "High" | "Medium" | "Low" | null } | null;
  credibility_score?: number | null;
  tier?: "High" | "Medium" | "Low" | null;
}

// S1 W3 R3: URL deep-link bubble lit kosong -> halaman Search (?q= diprefill + auto-run).
export function qFromLitEmpty(query: string): string {
  return `/search?q=${encodeURIComponent(query)}`;
}
