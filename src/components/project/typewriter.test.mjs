// RUN_ID=s1b-20261207-owl
// S1b #4: logika murni potong typewriter (tanpa DOM) — bisa dites node --test.
import test from "node:test";
import assert from "node:assert/strict";
import {
  typewriterStep,
  sliceVisible,
  typewriterDoneAt,
  TYPEWRITER_INTERVAL_MS,
  TYPEWRITER_MAX_MS,
} from "./typewriter.ts";

test("sliceVisible: potong di n karakter", () => {
  assert.equal(sliceVisible("halo dunia", 4), "halo");
  assert.equal(sliceVisible("halo", 99), "halo");
  assert.equal(sliceVisible("halo", 0), "");
  assert.equal(sliceVisible("", 3), "");
});

test("typewriterStep: langkah kecil untuk teks pendek (1 char per tick)", () => {
  assert.equal(TYPEWRITER_INTERVAL_MS, 12);
  assert.equal(typewriterStep(10), 1);
  assert.equal(typewriterStep(100), 1);
});

test("typewriterStep: adaptif untuk teks panjang — total <= ~1,2 dtk", () => {
  const step = typewriterStep(5000);
  assert.ok(step > 1, `step harus >1 untuk 5000 char, dapat ${step}`);
  const ticks = Math.ceil(5000 / step);
  assert.ok(
    ticks * TYPEWRITER_INTERVAL_MS <= TYPEWRITER_MAX_MS,
    `ticks ${ticks} x ${TYPEWRITER_INTERVAL_MS}ms melebihi ${TYPEWRITER_MAX_MS}ms`,
  );
});

test("typewriterDoneAt: mencapai panjang penuh dalam batas waktu", () => {
  assert.ok(typewriterDoneAt(0) === 0);
  assert.ok(typewriterDoneAt(50) <= TYPEWRITER_MAX_MS);
  assert.ok(typewriterDoneAt(2000) <= TYPEWRITER_MAX_MS);
  assert.ok(typewriterDoneAt(20000) <= TYPEWRITER_MAX_MS);
});

test("typewriterStep: monoton — teks lebih panjang => langkah >= teks pendek", () => {
  assert.ok(typewriterStep(5000) >= typewriterStep(100));
  assert.ok(typewriterStep(20000) >= typewriterStep(5000));
});
