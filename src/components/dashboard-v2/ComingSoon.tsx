"use client";
/* Literature Search — belum ada backend (F-lane). Coming-soon state di dalam
   area konten dashboard (bukan halaman baru). Wave 8. */

import { V2Icon } from "./icons";

export function LiteratureSearchComingSoon() {
  return (
    <section aria-labelledby="litso-h" className="flex flex-col bg-[#F1F0E9]">
      <div className="px-5 py-8 sm:px-7 lg:px-9 lg:py-12">
        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Literature Search</p>
        <h2 id="litso-h" className="mt-4 font-serif text-[26px] leading-[1.15] text-[#1A1A18] lg:text-[30px]">
          Coming soon.
        </h2>
        <p className="mt-3 max-w-[52ch] text-[14px] leading-relaxed text-[#4E4D48]">
          Cross-database literature search with credibility signals is on the roadmap. Until then, start a
          research run from the dashboard or browse recent work in History.
        </p>
        <div className="mt-8 flex flex-wrap items-center gap-3 font-mono text-[10px] uppercase tracking-[0.12em] text-[#6E6E68]">
          <span className="flex items-center gap-2 border border-[#D5D3C9] bg-[#FBFBF7] px-3 py-2">
            <V2Icon name="search" size={13} />
            In development
          </span>
        </div>
      </div>
    </section>
  );
}
