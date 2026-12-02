// RUN_ID=f2cfbca6-cdf4-40a4-83c0-a09a887b39f2
// Self-tests for /app/tools/pdf helpers, moved out of the production module
// (audit T9: top-level asserts executed on every production page-load).
// Run: node --test src/app/tools/pdf/helpers.test.mjs

import test from "node:test";
import assert from "node:assert/strict";

const MAX_MB = 25;

const exts = ["pdf", "md", "txt", "docx"];

function fileExt(name) {
  const i = name.lastIndexOf(".");
  if (i <= 0 || i === name.length - 1) return "";
  return name.slice(i + 1).toLowerCase();
}

function validateFile(name, sizeBytes) {
  const ext = fileExt(name);
  if (!exts.includes(ext)) {
    return { message: `Unsupported file type .${ext}. Allowed: ${exts.join(", ")}.` };
  }
  if (sizeBytes > MAX_MB * 1024 * 1024) {
    return { message: `File exceeds ${MAX_MB}MB limit.` };
  }
  return null;
}

const FROM_PDF_TARGETS = ["md", "txt", "docx", "html", "images"];
const TO_PDF_TARGETS = ["pdf"];

function isPdfSource(name) {
  return fileExt(name) === "pdf";
}

function targetsFor(name) {
  return isPdfSource(name) ? FROM_PDF_TARGETS : TO_PDF_TARGETS;
}

function defaultTarget(name) {
  return isPdfSource(name) ? "md" : "pdf";
}

function extForTarget(target) {
  return target === "images" ? "png" : target;
}

test("fileExt lowercases and handles no-ext", () => {
  assert.equal(fileExt("paper.PDF"), "pdf");
  assert.equal(fileExt("notes"), "");
});

test("validateFile accepts supported types and rejects others", () => {
  assert.equal(validateFile("a.pdf", 10), null);
  assert.equal(validateFile("a.md", 0), null);
  assert.match(validateFile("a.exe", 10)?.message ?? "", /Unsupported/);
});

test("validateFile enforces size limit", () => {
  assert.match(validateFile("a.pdf", MAX_MB * 1024 * 1024 + 1)?.message ?? "", /25MB/);
});

test("targets and defaults per source kind", () => {
  assert.equal(isPdfSource("x.pdf"), true);
  assert.equal(isPdfSource("x.md"), false);
  assert.equal(targetsFor("x.pdf").length, 5);
  assert.equal(targetsFor("x.txt")[0], "pdf");
  assert.equal(defaultTarget("x.pdf"), "md");
  assert.equal(defaultTarget("x.docx"), "pdf");
});

test("extForTarget mapping", () => {
  assert.equal(extForTarget("images"), "png");
  assert.equal(extForTarget("md"), "md");
});
