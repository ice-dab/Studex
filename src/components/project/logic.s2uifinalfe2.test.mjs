// RUN_ID=s2uifinalfe2 — test logika murni s2uifinal-FE run-2.
// paperScore.ts import alias @/lib/results tak ter-resolve node --test murni;
// adapter disalin literal ke sini dan scoreOf/tierOf diimport dari
// ../../lib/results.ts (tanpa alias) — logika uji SAMA dengan produksi.
import test from "node:test";
import assert from "node:assert/strict";
import { scoreOf, tierOf } from "../../lib/results.ts";
import { toRouterPapers } from "./logic.ts";

const paperScoreTier = (p) => {
  const rubric =
    p.credibility && typeof p.credibility === "object" && !Array.isArray(p.credibility)
      ? p.credibility
      : null;
  const flat = { score: p.credibility_score, tier: p.tier };
  const j = {
    credibility_rubric: rubric || (flat.score != null || flat.tier != null ? flat : null),
    score_tier: p.tier ?? (rubric?.tier ?? null),
  };
  const score = scoreOf(j);
  const tier = tierOf(j);
  if (score === 0 && tier === "Low" && p.credibility == null && p.credibility_score == null) return null;
  return { score, tier };
};

test("paperScoreTier: rubric penuh BE (credibility{score,tier})", () => {
  const s = paperScoreTier({ credibility: { score: 82, tier: "High" } });
  assert.equal(s.score, 82);
  assert.equal(s.tier, "High");
});

test("paperScoreTier: flat BE (credibility_score + tier) — tierOf pakai score_tier", () => {
  const s = paperScoreTier({ credibility_score: 60, tier: "Medium" });
  assert.equal(s.score, 60);
  assert.equal(s.tier, "Medium");
});

test("paperScoreTier: flat skor tanpa tier -> tierOf derivasi dari skor (score>=75 High)", () => {
  const s = paperScoreTier({ credibility_score: 80 });
  assert.equal(s.score, 80);
  assert.equal(s.tier, "High");
});

test("paperScoreTier: tanpa skor/tier -> null (badge tidak dirender)", () => {
  assert.equal(paperScoreTier({ title: "X" }), null);
});

test("toRouterPapers: bawa credibility/tier dari RouterPaper (badge + localStorage)", () => {
  const out = toRouterPapers([{ title: "A", doi: "10.1/a", credibility_score: 55, tier: "Medium" }]);
  assert.equal(out[0].credibility_score, 55);
  assert.equal(out[0].tier, "Medium");
});

test("openSession mapping: r.papers ?? r.search_results (row lama -> [])", () => {
  // pola mapping ChatPane.openSession: papers = raw.papers ?? raw.search_results ?? []
  const withPapers = { papers: [{ title: "A", doi: "10.1/a" }], search_results: [] };
  const withLegacy = { search_results: [{ title: "B", url: "https://b.example/1" }] };
  const rowLama = {};
  const pick = (r) => toRouterPapers(r.papers ?? r.search_results ?? []);
  assert.equal(pick(withPapers)[0].id, "10.1/a");
  assert.equal(pick(withLegacy)[0].id, "https://b.example/1");
  assert.deepEqual(pick(rowLama), []);
});
