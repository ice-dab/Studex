// Jalankan: node --experimental-strip-types --test src/components/m8/targets.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { buildRows, firstOpen, extOf, supportedConvert } from "./targets.ts";

const by = (rows) => Object.fromEntries(rows.map((r) => [r.ext, r.reason]));

test("pdf: pdf sendiri TIDAK ada di katalog sebagai pilihan sama; images terbuka", () => {
  const r = by(buildRows("convert", "pdf", null));
  assert.equal(r.pdf, "same");
  assert.equal(r.md, null); assert.equal(r.txt, null); assert.equal(r.docx, null); assert.equal(r.html, null); assert.equal(r.images, null);
});
test("docx: jenis sama diblokir (same), non-pdf lain unsupported, hanya pdf terbuka", () => {
  const r = by(buildRows("convert", "docx", null));
  assert.equal(r.docx, "same");
  assert.equal(r.pdf, null);
  for (const k of ["txt", "md", "html", "images"]) assert.equal(r[k], "unsupported");
});
test("txt dan md: jenis sama diblokir", () => {
  assert.equal(by(buildRows("convert", "txt", null)).txt, "same");
  assert.equal(by(buildRows("convert", "md", null)).md, "same");
});
test("server mempersempit: ext di luar daftar server = unsupported", () => {
  const r = by(buildRows("convert", "pdf", ["md", "txt"]));
  assert.equal(r.md, null); assert.equal(r.docx, "unsupported");
});
test("transcribe: txt + docx terbuka untuk media", () => {
  const rows = buildRows("transcribe", "mp3", null);
  assert.deepEqual(rows.map((x) => x.reason), [null, null]);
  assert.equal(firstOpen(rows), "txt");
});
test("firstOpen null bila semua terblokir", () => {
  assert.equal(firstOpen(buildRows("convert", "pdf", [])), null);
});
test("extOf + supportedConvert", () => {
  assert.equal(extOf("A.B.PDF"), "pdf"); assert.equal(extOf("noext"), "");
  assert.deepEqual(supportedConvert("png"), ["pdf"]);
});
