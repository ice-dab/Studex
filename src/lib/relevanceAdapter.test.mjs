// M8b R3 gelombang 3: tes logika murni (poin 21 + B8 + mock adapter).
// Jalankan: node --experimental-strip-types --test src/lib/relevanceAdapter.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { mockAskRelevance, tierOf } from "./relevanceMock.ts";

test("tierOf konsisten", () => {
  assert.equal(tierOf(85), "High");
  assert.equal(tierOf(60), "Medium");
  assert.equal(tierOf(30), "Low");
  assert.equal(tierOf(null), "Low");
});

// parseRelevanceQuestion / firstUrl hidup di ChatPane.tsx (klien); salin regex
// identik agar tes tidak mengimpor React (komponen "use client" perlu bundler).
const RELEVANCE_Q = /^\s*(relevan\s*kah|relevankah|adakah\s+ini\s+relevan|is\s+this\s+relevant|relevant\s*\?)\s*[:\-]?\s*/i;
function parseRelevanceQuestion(q) {
  const m = q.match(RELEVANCE_Q);
  if (!m) return null;
  const rest = q.slice(m[0].length).trim();
  return rest.length > 2 ? rest : null;
}
const URL_RE = /https?:\/\/\S+/i;
const firstUrl = (q) => (q.match(URL_RE) ? q.match(URL_RE)[0] : null);

test("parseRelevanceQuestion: prefiks dikenali (en + ms), sisanya = referensi", () => {
  assert.equal(parseRelevanceQuestion("relevan kah: AI in education effects"), "AI in education effects");
  assert.equal(parseRelevanceQuestion("Relevankah - https://researchportal.tuni.fi/x"), "https://researchportal.tuni.fi/x");
  assert.equal(parseRelevanceQuestion("is this relevant: Deep learning survey 2023"), "Deep learning survey 2023");
  assert.equal(parseRelevanceQuestion("relevant? Machine ethics review"), "Machine ethics review");
});

test("parseRelevanceQuestion: bukan pertanyaan relevansi -> null", () => {
  assert.equal(parseRelevanceQuestion("relevan kah"), null); // tanpa referensi
  assert.equal(parseRelevanceQuestion("what is AI education?"), null);
  assert.equal(parseRelevanceQuestion("ringkaskan dokumen ini"), null);
});

test("firstUrl: URL pertama dari chat; tanpa URL -> null", () => {
  assert.equal(firstUrl("baca ini https://researchportal.tuni.fi/doc/1 ya"), "https://researchportal.tuni.fi/doc/1");
  assert.equal(firstUrl("tidak ada link"), null);
});

test("mockAskRelevance: overlap konsep -> skor + rekomendasi konsisten", () => {
  const hi = mockAskRelevance({ reference: "AI in education effects", topic: "AI education" });
  assert.ok(hi.score >= 60, `skor >= 60: ${hi.score}`);
  assert.equal(hi.recommendation, "Include");
  assert.ok(hi.reason.length > 20);
  assert.ok(Array.isArray(hi.covered_concepts) && Array.isArray(hi.missing_concepts));

  const lo = mockAskRelevance({ reference: "Comments on my papers", topic: "AI education" });
  assert.ok(lo.score < 60, `skor < 60: ${lo.score}`);
  assert.equal(lo.recommendation, "Skip");
  assert.ok(lo.missing_concepts.length > 0);
});
