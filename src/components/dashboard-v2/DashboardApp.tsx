"use client";
/* Dashboard v2 — full app shell composition. Route: /dashboard2 (isolated; does not touch /dashboard).
   .v2-shell negates the root layout's <main class="mx-auto max-w-6xl px-4 py-6 sm:px-6"> constraints.
   Reference geometry (measured from ref-full-1440.png): left column = sidebar full viewport height
   (tint #F3F2ED + 1px border-r uninterrupted from y=0); right column = topbar + ticker + content +
   footer. Topbar never touches the left column; hero->split-pane divider spans the full right
   column to the sidebar border; vertical hairline separates Search Results / Paper Detail. */

import { useState } from "react";
import { Sidebar, MobileDrawer } from "./Sidebar";
import { TopBar, Ticker } from "./TopBar";
import { Hero } from "./Hero";
import { SearchResults } from "./SearchResults";
import { PaperDetail } from "./PaperDetail";
import { PAPERS, type Paper } from "./data";

export function DashboardApp() {
  const [nav, setNav] = useState("Search");
  const [lang, setLang] = useState<"en" | "bm">("en");
  const [menuOpen, setMenuOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("All");
  const [showFilters, setShowFilters] = useState(true);
  const [selected, setSelected] = useState<Paper>(PAPERS[3]);

  return (
    <div className="v2-shell bg-[#F8F7F2] text-[#1A1A18]">
      <MobileDrawer open={menuOpen} onClose={() => setMenuOpen(false)} active={nav} onNav={setNav} />

      <div className="flex min-h-screen">
        <Sidebar active={nav} onNav={setNav} />

        <div className="flex min-w-0 flex-1 flex-col">
          <TopBar lang={lang} onLang={() => setLang((l) => (l === "en" ? "bm" : "en"))} onMenu={() => setMenuOpen(true)} />
          <Ticker />
          <Hero />

          <main className="grid flex-1 lg:grid-cols-[55fr_45fr]">
            <SearchResults
              query={query}
              onQuery={setQuery}
              filter={filter}
              onFilter={setFilter}
              showFilters={showFilters}
              onToggleFilters={() => setShowFilters((v) => !v)}
              selectedId={selected.id}
              onSelect={setSelected}
            />
            <PaperDetail paper={selected} />
          </main>

          <footer className="flex flex-col justify-between gap-2 border-t border-[#E2E0D8] px-5 py-6 sm:flex-row sm:items-center sm:px-7 lg:px-9">
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Studex / Academic credibility platform</p>
            <p className="flex items-center gap-1 text-[12px] text-[#1A1A18]">
              Built for better questions
              <span aria-hidden="true" className="text-[#0A6847]">↗</span>
            </p>
          </footer>
        </div>
      </div>
    </div>
  );
}
