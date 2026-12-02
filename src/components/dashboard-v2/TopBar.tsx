"use client";
/* Top bar + ticker marquee for dashboard-v2.
   Reference geometry (measured from ref-full-1440.png):
   - topbar sits ONLY in the right column (starts right of the sidebar's full-height border);
     its bottom hairline spans the full right column to the viewport right edge.
   - search input left edge ~66px right of the sidebar border; hero text aligns to the same rail. */

import { V2Icon } from "./icons";

export function TopBar({ lang, onLang, onMenu, userInitial = "··" }: { lang: "en" | "bm"; onLang: () => void; onMenu: () => void; userInitial?: string }) {
  return (
    <header className="flex min-h-[56px] items-center gap-2 border-b border-[#E2E0D8] bg-[#F8F7F2] px-5 py-2 sm:px-7 lg:pl-[66px] lg:pr-16">
      <button
        type="button"
        onClick={onMenu}
        aria-label="Open workspace menu"
        className="flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center text-[#1A1A18] lg:hidden"
      >
        <V2Icon name="menu" size={18} />
      </button>

      <div className="relative flex min-w-0 flex-1 items-center gap-2 lg:max-w-[440px]">
        <V2Icon name="search" size={14} className="pointer-events-none absolute left-3 text-[#8E8D86]" />
        <input
          type="search"
          placeholder="Search papers, authors, DOI..."
          aria-label="Search papers, authors, DOI"
          className="h-10 min-w-0 flex-1 cursor-text border border-[#DCDAD0] bg-[#FCFBF8] pl-9 pr-12 text-[12px] text-[#1A1A18] placeholder:text-[#8E8D86] focus:border-[#0A6847] focus:outline-none"
        />
        <span aria-hidden="true" className="pointer-events-none absolute right-3 hidden items-center gap-0.5 sm:flex">
          <span className="flex h-4 w-4 items-center justify-center border border-[#E2E0D8] bg-[#F8F7F2] font-mono text-[8px] leading-none text-[#6E6E68]">⌘</span>
          <span className="flex h-4 w-4 items-center justify-center border border-[#E2E0D8] bg-[#F8F7F2] font-mono text-[8px] leading-none text-[#6E6E68]">K</span>
        </span>
      </div>

      <div className="ml-auto flex items-center gap-3">
        <button
          type="button"
          onClick={onLang}
          aria-pressed={lang === "bm"}
          className="flex h-9 cursor-pointer items-center font-mono text-[11px] leading-none"
          aria-label="Toggle language English / Bahasa Melayu"
        >
          <span className={lang === "en" ? "font-semibold text-[#0A6847]" : "text-[#8E8D86]"}>EN</span>
          <span className="mx-0.5 text-[#8E8D86]">/</span>
          <span className={lang === "bm" ? "font-semibold text-[#0A6847]" : "text-[#8E8D86]"}>BM</span>
        </button>
        <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-full bg-[#0A6847] font-mono text-[10px] font-medium text-[#F8F7F2]">{userInitial}</span>
      </div>
    </header>
  );
}

export function Ticker() {
  const items = ["RESEARCH DESERVES A SECOND LOOK", "EVIDENCE OVER INTUITION"];
  const seq = [...items, ...items, ...items, ...items];
  return (
    <div className="overflow-hidden border-b border-[#E2E0D8]" aria-hidden="true">
      <div className="flex w-max animate-v2-marquee items-center gap-0 py-2.5">
        {seq.map((t, i) => (
          <span key={i} className="flex items-center whitespace-nowrap font-mono text-[10px] uppercase tracking-[0.12em] text-[#5E5D58]">
            {t}
            <span className="mx-6 inline-block text-[#4A8B73]">✳</span>
          </span>
        ))}
      </div>
    </div>
  );
}
