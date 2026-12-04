// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
"use client";
/* Top bar v2 per spec §5.3: search (UI saja, submit no-op ke /search), toggle
   EN/BM segmented role=group, tombol primary (w11: "Add new workspace" -> buka
   modal New workspace, bukan link /research/new), tombol menu drawer <900px. */

import { COPY, pick, type Lang } from "./i18n";
import { V2Icon } from "./icons";

export function TopBar({ lang, onLang, onMenu, onAdd }: { lang: Lang; onLang: (l: Lang) => void; onMenu: () => void; onAdd: () => void }) {
  return (
    <header className="flex flex-wrap items-center gap-3 border-b border-[#DCDAD0] px-5 py-4 min-[600px]:px-8 min-[900px]:px-10">
      <button
        type="button"
        onClick={onMenu}
        aria-label="Open menu"
        className="flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-[8px] text-[#1A1A18] hover:bg-[#ECEBE4] focus-visible:w9-focus min-[900px]:hidden"
      >
        <V2Icon name="menu" size={18} strokeWidth={1.8} />
      </button>

      <form
        role="search"
        className="flex min-w-0 flex-[1_1_260px] max-w-[520px]"
        onSubmit={(e) => {
          e.preventDefault();
          window.location.assign("/search");
        }}
      >
        <label htmlFor="topbar-search" className="sr-only">
          {pick(lang, COPY.topbar.search)}
        </label>
        <div className="relative w-full">
          <V2Icon name="search" size={16} strokeWidth={1.4} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[#5C5B53]" />
          <input
            id="topbar-search"
            type="search"
            placeholder={pick(lang, COPY.topbar.search)}
            className="h-11 w-full cursor-text rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] pl-9 pr-3 text-[14px] text-[#1A1A18] placeholder:text-[#5C5B53] focus:w9-focus"
          />
        </div>
      </form>

      <div className="ml-auto flex items-center gap-3">
        <div role="group" aria-label="Language" className="flex overflow-hidden rounded-[8px] border border-[#DCDAD0]">
          {(["en", "bm"] as const).map((l) => (
            <button
              key={l}
              type="button"
              onClick={() => onLang(l)}
              aria-pressed={lang === l}
              className={`flex h-9 min-w-[44px] cursor-pointer items-center justify-center px-2 font-mono text-[12px] leading-none uppercase transition-colors duration-[120ms] focus-visible:w9-focus ${
                lang === l ? "bg-[#1A1A18] text-white" : "bg-[#FFFFFF] text-[#1A1A18] hover:bg-[#ECEBE4]"
              }`}
            >
              {l}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={onAdd}
          aria-label={pick(lang, COPY.topbar.add)}
          className="flex h-11 cursor-pointer items-center gap-2 rounded-[8px] border border-[#0E6F59] bg-[#0E6F59] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:border-[#0B594A] hover:bg-[#0B594A] focus-visible:w9-focus"
        >
          <V2Icon name="plus" size={14} strokeWidth={1.8} />
          <span className="hidden min-[600px]:inline">{pick(lang, COPY.topbar.add)}</span>
          <span className="min-[600px]:hidden" aria-hidden="true">{pick(lang, COPY.topbar.add).split(" ").slice(-1)}</span>
        </button>
      </div>
    </header>
  );
}
