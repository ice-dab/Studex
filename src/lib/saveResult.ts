// RUN_ID=s1-20261206-owl
// S1: helper murni untuk save-result (409=saved), sort kredibilitas, dan
// heuristic bahasa ID/BM query — dipakai ChatPane + search pages.
import type { Paper } from "./types";

/** S1 B3-UI: 409 dari POST from-paper = "sudah tersimpan" → sukses di UI. */
export type SaveOutcome = "saved" | "error" | "auth";
export function classifySaveError(status: number): SaveOutcome {
  if (status === 409) return "saved";
  if (status === 401) return "auth";
  return "error";
}

/** S1 F2: urut kredibilitas — client sort by credibility.score desc. */
export function sortByCredibility<T extends { credibility?: { score?: number } | null }>(
  papers: readonly T[],
): T[] {
  const s = (p: T) => p.credibility?.score ?? 0;
  return [...papers].sort((a, b) => s(b) - s(a));
}

/**
 * S1 UX-copy: heuristic ringan — query mengandung kata khas ID/BM?
 * Dipakai untuk memilih status loading "Menerjemahkan & mencari…".
 * Kata dipilih khas (tidak muncul di EN): kata bantu/penanda umum ID/BM.
 */
const IDBM_WORDS = new Set([
  // ID
  "yang", "dan", "dari", "untuk", "dengan", "pada", "adalah", "ini", "itu", "dalam",
  "terhadap", "pengaruh", "analisis", "kajian", "pembelajaran", "pendidikan",
  "penelitian", "penyakit", "peran", "sebagai", "oleh", "sebuah", "para", "antara",
  "bagaimana", "apakah", "mengapa", "sebab", "akibat", "hubungan", "metode", "dampak",
  "efektivitas", "implementasi", "evaluasi", "pengembangan", "penerapan", "tingkat",
  // BM (beririsan sebagian)
  "kesan", "kajian", "pengajuran", "pembelajaran", "pendidikan", "dalam", "ialah",
  "terhadap", "menggunakan", "bagaimana", "wajar", "bagi", "tanpa", "kerana",
  "sekolah", "pelajar", "guru", "universiti", "kos", "kerja", "kerja", "serta",
  "mengikut", "perkara", "sistem", "kaedah", "tahap", "berkaitan", "senarai",
  "murid", "berdasarkan", "hasil", "kertas", "penulisan", "tugasan",
]);

export function looksIndonesianOrMalay(query: string): boolean {
  const words = query.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  if (words.length === 0) return false;
  const hits = words.filter((w) => IDBM_WORDS.has(w)).length;
  // 1 kata khas cukup untuk query pendek; query panjang butuh >=2
  return words.length <= 3 ? hits >= 1 : hits >= 2;
}

/**
 * S1 W4 FIX-1: heuristik jujur status chat — kata penanda cari ATAU bahasa
 * non-EN (ID/BM). Bukan klasifikasi intent BE; hanya memilih label
 * "Menerjemahkan & mencari…" saat busy, sebelum respons router datang.
 */
const SEARCH_MARKER_WORDS = new Set([
  "find", "search", "cari", "carikan", "temukan", "tampilkan", "paper", "papers",
  "journal", "journals", "jurnal", "literature", "literatur", "article", "articles",
  "artikel", "study", "studies", "research",
]);

export function looksLikeSearchQuery(query: string): boolean {
  const words = query.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  if (words.some((w) => SEARCH_MARKER_WORDS.has(w))) return true;
  return looksIndonesianOrMalay(query);
}
