// RUN_ID=2e718809-bd86-476a-87ce-7240b4951fd5
// Jalankan: node --experimental-strip-types --test src/lib/citationParse.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { splitAnswer } from "./citationParse.ts";

test("fence ```json + citation array di-pindah ke panel, teks bersih", () => {
  const raw = `The paper uses a mixed-methods design.
Note: The segment on page 1 does not contain sample size.
\`\`\`json
[{"page": 1, "snippet": "We surveyed 120 students across three schools."}, {"page": 3, "snippet": "Interviews were semi-structured."}]
\`\`\``;
  const r = splitAnswer(raw);
  assert.equal(r.text, "The paper uses a mixed-methods design.");
  assert.equal(r.citations.length, 2);
  assert.equal(r.citations[0].page, 1);
  assert.match(r.citations[0].snippet, /^We surveyed 120 students/);
  assert.equal(r.citations[1].page, 3);
});

test("array telanjang di akhir jawaban + Note line ikut terbuang", () => {
  const raw = `Here is the answer about methodology.
[{"page": 2, "snippet": "The method is described in section 2."}]
Note: The segment index was not matched.`;
  const r = splitAnswer(raw);
  assert.equal(r.text, "Here is the answer about methodology.");
  assert.equal(r.citations.length, 1);
  assert.equal(r.citations[0].page, 2);
});

test("jawaban bersih tanpa citation tidak diubah", () => {
  const raw = "Simple answer. [1] refers to page 1 of the source.";
  const r = splitAnswer(raw);
  assert.equal(r.text, raw);
  assert.equal(r.citations.length, 0);
});

test("fence non-json dibiarkan (bukan citation)", () => {
  const raw = "Answer.\n```\ncode block\n```";
  const r = splitAnswer(raw);
  assert.match(r.text, /code block/);
  assert.equal(r.citations.length, 0);
});

test("field text dipakai bila snippet tidak ada (kontrak chatpdf)", () => {
  const raw = `Answer.\n\`\`\`json\n[{"page": 4, "text": "verbatim snippet from page four"}]\n\`\`\``;
  const r = splitAnswer(raw);
  assert.equal(r.citations.length, 1);
  assert.match(r.citations[0].snippet, /verbatim snippet/);
});

test("array biasa dalam jawaban tidak salah dianggap citation", () => {
  const raw = "Three steps: [read, extract, summarize] as shown.";
  const r = splitAnswer(raw);
  assert.match(r.text, /\[read, extract, summarize\]/);
  assert.equal(r.citations.length, 0);
});
