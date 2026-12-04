// M8: logika murni pop-up target (konversi + transkripsi). Tanpa import supaya bisa dites node --test.
// Katalog lengkap ada di FE agar jenis yang DIBLOKIR tetap tampil (dengan alasan); server
// (GET /api/convert|transcribe/targets) hanya mengembalikan yang boleh, jadi blokir = ada di katalog tapi tidak boleh.

export type Kind = "convert" | "transcribe";
export interface Target { ext: string; label: string; en: string; ms: string }
export type Reason = "same" | "unsupported" | null;
export interface TargetRow extends Target { reason: Reason }

export const CONVERT_ALL: readonly Target[] = [
  { ext: "pdf", label: "PDF", en: "Print-ready document, keeps layout.", ms: "Dokumen sedia cetak, susun atur kekal." },
  { ext: "txt", label: "Plain text", en: "Simple universal text, opens anywhere.", ms: "Teks ringkas universal, boleh dibuka di mana-mana." },
  { ext: "md", label: "Markdown", en: "Lightweight formatted text for notes and docs.", ms: "Teks berformat ringan untuk nota dan dokumen." },
  { ext: "docx", label: "Word", en: "Editable document for assignments and drafts.", ms: "Dokumen boleh sunting untuk tugasan dan draf." },
  { ext: "html", label: "Web page", en: "Page viewable in any web browser.", ms: "Halaman boleh dibuka dalam pelayar web." },
  { ext: "images", label: "Images (PNG)", en: "Each page becomes a PNG picture.", ms: "Setiap halaman menjadi gambar PNG." },
];

export const TRANSCRIBE_ALL: readonly Target[] = [
  { ext: "txt", label: "Plain text", en: "Transcript as simple searchable text.", ms: "Transkrip sebagai teks ringkas boleh cari." },
  { ext: "docx", label: "Word", en: "Formatted transcript with summary and quotes.", ms: "Transkrip berformat dengan ringkasan dan petikan." },
];

export function extOf(name: string): string {
  const i = name.lastIndexOf(".");
  return i > 0 && i < name.length - 1 ? name.slice(i + 1).toLowerCase() : "";
}

/** Yang benar-benar didukung POST /api/pdf/convert: PDF -> md/txt/docx/html/images; selain PDF -> pdf saja. */
export function supportedConvert(srcExt: string): string[] {
  return srcExt === "pdf" ? ["md", "txt", "docx", "html", "images"] : ["pdf"];
}

/** Baris pop-up: katalog penuh, tiap baris diberi alasan blokir. serverExts = hasil server (null = endpoint belum ada). */
export function buildRows(kind: Kind, srcExt: string, serverExts: readonly string[] | null): TargetRow[] {
  const all = kind === "convert" ? CONVERT_ALL : TRANSCRIBE_ALL;
  const can = kind === "convert" ? supportedConvert(srcExt) : all.map((t) => t.ext);
  return all.map((t) => {
    const same = t.ext === srcExt || (t.ext === "images" && srcExt === "png");
    const ok = !same && can.includes(t.ext) && (serverExts === null || serverExts.includes(t.ext));
    return { ...t, reason: same ? "same" : ok ? null : "unsupported" };
  });
}

export const firstOpen = (rows: readonly TargetRow[]): string | null => rows.find((r) => r.reason === null)?.ext ?? null;
