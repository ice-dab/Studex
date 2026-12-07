// RUN_ID=s1-20261206-owl
// Wave 3 FE S1: logika murni router intent (tanpa import, bisa dites node --test).
import test from "node:test";
import assert from "node:assert/strict";
import {
  parseProjectPath, typesLabel, validateUpload, formatSize, lastUpdated,
  isInstructionDoc, uploadErrorCode,
  routeAsk, intentLabel, toRouterPapers, qFromLitEmpty,
} from "./logic.ts";

test("parseProjectPath", () => {
  assert.deepEqual(parseProjectPath("/workspace/w1/project/p9"), { wid: "w1", pid: "p9" });
  assert.deepEqual(parseProjectPath("/workspace/w1/project/p9/"), { wid: "w1", pid: "p9" });
  // RUN_ID=s2ui-20261207-owl: halaman research terpisah resolve ke scope project.
  assert.deepEqual(parseProjectPath("/workspace/w1/project/p9/research"), { wid: "w1", pid: "p9" });
  assert.deepEqual(parseProjectPath("/workspace/w1/project/p9/research/"), { wid: "w1", pid: "p9" });
  assert.equal(parseProjectPath("/workspace/w1/project/p9/other"), null);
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

// ---- Wave 3: mapping respons router -> tipe bubble ----

test("routeAsk: intent lama (tanpa router) -> chat biasa", () => {
  const r = { session_id: "s1", answer: "hi", mode: "general", citations: [] };
  assert.deepEqual(routeAsk(r), { intent: "chat", papers: [], clarify: null, sourcesLink: null });
});

test("routeAsk: intent=literature -> papers dari search_results", () => {
  const r = {
    session_id: "s1", answer: "Ditemukan 2 paper", mode: "literature", citations: [],
    intent: "literature", router: { method: "rule", confidence: 0.95 },
    search_results: [{ title: "P1", doi: "10.1/x", year: 2024 }, { title: "P2" }],
    sources_link: { href: "/workspace/w/project/p?tab=sources", label: "Buka di Sources" },
  };
  assert.deepEqual(routeAsk(r), {
    intent: "literature",
    papers: [{ title: "P1", doi: "10.1/x", year: 2024 }, { title: "P2" }],
    clarify: null,
    sourcesLink: { href: "/workspace/w/project/p?tab=sources", label: "Buka di Sources" },
  });
});

test("routeAsk: intent=clarify -> clarify_options", () => {
  const r = {
    session_id: "s1", answer: "Aku belum yakin", mode: "clarify", citations: [],
    intent: "clarify", router: { method: "fallback", confidence: 0.5 },
    clarify_options: ["literature", "assistant", "advisor", "chat"],
  };
  assert.deepEqual(routeAsk(r), {
    intent: "clarify", papers: [],
    clarify: ["literature", "assistant", "advisor", "chat"], sourcesLink: null,
  });
});

test("routeAsk: intent=advisor tanpa dokumen -> chat jujur", () => {
  // advisor via router tapi dokumen tak ada (respons advisor_score kosong / field advisor hilang)
  const r = { session_id: "s1", answer: "ok", mode: "advisor", citations: [], intent: "advisor", router: { method: "rule", confidence: 0.9 } };
  assert.equal(routeAsk(r).intent, "chat"); // dokumen tidak ada -> bubble chat jujur
});

test("routeAsk: intent=advisor dengan hasil -> advisor", () => {
  const r = { session_id: "s1", answer: "Evaluasi proposal: 4/6", mode: "advisor", citations: [], intent: "advisor", advisor_score: 4, advisor_total: 6, router: { method: "rule", confidence: 0.9 } };
  assert.equal(routeAsk(r).intent, "advisor");
  assert.equal(routeAsk(r).papers.length, 0);
});

test("routeAsk: intent tak dikenal -> chat fallback", () => {
  const r = { session_id: "s1", answer: "x", mode: "general", citations: [], intent: "weird", router: { method: "llm", confidence: 0.7 } };
  assert.equal(routeAsk(r).intent, "chat");
});

test("intentLabel: label tombol clarify dari option", () => {
  assert.equal(intentLabel("literature"), "modeLit");
  assert.equal(intentLabel("assistant"), "modeAsst");
  assert.equal(intentLabel("advisor"), "modeAdv");
  assert.equal(intentLabel("chat"), "modeChat");
  assert.equal(intentLabel("weird"), "modeChat"); // fallback
});

test("toRouterPapers: field BE -> Paper FE (id stabil dari doi/url)", () => {
  const out = toRouterPapers([
    { title: "A", doi: "10.1/a", year: 2024, authors: ["X"], url: "u1", credibility: { score: 40, tier: "Low" } },
    { title: "B", url: "https://b.example/1", citation_count: 5 },
    { title: "C" },
  ]);
  assert.equal(out.length, 3);
  assert.equal(out[0].id, "10.1/a");
  assert.equal(out[0].doi, "10.1/a");
  assert.equal(out[0].source_url, "u1");
  assert.equal(out[0].year, 2024);
  assert.deepEqual(out[0].authors, ["X"]);
  assert.equal(out[0].citation_count, 0); // default 0 saat null
  assert.equal(out[1].id, "https://b.example/1");
  assert.equal(out[1].citation_count, 5);
  assert.equal(out[2].id, "C"); // fallback: judul (lowercase-slug? tidak — judul apa adanya)
  assert.equal(out[2].year, 0); // default 0
});

test("qFromLitEmpty: URL deep-link ?q= di-encode benar (spasi & karakter khusus)", () => {
  assert.equal(qFromLitEmpty("social media"), "/search?q=social%20media");
  assert.equal(qFromLitEmpty("a&b=c"), "/search?q=a%26b%3Dc");
  assert.equal(qFromLitEmpty("100% \"quoted\""), "/search?q=100%25%20%22quoted%22");
  assert.equal(qFromLitEmpty(""), "/search?q=");
});
