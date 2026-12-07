// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7: logika murni halaman proyek (tanpa import, bisa dites node --test).

export type ProjectRoute = { wid: string; pid: string } | null;

/** /workspace/{wid}/project/{pid} -> ids; selain itu null. */
export function parseProjectPath(pathname: string | null): ProjectRoute {
  const m = /^\/workspace\/([^/]+)\/project\/([^/]+)\/?$/.exec(pathname ?? "");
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

export type Mode = "chat" | "literature" | "assistant" | "advisor";
export const MODES: readonly Mode[] = ["chat", "literature", "assistant", "advisor"];
/** Mode yang butuh dokumen terpilih. */
export const needsDoc = (m: Mode): boolean => m === "assistant" || m === "advisor";
/** Mode yang butuh teks pertanyaan. */
export const needsText = (m: Mode): boolean => m !== "advisor";
/** Ekstensi yang diterima endpoint /api/research/advisor (sama dgn AdvisorPanel lama). */
export const ADVISOR_KINDS = ["pdf", "docx", "txt", "md", "pptx"] as const;
/** Kind yang diterima /api/research/ask (backend research_assistant.ask). */
export const ASK_KINDS = ["pdf", "txt", "docx", "pptx", "xlsx"] as const;
export function eligibleDocs<T extends { kind: string }>(docs: readonly T[], mode: Mode): T[] {
  const kinds: readonly string[] = mode === "advisor" ? ADVISOR_KINDS : ASK_KINDS;
  return docs.filter((d) => kinds.includes(d.kind));
}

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
