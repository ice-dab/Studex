// RUN_ID=2e718809-bd86-476a-87ce-7240b4951fd5
// M8b-4 (sir 2026-12-05): indikator "berpikir" — 3 titik animasi + label status
// dinamis. Menggantikan skeleton abu-abu pada: chat answer (semua mode),
// literature search, ingest URL, convert, transcribe, summarize.
// A11y: role="status" + aria-live="polite" + sr-only label; titik aria-hidden
// (informasi = label teks, bukan gerakan titik). prefers-reduced-motion:
// animasi opacity mati, titik tetap tampil statis (informasi tidak hilang).
"use client";
import { useEffect, useState } from "react";
import { tr, type L, type Pair } from "@/components/project/copy";

export const T = {
  // label bertahap (fallback generik bila state backend tidak tersedia)
  stSearchSources: ["Searching sources…", "Mencari sumber…"],
  // S1 UX-copy: satu string jujur — BE bisa jadi menerjemahkan dulu.
  stTranslatingSearch: ["Translating & searching…", "Menerjemahkan & mencari…"],
  stReadingPage: ["Reading the page…", "Membaca halaman…"],
  stTranslating: ["Translating…", "Menerjemahkan…"],
  stComposing: ["Composing the answer…", "Menyusun jawaban…"],
  stSearching: ["Searching your document…", "Mencari di dokumen Anda…"],
  stConverting: ["Converting…", "Mengonversi…"],
  stUploading: ["Uploading…", "Mengunggah…"],
  stTranscribing: ["Transcribing…", "Mentranskrip…"],
  stTranslatingDoc: ["Translating the document…", "Menerjemahkan dokumen…"],
  stSummarizing: ["Summarizing…", "Meringkas…"],
} satisfies Record<string, Pair>;

export type ThinkingStage = keyof typeof T;

/** Panggung fallback: naik bertahap bila proses berjalan lama — status dari
 *  backend belum ada di kontrak ask (RESPONSE tunggal), jadi label generik
 *  bertahap + label kontekstual dari pemanggil. */
const GENERIC_LADDER: ThinkingStage[] = ["stSearchSources", "stComposing"];

export function ThinkingIndicator({
  lang, stage, label, dotsLabel,
}: {
  lang: L;
  /** panggung kontekstual (mis. stConverting) — menang atas ladder generik. */
  stage?: ThinkingStage;
  /** label eksplisit dari state backend/adapter bila ada (menang atas semua). */
  label?: string;
  /** teks sr-only bila visual label beda (default = label). */
  dotsLabel?: string;
}) {
  const [step, setStep] = useState(0);
  // ladder generik: ganti label tiap ~2.2s (maks 2x, lalu tetap) — memberi
  // kesan progres tanpa data streaming dari backend.
  useEffect(() => {
    if (stage || label) return;
    const id = setInterval(() => setStep((s) => Math.min(s + 1, GENERIC_LADDER.length - 1)), 2200);
    return () => clearInterval(id);
  }, [stage, label]);

  const text = label ?? tr(lang, T[stage ?? GENERIC_LADDER[Math.min(step, GENERIC_LADDER.length - 1)]]);
  const sr = dotsLabel ?? text;

  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      data-testid="thinking-indicator"
      className="flex items-center gap-3 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] px-4 py-3"
    >
      <span className="flex h-5 items-center gap-1.5" aria-hidden="true">
        <i className="v2-dot" />
        <i className="v2-dot v2-dot-2" />
        <i className="v2-dot v2-dot-3" />
      </span>
      <span className="text-[16px] text-[var(--ink-2)]">{text}</span>
      <span className="sr-only">{sr}</span>
    </div>
  );
}
