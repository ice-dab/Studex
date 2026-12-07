"use client";

// Orchestration timeline — ALL timing constants live HERE (spec §6).
// Hero entrance, board step engine, and demo signal-fill timings are derived
// from these numbers; no magic timing numbers scattered in components.
// RUN_ID=hero-20261207-owl

export const RUN_ID = "hero-20261207-owl";

export type CubicBezier = [number, number, number, number];

/* ---------- 1. Hero entrance timeline (ms) ---------- */
export const HERO_TIMING = {
  pill: 150,
  headlineStagger: [250, 400, 550] as [number, number, number], // 3 lines, 150ms apart
  paragraph: 750,
  buttons: 900,
  stats: 1050,
  fadeDuration: 500,
  board: 350, // board enters ~100ms after the first text
  boardDuration: 700,
  boardRise: 24,
  boardScaleFrom: 0.98,
  textReadyAt: 1300, // parent variants complete -> heroReady flips true
} as const;

/* ---------- 2. Headline line reveal ---------- */
export const LINE_REVEAL = {
  duration: 700,
  yFrom: "110%",
  maskPaddingBottom: "0.12em", // descender room (g, y, p) — net CLS 0 via matching negative margin
} as const;

/* ---------- 3. Progress board "SITUDEX / SEARCH" ---------- */
export const BOARD = {
  stepDuration: 3500, // STEP_DURATION ~3.5s (centralized, spec §3b)
  typeMsPerChar: 45, // query typing cadence inside the board demo
  dotSpring: { type: "spring", stiffness: 420, damping: 32 },
} as const;

/* ---------- 4. "Watch the badges" signal fill ---------- */
export const SIGNAL_FILL = {
  ringDuration: 900,
  barDuration: 600,
  barStagger: 120,
} as const;

/* ---------- Shared ---------- */
export const EASE_OUT_EXPO: CubicBezier = [0.22, 1, 0.36, 1];
