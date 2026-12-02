"use client";
/* Dashboard v2 — full app shell composition. Route: /dashboard (Wave 8: dipindah dari /dashboard2,
   legacy alias redirect). .v2-shell negates the root layout's <main> constraints.
   Wave 8: nav = 10 roadmap item nyata; konten utama = Hero + Recent research (API nyata);
   Literature Search = coming-soon state di dalam area konten. Dummy PAPERS/SearchResults/
   PaperDetail DIHAPUS (lihat REPORT-WAVE8.md). */

import { useState } from "react";
import { Sidebar, MobileDrawer } from "./Sidebar";
import { TopBar, Ticker } from "./TopBar";
import { Hero } from "./Hero";
import { RecentResearch } from "./RecentResearch";
import { LiteratureSearchComingSoon } from "./ComingSoon";
import { useProfileData } from "./RecentResearch";

export function DashboardApp() {
  const [lang, setLang] = useState<"en" | "bm">("en");
  const [menuOpen, setMenuOpen] = useState(false);
  const [view, setView] = useState<"dashboard" | "literature-search">("dashboard");
  const { initials } = useProfileData();

  return (
    <div className="v2-shell bg-[#F8F7F2] text-[#1A1A18]">
      <MobileDrawer open={menuOpen} onClose={() => setMenuOpen(false)} onView={(n) => setView(n === "Literature Search" ? "literature-search" : "dashboard")} />

      <div className="flex min-h-screen">
        <Sidebar onView={(n) => setView(n === "Literature Search" ? "literature-search" : "dashboard")} />

        <div className="flex min-w-0 flex-1 flex-col">
          <TopBar lang={lang} onLang={() => setLang((l) => (l === "en" ? "bm" : "en"))} onMenu={() => setMenuOpen(true)} userInitial={initials ?? "··"} />
          <Ticker />
          <Hero />

          {view === "dashboard" ? (
            <>
              <main className="flex-1">
                <RecentResearch />
              </main>
            </>
          ) : (
            <main className="flex-1">
              <LiteratureSearchComingSoon />
            </main>
          )}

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
