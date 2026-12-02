// node --test style: plain asserts, no framework, no deps
import {
  ACCEPTED_EXTS, MAX_MB, FROM_PDF_TARGETS, TO_PDF_TARGETS,
  fileExt, validateFile, isPdfSource, targetsFor, defaultTarget, extForTarget,
} from "../src/app/tools/pdf/helpers.ts";
import assert from "node:assert/strict";
import test from "node:test";

test("fileExt lowercases", () => {
  assert.equal(fileExt("paper.PDF"), "pdf");
  assert.equal(fileExt("notes"), "");
  assert.equal(fileExt(".hidden"), "");
  assert.equal(fileExt("a."), "");
});
test("validateFile rejects bad ext", () => {
  assert.match(validateFile("a.exe", 10).message, /Unsupported file type/);
});
test("validateFile rejects >25MB", () => {
  assert.match(validateFile("a.pdf", MAX_MB * 1024 * 1024 + 1).message, /25MB/);
});
test("validateFile accepts all four exts", () => {
  for (const e of ACCEPTED_EXTS) assert.equal(validateFile(`a.${e}`, 1), null);
});
test("direction: pdf -> multi targets", () => {
  assert.equal(isPdfSource("x.pdf"), true);
  assert.deepEqual(targetsFor("x.pdf"), [...FROM_PDF_TARGETS]);
  assert.equal(targetsFor("x.pdf").length, 5);
});
test("direction: md/txt/docx -> pdf round-trip", () => {
  for (const e of ["md", "txt", "docx"]) {
    assert.deepEqual(targetsFor(`x.${e}`), [...TO_PDF_TARGETS]);
    assert.equal(defaultTarget(`x.${e}`), "pdf");
  }
});
test("default from pdf is md", () => assert.equal(defaultTarget("x.pdf"), "md"));
test("extForTarget", () => {
  assert.equal(extForTarget("images"), "png");
  assert.equal(extForTarget("md"), "md");
});
