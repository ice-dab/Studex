// RUN_ID=s1-20261206-owl
// Jalankan: node --experimental-strip-types --test src/lib/notice.test.mjs
// S1 B3-UI: makeAutoDismiss merah-dulu — notice auto-dismiss 3-5 dtk.
import test from "node:test";
import assert from "node:assert/strict";
import { makeAutoDismiss } from "./notice.ts";

test("makeAutoDismiss: schedule set notice lalu auto-dismiss via timer", () => {
  const state = [];
  const timers = [];
  const fakeSetTimeout = (fn, ms) => { timers.push({ fn, ms }); return timers.length; };
  const fakeClearTimeout = () => {};
  const d = makeAutoDismiss((n) => state.push(n), fakeSetTimeout, fakeClearTimeout);
  d.schedule("Saved");
  assert.deepEqual(state, ["Saved"]);
  assert.equal(timers.length, 1);
  assert.equal(timers[0].ms, 4000);
  timers[0].fn(); // trigger timeout
  assert.deepEqual(state, ["Saved", null]);
});

test("makeAutoDismiss: schedule kedua membatalkan timer pertama", () => {
  const cleared = [];
  const handles = [];
  const fakeSetTimeout = (fn, ms) => { handles.push({ fn, ms, id: handles.length + 1 }); return handles[handles.length - 1].id; };
  const fakeClearTimeout = (h) => cleared.push(h);
  const d = makeAutoDismiss(() => {}, fakeSetTimeout, fakeClearTimeout);
  d.schedule("A");
  d.schedule("B", 3000);
  // timer pertama harus dibatalkan saat schedule kedua
  assert.deepEqual(cleared, [1]);
  assert.equal(handles.length, 2);
  assert.equal(handles[1].ms, 3000);
});

test("makeAutoDismiss: clear menyembunyikan + membatalkan timer", () => {
  const state = [];
  const cleared = [];
  const handles = [];
  const fakeSetTimeout = (fn, ms) => { handles.push({ fn, ms, id: handles.length + 1 }); return handles[handles.length - 1].id; };
  const fakeClearTimeout = (h) => cleared.push(h);
  const d = makeAutoDismiss((n) => state.push(n), fakeSetTimeout, fakeClearTimeout);
  d.schedule("A");
  d.clear();
  assert.deepEqual(state, ["A", null]);
  assert.deepEqual(cleared, [1]);
});

// S1 B2/ChatPane: 409 dari savePaper = sukses (saved), bukan error.
// S1 F2: sort kredibilitas. S1 UX-copy: heuristic bahasa ID/BM.
// S1 W4 FIX-1: heuristik status chat (marker cari / non-EN).
test("looksLikeSearchQuery: marker cari atau bahasa non-EN", async () => {
  const { looksLikeSearchQuery } = await import("./saveResult.ts");
  // gate item 1: query topik ID misi -> status "Menerjemahkan & mencari…"
  assert.equal(looksLikeSearchQuery("pengaruh media sosial terhadap prestasi belajar mahasiswa"), true);
  // EN dengan kata cari -> true (literature search EN tetap "Translating & searching…")
  assert.equal(looksLikeSearchQuery("find papers on social media and student academic performance"), true);
  assert.equal(looksLikeSearchQuery("search journals about sleep and memory"), true);
  assert.equal(looksLikeSearchQuery("cari jurnal tentang pendidikan"), true);
  // chat biasa EN tanpa marker -> false ("Menyusun jawaban…")
  assert.equal(looksLikeSearchQuery("summarize my document"), false);
  assert.equal(looksLikeSearchQuery("what does this paragraph mean?"), false);
  assert.equal(looksLikeSearchQuery(""), false);
});

test("classifySaveError / sortByCredibility / looksIndonesianOrMalay", async () => {
  const { classifySaveError, sortByCredibility, looksIndonesianOrMalay } = await import("./saveResult.ts");
  assert.equal(classifySaveError(409), "saved");
  assert.equal(classifySaveError(500), "error");
  assert.equal(classifySaveError(401), "auth");
  assert.equal(classifySaveError(403), "error");

  const papers = [
    { id: "1", credibility: { score: 20 } },
    { id: "2", credibility: { score: 90 } },
    { id: "3", credibility: { score: 55 } },
  ];
  assert.deepEqual(sortByCredibility(papers).map((p) => p.id), ["2", "3", "1"]);
  const mixed = [{ id: "a" }, { id: "b", credibility: { score: 5 } }];
  assert.deepEqual(sortByCredibility(mixed).map((p) => p.id), ["b", "a"]);

  assert.equal(looksIndonesianOrMalay("pengaruh pembelajaran mesin terhadap pendidikan"), true);
  assert.equal(looksIndonesianOrMalay("kesan pembelajaran dalam pendidikan"), true);
  assert.equal(looksIndonesianOrMalay("machine learning in education"), false);
  assert.equal(looksIndonesianOrMalay("the effect of climate policy"), false);
  assert.equal(looksIndonesianOrMalay(""), false);
});
