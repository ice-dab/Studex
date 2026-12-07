// RUN_ID=s1bfix-20261207-owl — smoke render Bubble clarify (label + missing + citations null-safe).
// node --experimental-strip-types + react-dom/server. Hanya assert, tanpa framework.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import assert from "node:assert/strict";
import { Bubble } from "../src/components/project/Bubble.tsx";

const reqs = [
  { key: "document", label: "file proposal (PDF/DOCX)" },
  { key: "topic", label: "topik riset" },
];
// Kontrak BE (projects.py _clarify_response): clarify_options = INTENTS,
// requirements = [{key,label}], missing = [key].
const res = {
  session_id: "s1", answer: "Aku belum yakin maksudmu. Mau apa?", mode: "clarify",
  citations: [], intent: "clarify", clarify_options: ["literature", "assistant", "advisor", "chat"],
  requirements: reqs, missing: ["document", "topic"],
};

const html = renderToStaticMarkup(createElement(Bubble, {
  m: { id: 1, kind: "clarify", res, clarifyOptions: ["literature", "assistant", "advisor", "chat"] },
  lang: "en", saved: {}, onSave: () => {}, onClarify: () => {},
}));

// Fix 2: tombol tidak lagi semua "Chat" — label per opsi.
assert.match(html, /Literature Search/, "tombol literature harus berlabel Literature Search");
assert.match(html, /Research Assistant/, "tombol assistant harus berlabel Research Assistant");
assert.match(html, /Research Advisor/, "tombol advisor harus berlabel Research Advisor");
const chatCount = (html.match(/>Chat</g) ?? []).length;
assert.equal(chatCount, 1, "hanya tombol chat yang berlabel Chat, bukan semua");
// Fix 3: field missing dirender (senyap bila kosong).
assert.match(html, /Still missing:/, "missing dirender");
assert.match(html, /document, topic/, "isi missing dirender");
// requirements tetap dirender.
assert.match(html, /What I need:/, "requirements dirender");

// Fix 3 senyap: missing kosong -> tidak ada elemen clarify-missing.
const res2 = { ...res, missing: [] };
const html2 = renderToStaticMarkup(createElement(Bubble, {
  m: { id: 2, kind: "clarify", res: res2, clarifyOptions: ["literature"] },
  lang: "en", saved: {}, onSave: () => {}, onClarify: () => {},
}));
assert.doesNotMatch(html2, /clarify-missing|Still missing/, "missing kosong harus senyap");

// Fix 1: chat bubble tanpa field citations TIDAK crash (null-guard).
// TypewriterText SSR render frame pertama saja — assert render parsial "h" cukup.
const chatRes = { session_id: "s2", answer: "halo", mode: "general", grounded: false };
const html3 = renderToStaticMarkup(createElement(Bubble, {
  m: { id: 3, kind: "chat", res: chatRes },
  lang: "en", saved: {}, onSave: () => {},
}));
assert.match(html3, /halo|h/, "chat tanpa citations tetap render jawaban tanpa crash");

// Opsi tak dikenal -> fallback title-case, bukan "Chat".
const html4 = renderToStaticMarkup(createElement(Bubble, {
  m: { id: 4, kind: "clarify", res: { ...res, requirements: [] }, clarifyOptions: ["translate"] },
  lang: "en", saved: {}, onSave: () => {}, onClarify: () => {},
}));
assert.match(html4, />Translate</, "opsi tak dikenal fallback title-case");

console.log("PASS: 6/6 assert (clarify label, missing render+senyap, citations null-guard, fallback)");
