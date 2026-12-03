// RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a
// Pure helpers for the Research Assistant page (/app/tools/research).
// Kept UI-free so they can be unit-tested with node --test.

import { ACCEPTED_EXTS } from "@/lib/accepted";
export { ACCEPTED_EXTS };

export const MAX_MB = 25;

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

export function validateQuestion(q: string): PickError | null {
  const t = q.trim();
  if (!t) return { message: "Enter a question about your document." };
  if (t.length > 500) return { message: "Question is too long (max 500 characters)." };
  return null;
}

// Honest mode label — locked contract: mode is "ilmu" | "extractive".
export function modeLabel(mode: string): string {
  if (mode === "ilmu") return "ILMU (internal, free)";
  return "extractive mode (no AI)";
}

// Error message for /api/research/ask failures (403 = file not owned, 404 = not indexed yet).
export function askErrorMessage(status: number, body: string): string {
  if (status === 400) return "That question could not be processed. Check the file and question, then try again.";
  if (status === 403) return "This file does not belong to your account. Upload it again from this page.";
  if (status === 404) return "This document is not available for research. Re-upload it, then ask again.";
  if (status === 422) return "Some citations were missing, so the answer was withheld. Please try again.";
  return `Research failed (server error ${status}). ${body.slice(0, 200)}`;
}
