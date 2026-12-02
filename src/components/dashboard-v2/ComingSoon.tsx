// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
"use client";
/* Coming-soon state internal (tanpa route baru) — dipakai item nav tanpa fitur:
   Rubric (W9-F1, baru) dan Literature search (wave8). Styling mengikuti token §3. */

export function ComingSoonGeneric({ eyebrow, note }: { eyebrow: string; note: string }) {
  return (
    <section aria-labelledby="comingsoon-h" className="w9-reveal" data-reveal>
      <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#5C5B53]">{eyebrow}</p>
      <h2 id="comingsoon-h" className="mt-4 font-serif text-[28px] leading-[1.2] tracking-[-0.01em] text-[#1A1A18]">
        Coming soon.
      </h2>
      <p className="mt-3 max-w-[560px] text-[16px] leading-[1.5] text-[#3F3E38]">{note}</p>
    </section>
  );
}

/** Kompatibilitas wave8 — dipertahankan agar import lama tetap valid. */
export function LiteratureSearchComingSoon() {
  return <ComingSoonGeneric eyebrow="Literature search" note="Cross-database literature search with credibility signals is on the roadmap. Until then, start a research run or browse recent work in History." />;
}
