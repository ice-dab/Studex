// RUN_ID=s1b-20261207-owl
// S1b #4: logika murni typewriter. Interval 12ms; langkah adaptif agar teks
// panjang tetap selesai <= ~1,2 dtk. Teks penuh TIDAK diubah (slice saja).
export const TYPEWRITER_INTERVAL_MS = 12;
export const TYPEWRITER_MAX_MS = 1200;

/** Karakter per tick untuk teks sepanjang `len`. Teks pendek: 1/tick. */
export function typewriterStep(len: number): number {
  if (len <= 0) return 1;
  const ticksMax = Math.floor(TYPEWRITER_MAX_MS / TYPEWRITER_INTERVAL_MS); // 100
  return Math.max(1, Math.ceil(len / ticksMax));
}

/** Durasi animasi penuh dalam ms untuk teks sepanjang `len`. */
export function typewriterDoneAt(len: number): number {
  if (len <= 0) return 0;
  return Math.ceil(len / typewriterStep(len)) * TYPEWRITER_INTERVAL_MS;
}

export function sliceVisible(text: string, visibleChars: number): string {
  if (visibleChars <= 0) return "";
  if (visibleChars >= text.length) return text;
  return text.slice(0, visibleChars);
}
