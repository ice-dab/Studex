"use client";

import { useSyncExternalStore } from "react";

// Shared prefers-reduced-motion flag (SSR-safe: server renders "false").
// ponytail: ceiling is a general useMediaQuery hook; add when a second query matters.
const listeners = new Set<() => void>();
let cached = false;

function subscribe(cb: () => void) {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

function getSnapshot() {
  return cached;
}

if (typeof window !== "undefined" && !("reducedMotionMql" in globalThis)) {
  const mql = window.matchMedia("(prefers-reduced-motion: reduce)");
  cached = mql.matches;
  const onchange = () => {
    cached = mql.matches;
    listeners.forEach((l) => l());
  };
  mql.addEventListener("change", onchange);
  (globalThis as Record<string, unknown>).reducedMotionMql = mql;
}

/** True when the user prefers reduced motion. Server snapshot: false. */
export function useReducedMotion(): boolean {
  return useSyncExternalStore(subscribe, getSnapshot, () => false);
}
