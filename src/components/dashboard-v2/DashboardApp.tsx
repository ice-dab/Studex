// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
"use client";
/* DashboardApp v2 — shell per docs/DASHBOARD-SPEC.md §4: flex row, sidebar 248
   sticky, main flex:999 1 560px, content max-w 1080 padding 40/32/20 gap 40.
   TANPA strip statistik/ticker (Ticker dihapus, §4). Data GET /api/dashboard.
   401 -> clearSession + /login (pola wave8). */

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { MobileDrawer, Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import { RecentResearch, Welcome, YourWorkspaces } from "./Sections";
import { ComingSoonGeneric } from "./ComingSoon";
import type { SidebarView } from "./Sidebar";
import { NewWorkspaceModal, type WorkspaceShape } from "./NewWorkspaceModal";
import { clearSession } from "@/lib/auth";
import { useDashboard } from "./shared";
import type { Lang } from "./i18n";

export function DashboardApp() {
  const router = useRouter();
  const [lang, setLangState] = useState<Lang>("en");
  const [menuOpen, setMenuOpen] = useState(false);
  const [view, setView] = useState<SidebarView>("dashboard");
  const { state, data, unauthorized, refetch } = useDashboard();
  const [wsModalOpen, setWsModalOpen] = useState(false); // w11: modal New workspace

  // 401 -> bersihkan sesi + ke login (dipakai bersama semua section)
  useEffect(() => {
    if (unauthorized) {
      clearSession();
      router.replace("/login");
    }
  }, [unauthorized, router]);

  // toggle EN/BM juga set <html lang> (§8/§11)
  function setLang(l: Lang) {
    setLangState(l);
    if (typeof document !== "undefined") document.documentElement.lang = l === "en" ? "en" : "ms";
  }

  // w11: modal "New workspace" — submit mock 800ms lalu land di workspace baru.
  // TODO sambung nyata: ganti createWorkspaceMock di NewWorkspaceModal.tsx dengan
  // POST /api/workspaces (kontrak locked) + refetch dashboard setelah sukses.
  function handleCreated(ws: WorkspaceShape) {
    refetch();
    router.push(`/workspace/${ws.id}`);
  }
  const existingTitles = (data?.workspaces ?? []).map((w) => w.name);

  const firstName = data?.user?.name?.trim().split(/\s+/)[0] ?? null;
  const sectionState = state === "ok" ? "ok" : state; // loading | ok | error

  return (
    <div className="v2-shell bg-[#F6F5F0] text-[#1A1A18]">
      {/* skip link (§8) */}
      <a href="#w9-main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-[6px] focus:border focus:border-[#0E6F59] focus:bg-[#FFFFFF] focus:px-4 focus:py-2 focus:text-[14px] focus:font-medium focus:text-[#1A1A18] focus-visible:w9-focus">
        {lang === "en" ? "Skip to main content" : "Langkau ke kandungan utama"}
      </a>
      <MobileDrawer
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        lang={lang}
        user={data?.user ?? null}
        userReady={state === "ok"}
        view={view}
        onView={setView}
        onNewWorkspace={() => { setMenuOpen(false); setWsModalOpen(true); }}
      />

      <div className="flex min-h-screen">
        <Sidebar
          lang={lang}
          user={data?.user ?? null}
          userReady={state === "ok"}
          view={view}
          onView={setView}
          onNewWorkspace={() => setWsModalOpen(true)}
        />

        <div className="flex min-w-0 flex-[999_1_560px] flex-col">
          <TopBar lang={lang} onLang={setLang} onMenu={() => setMenuOpen(true)} onAdd={() => setWsModalOpen(true)} />

          <main id="w9-main" className="flex-1">
            <div className="mx-auto flex max-w-[1080px] flex-col gap-10 px-5 py-10 min-[600px]:px-8 min-[900px]:px-10">
              {/* tanpa strip statistik antara welcome dan workspaces (§4) */}
              {view === "dashboard" ? (
                <>
                  <Welcome lang={lang} firstName={firstName} loading={state === "loading"} />
                  <YourWorkspaces
                    lang={lang}
                    data={data}
                    state={sectionState}
                    onRetry={refetch}
                    creating={false}
                    onNew={() => setWsModalOpen(true)}
                  />
                  <RecentResearch lang={lang} data={data} state={sectionState} onRetry={refetch} />
                </>
              ) : view === "rubric" ? (
                <ComingSoonGeneric eyebrow="Rubric" note="Rubric grading tools are on the roadmap. Until then, use workspaces and research runs from the dashboard." />
              ) : null}
            </div>
          </main>
        </div>
      </div>

      {/* w11: modal New workspace — trigger: TopBar add, nav Research > New workspace, ws.new */}
      <NewWorkspaceModal
        open={wsModalOpen}
        onClose={() => setWsModalOpen(false)}
        onCreated={handleCreated}
        lang={lang}
        existingTitles={existingTitles}
      />
    </div>
  );
}
