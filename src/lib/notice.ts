"use client";
// RUN_ID=s1-20261206-owl
// S1 B3-UI: helper banner auto-dismiss — dipakai ChatPane (save notice),
// DraftEditor (saved), ResultsList (notice). Satu helper kecil, timer bisa
// di-inject untuk test (lihat notice.test.mjs, node --test).
import { useCallback, useRef, useState } from "react";

export type AutoDismiss = {
  /** Tampilkan teks; otomatis hilang setelah `ms` (default 4000, spek 3-5 dtk). */
  schedule: (text: string, ms?: number) => void;
  /** Sembunyikan sekarang + batalkan timer. */
  clear: () => void;
};

/**
 * useState string|null + auto-dismiss via setTimeout. React hook.
 * makeAutoDismiss (non-hook di bawah) adalah core murni yang diuji unit.
 */
export function useAutoDismiss(ms = 4000): {
  notice: string | null;
  set: (text: string | null) => void;
  show: (text: string) => void;
  hide: () => void;
} {
  const [notice, set] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const show = useCallback((text: string) => {
    if (timer.current !== null) clearTimeout(timer.current);
    set(text);
    timer.current = setTimeout(() => set(null), ms);
  }, [ms]);
  const hide = useCallback(() => {
    if (timer.current !== null) clearTimeout(timer.current);
    set(null);
  }, []);
  return { notice, set, show, hide };
}

/** Core murni (tanpa React) — diuji di notice.test.mjs. */
export function makeAutoDismiss(
  set: (text: string | null) => void,
  setTimeoutFn: typeof setTimeout = setTimeout,
  clearTimeoutFn: typeof clearTimeout = clearTimeout,
): AutoDismiss {
  let timer: ReturnType<typeof setTimeoutFn> | null = null;
  const cancel = () => { if (timer !== null) { clearTimeoutFn(timer); timer = null; } };
  return {
    schedule(text: string, ms = 4000) {
      cancel();
      set(text);
      timer = setTimeoutFn(() => set(null), ms);
    },
    clear() {
      cancel();
      set(null);
    },
  };
}
