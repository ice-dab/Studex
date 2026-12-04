// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// Jalankan: node --experimental-strip-types --test src/components/project/logic.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import {
  parseProjectPath, typesLabel, validateUpload, formatSize, lastUpdated, needsDoc, needsText, eligibleDocs, isInstructionDoc, uploadErrorCode,
} from "./logic.ts";

test("parseProjectPath", () => {
  assert.deepEqual(parseProjectPath("/workspace/w1/project/p9"), { wid: "w1", pid: "p9" });
  assert.deepEqual(parseProjectPath("/workspace/w1/project/p9/"), { wid: "w1", pid: "p9" });
  assert.equal(parseProjectPath("/workspace/w1"), null);
  assert.equal(parseProjectPath(null), null);
});
test("typesLabel dari filetypes", () => {
  assert.equal(typesLabel(["pdf", "docx", "xlsx"], 25), "PDF, DOCX, XLSX · Max 25MB");
});
test("validateUpload", () => {
  const ex = ["pdf", "md"];
  assert.equal(validateUpload("a.pdf", 10, ex, 25), null);
  assert.deepEqual(validateUpload("a.exe", 10, ex, 25), { code: "type", ext: "exe" });
  assert.deepEqual(validateUpload("noext", 10, ex, 25), { code: "type", ext: "" });
  assert.deepEqual(validateUpload("A.PDF", 26 * 1024 * 1024, ex, 25), { code: "size", ext: "pdf" });
});
test("formatSize", () => {
  assert.equal(formatSize(512), "512 B");
  assert.equal(formatSize(2048), "2.0 KB");
  assert.equal(formatSize(3 * 1024 * 1024), "3.0 MB");
});
test("lastUpdated", () => {
  assert.equal(lastUpdated(null, []), null);
  assert.equal(lastUpdated("2026-01-01T00:00:00Z", ["2026-03-01T00:00:00Z", "2026-02-01T00:00:00Z"]), "2026-03-01T00:00:00Z");
});
test("mode rules", () => {
  assert.equal(needsDoc("advisor"), true);
  assert.equal(needsDoc("chat"), false);
  assert.equal(needsText("advisor"), false);
  assert.equal(needsText("literature"), true);
  const docs = [{ kind: "pdf" }, { kind: "md" }, { kind: "xlsx" }];
  assert.equal(eligibleDocs(docs, "advisor").length, 2); // pdf, md
  assert.equal(eligibleDocs(docs, "assistant").length, 2); // pdf, xlsx (md bukan kind /research/ask)
});

test("isInstructionDoc heuristik nama", () => {
  assert.equal(isInstructionDoc({ name: "Proposal Rubric.pdf" }), true);
  assert.equal(isInstructionDoc({ name: "garis_panduan_FYP.docx" }), true);
  assert.equal(isInstructionDoc({ name: "paper-on-sleep.pdf" }), false);
  assert.equal(isInstructionDoc({ name: "rubric.pdf", source: "search_saved" }), false);
});
test("uploadErrorCode", () => {
  assert.equal(uploadErrorCode(0), "offline");
  assert.equal(uploadErrorCode(413), "rejected");
  assert.equal(uploadErrorCode(500), "server");
  assert.equal(uploadErrorCode(null), "server");
});
