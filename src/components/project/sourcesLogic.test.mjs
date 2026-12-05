import test from "node:test";
import assert from "node:assert/strict";
// Jalankan: node --experimental-strip-types --test src/components/project/sourcesLogic.test.mjs
import { tierOf, scoreTiers, sourceScores, formatCitation, CITE_STYLES } from "./sourcesLogic.ts";

test("tierOf konsisten dengan angka (B4e)", () => {
  assert.equal(tierOf(85), "High");
  assert.equal(tierOf(75), "High");
  assert.equal(tierOf(74), "Medium");
  assert.equal(tierOf(50), "Medium");
  assert.equal(tierOf(49), "Low");
  assert.equal(tierOf(0), "Low");
  assert.equal(tierOf(null), "Low");
  assert.equal(tierOf(undefined), "Low");
});

test("scoreTiers relevansi dan kredibilitas terpisah", () => {
  const t = scoreTiers({ relevance: 85, credibility: 20 });
  assert.equal(t.relevance, "High");
  assert.equal(t.credibility, "Low");
});

test("sourceScores: relevansi opsional, kredibilitas dari Paper.credibility.score", () => {
  assert.deepEqual(sourceScores({ credibility: { score: 85 } }), { relevance: null, credibility: 85 });
  assert.deepEqual(sourceScores({ credibility: { score: 30 }, relevance: 80 }), { relevance: 80, credibility: 30 });
  assert.deepEqual(sourceScores({ relevance: 55 }), { relevance: 55, credibility: null });
});

test("formatCitation 4 gaya", () => {
  const p = { title: "AI in education", authors: ["Gema Lusztig", "Ada Lovelace"], year: 2021, venue: "J. Learn. Sci.", doi: "10.1/x", source_url: null };
  assert.match(formatCitation(p, "apa"), /Lusztig, G., & Lovelace, A\. \(2021\)\. AI in education\. J\. Learn\. Sci\. https:\/\/doi\.org\/10\.1\/x/);
  assert.match(formatCitation(p, "mla"), /Gema Lusztig\. "AI in education\." J\. Learn\. Sci\., 2021, https:\/\/doi\.org\/10\.1\/x\./);
  assert.match(formatCitation(p, "ieee"), /Lusztig G\. et al\., "AI in education," J\. Learn\. Sci\., 2021\. \[Online\]\. Available: https:\/\/doi\.org\/10\.1\/x/);
  assert.match(formatCitation(p, "bibtex"), /@article\{lusztig2021,(\n.*)+author.*Gema Lusztig and Ada Lovelace/);
  assert.equal(CITE_STYLES.length, 4);
  // 1 penulis tidak memakai "et al."
  const one = formatCitation({ ...p, authors: ["Gema Lusztig"] }, "ieee");
  assert.equal(one.includes("et al."), false);
});
