// RUN_ID=2e718809-bd86-476a-87ce-7240b4951fd5
// M8b-4 (sir 2026-12-05): parse citation block/json mentah yang bocor di
// jawaban Research Assistant. Penyebab: strip backend `re.sub(r"\s*\[[\s\S]*?\]\s*$", ...)`
// hanya membuang array TANPA fence; bila LLM memformat ```json\n[...]\n```
// atau "Note: The segment …" ikut terkirim, blok mentah dirender sebagai teks.
// Parser FE murni (tanpa backend): ekstrak citation array -> kartu sumber,
// buang fence/note internal-reasoning dari teks jawaban.
// Tes: splitAnswer.test.mjs (node --experimental-strip-types --test).

export interface ParsedCitation {
  page: number | null;
  snippet: string;
  title?: string | null;
}

export interface ParsedAnswer {
  /** teks jawaban bersih (tanpa fence json, tanpa array citation, tanpa Note internal). */
  text: string;
  /** citation ter-ekstrak dari blok mentah; kosong bila tidak ada. */
  citations: ParsedCitation[];
}

const FENCE_RE = /```(?:json)?\s*([\s\S]*?)```/gi;

/** Baris "Note: The segment/page …" = catatan internal komposer, bukan jawaban. */
const NOTE_LINE_RE = /^[ \t]*(?:Note|Catatan)\s*:.*$/gim;

function parseCitationItem(raw: unknown): ParsedCitation | null {
  if (typeof raw !== "object" || raw === null) return null;
  const o = raw as Record<string, unknown>;
  const page =
    typeof o.page === "number" ? o.page
    : typeof o.page === "string" && o.page.trim() !== "" && !Number.isNaN(Number(o.page)) ? Number(o.page)
    : null;
  const snippet =
    typeof o.snippet === "string" ? o.snippet
    : typeof o.text === "string" ? o.text
    : typeof o.quote === "string" ? o.quote
    : "";
  if (page === null && snippet.trim() === "") return null;
  return {
    page,
    snippet: snippet.replace(/\s+/g, " ").trim().slice(0, 300),
    title: typeof o.file_name === "string" ? o.file_name
      : typeof o.title === "string" ? o.title : null,
  };
}

/** Ambil array JSON citation pertama yang valid dari sebuah teks (dari dalam
 *  fence atau array telanjang di akhir jawaban). */
function extractCitations(text: string): { cites: ParsedCitation[]; rest: string } {
  const cites: ParsedCitation[] = [];
  let rest = text;

  // 1) fence ```json [...] ``` / ``` [...] ```
  rest = rest.replace(FENCE_RE, (full, body: string) => {
    try {
      const v = JSON.parse(body);
      if (Array.isArray(v)) {
        for (const c of v) {
          const p = parseCitationItem(c);
          if (p) cites.push(p);
        }
        return ""; // buang fence dari jawaban
      }
    } catch { /* bukan JSON valid -> biarkan apa adanya (bukan citation) */ }
    return full;
  });

  // 2) array telanjang [ {...}, ... ] di akhir jawaban (strip BE tak menangkap
  //    bila ada teks sesudahnya, mis. "Note: …")
  const arr = rest.match(/\[[\s\S]*\]\s*$/);
  if (arr) {
    try {
      const v = JSON.parse(arr[0]);
      if (Array.isArray(v)) {
        const parsed = v.map(parseCitationItem).filter((c): c is ParsedCitation => c !== null);
        // hanya dianggap citation bila mayoritas item valid (bukan array biasa
        // seperti daftar poin dalam jawaban)
        if (parsed.length > 0 && parsed.length >= v.length - 1) {
          cites.push(...parsed);
          rest = rest.slice(0, arr.index ?? 0);
        }
      }
    } catch { /* bukan array JSON -> biarkan */ }
  }

  return { cites, rest };
}

export function splitAnswer(answer: string): ParsedAnswer {
  let text = answer ?? "";
  // buang baris "Note: …" internal-reasoning lebih dulu: array citation sering
  // DIKUTI Note line, sehingga anchor `]$` (end-of-string) tidak pernah match.
  text = text.replace(NOTE_LINE_RE, "");
  const { cites, rest } = extractCitations(text);
  text = rest;
  // rapikan sisa fence kosong / whitespace berlebih
  text = text.replace(/```(?:json)?\s*```/g, "").trim();
  return { text, citations: cites };
}
