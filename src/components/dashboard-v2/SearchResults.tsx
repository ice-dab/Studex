"use client";
/* Search results column: header, search box, filter chips, result cards. Reference: flat, hairline, hover = lighter bg. */

import { PAPERS, STATUS_ICON_PATHS, STATUS_UI, type Paper } from "./data";
import { V2Icon } from "./icons";

const FILTERS = ["All", "Credible", "Check", "Flagged"] as const;

export function SearchResults({
  query,
  onQuery,
  filter,
  onFilter,
  showFilters,
  onToggleFilters,
  selectedId,
  onSelect,
}: {
  query: string;
  onQuery: (v: string) => void;
  filter: string;
  onFilter: (v: string) => void;
  showFilters: boolean;
  onToggleFilters: () => void;
  selectedId: string;
  onSelect: (p: Paper) => void;
}) {
  const visible = PAPERS.filter((p) => {
    if (filter === "All") return true;
    const map: Record<string, Paper["status"][]> = { Credible: ["credible"], Check: ["check"], Flagged: ["flagged", "retracted"] };
    return map[filter]?.includes(p.status);
  });

  return (
    <section aria-label="Search results" className="border-b border-[#E2E0D8] lg:border-b-0 lg:border-r">
      <div className="px-5 py-8 sm:px-7 lg:px-9">
        <div className="flex items-end justify-between gap-3">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Search results</p>
            <h2 className="mt-2 font-serif text-[24px] leading-tight text-[#1A1A18]">
              Recent checks <span className="font-mono text-[12px] font-normal text-[#0A6847]">{String(visible.length).padStart(2, "0")}</span>
            </h2>
          </div>
        </div>

        <div className="mt-6">
          <div className="flex items-end justify-end">
            <button
              type="button"
              onClick={onToggleFilters}
              className="mb-2 flex h-8 cursor-pointer items-center gap-1.5 border border-[#D5D3C9] bg-[#FBFBF7] px-3 text-[12px] text-[#5E5D58] transition-colors hover:bg-[#F3F1EA]"
            >
              <V2Icon name="funnel" size={13} />
              {showFilters ? "Hide filters" : "Show filters"}
            </button>
          </div>
          <div className="relative w-full">
            <input
              type="search"
              value={query}
              onChange={(e) => onQuery(e.target.value)}
              placeholder='Try "generative AI in education"'
              aria-label="Filter recent checks"
              className="h-11 w-full cursor-text border border-[#1A1A18] bg-white pl-4 pr-20 text-[13px] text-[#1A1A18] placeholder:text-[#8E8D86] focus:outline focus:outline-2 focus:outline-offset-1 focus:outline-[#0A6847]"
            />
            <span aria-hidden="true" className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 font-mono text-[9px] tracking-[0.1em] text-[#6E6E68]">⌘ ENTER</span>
          </div>
        </div>

        {showFilters && (
          <div className="mt-3.5 flex flex-wrap gap-2" role="group" aria-label="Status filters">
            {FILTERS.map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => onFilter(f)}
                aria-pressed={filter === f}
                className={`h-7 cursor-pointer px-2.5 text-[11.5px] transition-colors ${
                  filter === f
                    ? "bg-[#1A1A18] font-medium text-[#F8F7F2]"
                    : "border border-[#D8D6CC] bg-[#F7F6F1] text-[#5E5D58] hover:bg-[#EFEEE6]"
                }`}
              >
                {f}
              </button>
            ))}
          </div>
        )}

        <ul className="mt-4 flex flex-col gap-3.5">
          {visible.map((p) => {
            const ui = STATUS_UI[p.status];
            const selected = p.id === selectedId;
            return (
              <li key={p.id}>
                <button
                  type="button"
                  onClick={() => onSelect(p)}
                  aria-pressed={selected}
                  className={`block w-full cursor-pointer border p-[18px_20px] text-left transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[#0A6847] ${
                    selected
                      ? "border border-[1.5px] border-[#0A6847] bg-[#FAF9F5]"
                      : "border border-[#DFDDD4] bg-[#F1F1E9] hover:bg-[#FAF9F5]"
                  }`}
                  style={{ padding: "18px 19px 15px" }}
                >
                  <span className="flex items-center justify-between">
                    <span className="flex h-[24px] w-[24px] items-center justify-center border border-[#BFE3D2] bg-[#E3EFEA] font-mono text-[10px] font-medium text-[#0A6847]">{p.code}</span>
                    <span className="font-mono text-[11px] text-[#6E6E68]">{p.year}</span>
                  </span>
                  <span className="mt-3 block font-serif text-[16px] leading-snug text-[#1A1A18]">{p.title}</span>
                  <span className="mt-1 block text-[12px] text-[#6E6E68]">{p.journal}</span>
                  <span className="mt-3 flex items-center justify-between">
                    <span className="font-mono text-[10px] uppercase tracking-[0.1em] text-[#6E6E68]">CIT. {p.citations}</span>
                    <span className="flex items-center gap-2">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={ui.text}>
                        {STATUS_ICON_PATHS[p.status]}
                      </svg>
                      <span className={`text-[12px] ${ui.text}`}>{p.status === "retracted" ? "Retracted" : p.status === "flagged" ? "Flagged" : p.status === "check" ? "Check" : "Credible"}</span>
                      <span className={`flex h-[24px] min-w-[32px] items-center justify-center rounded-full px-1.5 font-mono text-[11px] font-medium ${ui.pill}`}>{p.score}</span>
                    </span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}
