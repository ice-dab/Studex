// Logic check for src/lib/results.ts (project has no test runner). Run: node scripts/results.check.mjs
import ts from "typescript";
import fs from "fs";
import os from "os";
import path from "path";
import assert from "assert";

const out = ts.transpileModule(fs.readFileSync("src/lib/results.ts", "utf8"), {
  compilerOptions: { module: "ES2022", target: "ES2020" },
}).outputText;
const f = path.join(os.tmpdir(), "results-check.mjs");
fs.writeFileSync(f, out);
const r = await import(f);

const mk = (id, s, o = {}) => ({
  id, title: "T" + id, authors: ["Jane Q Doe"], year: 2020, citation_count: 1,
  is_retracted: false, doi: "10.1/x", journal: null, source_url: null,
  credibility_rubric: { score: s }, ...o,
});
const L = [mk(1, 40), mk(2, 90, { oa_url: "u" }), mk(3, 80, { is_retracted: true }), mk(4, 60, { doc_type: "article" })];
assert.deepEqual(r.applyFilters(L, r.EMPTY_FILTERS).map((j) => j.id), [2, 4, 1]); // desc, retracted hidden
assert.deepEqual(r.applyFilters(L, { ...r.EMPTY_FILTERS, showRetracted: true }).map((j) => j.id), [2, 4, 1, 3]); // retracted = 0
assert.deepEqual(r.applyFilters(L, { ...r.EMPTY_FILTERS, openAccess: true }).map((j) => j.id), [2]);
assert.deepEqual(r.applyFilters(L, { ...r.EMPTY_FILTERS, tier: "Medium" }).map((j) => j.id), [4]);
assert.deepEqual(r.applyFilters(L, { ...r.EMPTY_FILTERS, docType: "article" }).map((j) => j.id), [4]);
assert.deepEqual(r.applyFilters(L, { ...r.EMPTY_FILTERS, yearMin: 2021 }).map((j) => j.id), []);
assert.equal(r.paginate(Array(120).fill(0), 9, 50).page, 3);
assert.equal(r.paginate(Array(120).fill(0), 3, 50).items.length, 20);
assert.equal(r.citeApa(mk(1, 1)), "Doe, J. Q. (2020). T1. https://doi.org/10.1/x");
console.log("OK results.ts");
