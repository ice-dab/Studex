// Pure helpers for the PDF Converter page (/app/tools/pdf).
// Kept UI-free so they can be unit-tested with node --test.

export const ACCEPTED_EXTS = ["pdf", "md", "txt", "docx"] as const;
export type AcceptedExt = (typeof ACCEPTED_EXTS)[number];

export const MAX_MB = 25;

export const FROM_PDF_TARGETS = ["md", "txt", "docx", "html", "images"] as const;
export const TO_PDF_TARGETS = ["pdf"] as const;

export type PdfTarget = (typeof FROM_PDF_TARGETS)[number] | (typeof TO_PDF_TARGETS)[number];

export interface PickError {
  message: string;
}

export function fileExt(name: string): string {
  const i = name.lastIndexOf(".");
  if (i <= 0 || i === name.length - 1) return "";
  return name.slice(i + 1).toLowerCase();
}

export function validateFile(name: string, sizeBytes: number): PickError | null {
  const ext = fileExt(name);
  if (!(ACCEPTED_EXTS as readonly string[]).includes(ext)) {
    return { message: `Unsupported file type .${ext}. Allowed: ${ACCEPTED_EXTS.join(", ")}.` };
  }
  if (sizeBytes > MAX_MB * 1024 * 1024) {
    return { message: `File exceeds ${MAX_MB}MB limit.` };
  }
  return null;
}

// ponytail: detection from filename only; backend kind is authoritative on convert errors.
export function isPdfSource(name: string): boolean {
  return fileExt(name) === "pdf";
}

export function targetsFor(name: string): readonly PdfTarget[] {
  return isPdfSource(name) ? FROM_PDF_TARGETS : TO_PDF_TARGETS;
}

export function defaultTarget(name: string): PdfTarget {
  return isPdfSource(name) ? "md" : "pdf";
}

export function extForTarget(target: PdfTarget): string {
  return target === "images" ? "png" : target;
}

export function assert(a: unknown, msg: string): asserts a {
  if (!a) throw new Error(`FAIL: ${msg}`);
}

assert(fileExt("paper.PDF") === "pdf", "ext lowercased");
assert(fileExt("notes") === "", "no ext");
assert(validateFile("a.pdf", 10) === null, "valid pdf");
assert(validateFile("a.md", 0) === null, "valid md");
assert(validateFile("a.exe", 10)?.message.includes("Unsupported") === true, "bad ext rejected");
assert(
  validateFile("a.pdf", MAX_MB * 1024 * 1024 + 1)?.message.includes("25MB") === true,
  "size limit",
);
assert(isPdfSource("x.pdf") === true, "pdf source");
assert(isPdfSource("x.md") === false, "md not pdf source");
assert(targetsFor("x.pdf").length === 5, "5 targets from pdf");
assert(targetsFor("x.txt")[0] === "pdf", "txt -> pdf round-trip");
assert(defaultTarget("x.pdf") === "md", "default from pdf is md");
assert(defaultTarget("x.docx") === "pdf", "default to pdf");
assert(extForTarget("images") === "png", "images ext");
assert(extForTarget("md") === "md", "md ext");

console.log("pdf-convert helpers: all asserts passed");
