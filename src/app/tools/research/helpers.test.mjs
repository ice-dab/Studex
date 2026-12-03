// RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a
// Self-tests for /app/tools/research helpers.
// Run: node --test src/app/tools/research/helpers.test.mjs

import test from "node:test";
import assert from "node:assert/strict";
import { ACCEPTED_EXTS } from "../../../lib/accepted.ts";

const MAX_MB = 25;

function fileExt(name) {
  const i = name.lastIndexOf(".");
  if (i <= 0 || i === name.length - 1) return "";
  return name.slice(i + 1).toLowerCase();
}

function validateFile(name, sizeBytes) {
  const ext = fileExt(name);
  if (!ACCEPTED_EXTS.includes(ext)) {
    return { message: `Unsupported file type .${ext}. Allowed: ${ACCEPTED_EXTS.join(", ")}.` };
  }
  if (sizeBytes > MAX_MB * 1024 * 1024) {
    return { message: `File exceeds ${MAX_MB}MB limit.` };
  }
  return null;
}

function validateQuestion(q) {
  const t = q.trim();
  if (!t) return { message: "Enter a question about your document." };
  if (t.length > 500) return { message: "Question is too long (max 500 characters)." };
  return null;
}

function modeLabel(mode) {
  if (mode === "ilmu") return "ILMU (internal, free)";
  return "extractive mode (no AI)";
}

function askErrorMessage(status, body) {
  if (status === 400) return "That question could not be processed. Check the file and question, then try again.";
  if (status === 403) return "This file does not belong to your account. Upload it again from this page.";
  if (status === 404) return "This document is not available for research. Re-upload it, then ask again.";
  if (status === 422) return "Some citations were missing, so the answer was withheld. Please try again.";
  return `Research failed (server error ${status}). ${body.slice(0, 200)}`;
}

test("fileExt lowercases and handles no-ext", () => {
  assert.equal(fileExt("notes.MD"), "md");
  assert.equal(fileExt("notes"), "");
});

test("validateFile accepts supported types and rejects others", () => {
  assert.equal(validateFile("a.pdf", 10), null);
  assert.equal(validateFile("a.docx", 0), null);
  assert.equal(validateFile("deck.pptx", 10), null); // BUG5: pptx now accepted (BE /ask supports it)
  assert.match(validateFile("a.png", 10)?.message ?? "", /Unsupported/);
});

test("validateFile enforces size limit", () => {
  assert.match(validateFile("a.txt", MAX_MB * 1024 * 1024 + 1)?.message ?? "", /25MB/);
});

test("validateQuestion: empty, whitespace, too long, ok", () => {
  assert.match(validateQuestion("")?.message ?? "", /Enter a question/);
  assert.match(validateQuestion("   ")?.message ?? "", /Enter a question/);
  assert.match(validateQuestion("x".repeat(501))?.message ?? "", /500 characters/);
  assert.equal(validateQuestion("  What is BM25? "), null);
});

test("modeLabel is honest per contract", () => {
  assert.equal(modeLabel("ilmu"), "ILMU (internal, free)");
  assert.equal(modeLabel("extractive"), "extractive mode (no AI)");
  assert.equal(modeLabel("anything-else"), "extractive mode (no AI)");
});

test("askErrorMessage maps contract statuses to human messages", () => {
  assert.match(askErrorMessage(403, ""), /does not belong/);
  assert.match(askErrorMessage(404, ""), /not available/);
  assert.match(askErrorMessage(422, ""), /citations were missing/);
  assert.match(askErrorMessage(500, "boom"), /500/);
});
