"use client";
/* AppChrome (w16v2) — shell bersama SEMUA halaman app, dipasang sekali di root
   layout (RootFrame). Sidebar/TopBar/kartu akun tidak unmount saat navigasi
   (syarat animasi dot + data user tahan antar halaman — /api/dashboard fetch
   sekali). Struktur layout: shell h-dvh overflow-hidden + flex [sidebar][main],
   main overflow-y: auto — hanya konten yang scroll. Halaman non-app (landing,
   login/signup, onboarding, /search/[id]) tetap <main> lama tanpa shell. */

import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { useLang } from "@/i18n";
import { useAuth, clearSession } from "@/lib/auth";
import { readSidebarOpen, writeSidebarOpen } from "@/lib/sidebarState";
import { MobileDrawer, Sidebar } from "@/components/dashboard-v2/Sidebar";
import type { SidebarView } from "@/components/dashboard-v2/Sidebar";
import { TopBar } from "@/components/dashboard-v2/TopBar";
import { QuizModal } from "@/components/profile/QuizModal";
import { NewWorkspaceModal } from "@/components/dashboard-v2/NewWorkspaceModal";
import { NewProjectModal } from "@/components/dashboard-v2/NewProjectModal";
import { useDashboard } from "@/components/dashboard-v2/shared";
import { ProjectShell } from "@/components/project/ProjectShell";
import { ProjectSources } from "@/components/project/ProjectSources";
import { parseProjectPath } from "@/components/project/logic";
import { getWorkspaces, type WsWorkspace } from "@/lib/workspace";
import type { DashData } from "@/components/dashboard-v2/shared";
import type { Lang as V2Lang } from "@/components/dashboard-v2/i18n";

/** Path yang dirender di dalam shell. Daftar tunggal — dipakai Header.tsx juga. */
export function isAppPath(pathname: string | null): boolean {
  const p = pathname ?? "";
  return (
    p === "/dashboard" ||
    p === "/dashboard2" ||
    p === "/rubric" ||
    ["/settings", "/history", "/library", "/workspace", "/transcriber", "/search"].includes(p) ||
    ["/research", "/drafts", "/tools", "/workspace/", "/library/", "/search/"].some((x) => p.startsWith(x))
  );
}

interface ChromeCtx {
  lang: V2Lang;
  view: SidebarView;
  state: "loading" | "ok" | "error";
  data: DashData | null;
  refetch: () => void;
  openModal: () => void;
  /** W20: buka modal New Project global (dropdown workspace + preselect recency). */
  openNewProject: () => void;
  /** W20: daftar workspace nyata utk picker New Project global. */
  workspaces: WsWorkspace[] | null;
}
const Ctx = createContext<ChromeCtx | null>(null);
export function useChrome(): ChromeCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useChrome di luar AppChrome");
  return c;
}

/** Dipakai root layout: shell untuk path app, <main> lama untuk sisanya. */
export function RootFrame({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  if (isAppPath(pathname)) return <AppChrome>{children}</AppChrome>;
  return <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">{children}</main>;
}

function AppChrome({ children }: { children: ReactNode }) {
  const { lang } = useLang();
  const { token, ready } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);
  // M8b poin 18: collapse sidebar aplikasi (nav) — state localStorage per sidebar.
  const [appSidebarCollapsed, setAppSidebarCollapsed] = useState(false);
  const [appSidebarIsMobile, setAppSidebarIsMobile] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(min-width: 900px)");
    const apply = () => {
      const isMobile = !mq.matches;
      setAppSidebarIsMobile(isMobile);
      // Mobile: selalu mode drawer (collapsed=false, menu lewat MobileDrawer),
      // bukan aside collapsed yang display:none (bug: collapsed=true di <900px
      // merender aside tersembunyi + tombol expand tidak bisa diakses).
      setAppSidebarCollapsed(isMobile ? false : readSidebarOpen("app", false) === false);
      if (isMobile) setMenuOpen(false);
    };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, []);
  const toggleAppSidebar = useCallback(() => {
    setAppSidebarCollapsed((cur) => {
      const next = !cur;
      if (!appSidebarIsMobile) writeSidebarOpen("app", !next);
      else setMenuOpen(!next);
      return appSidebarIsMobile ? false : next;
    });
  }, [appSidebarIsMobile]);
  const [modalOpen, setModalOpen] = useState(false);
  const [projModalOpen, setProjModalOpen] = useState(false);
  const [wsList, setWsList] = useState<WsWorkspace[] | null>(null);
  const [view, setView] = useState<SidebarView>("dashboard");
  const { state, data, unauthorized, refetch } = useDashboard();
  const v2Lang: V2Lang = lang === "ms" ? "bm" : "en";
  const isDash = pathname === "/dashboard";
  // M7: halaman proyek memakai shell 3 kolom sendiri (tanpa Sidebar/TopBar global).
  const proj = parseProjectPath(pathname);
  // M8b poin 16: /workspace/{wid} = chat General lebar penuh, shell sama (ProjectShell
  // scope=workspace). /workspace (daftar) tetap memakai Sidebar+TopBar.
  const wsChat = (() => { let m = /^\/workspace\/([^/]+)\/?$/.exec(pathname ?? ""); return m ? { wid: m[1] } : null; })();

  // RUN_ID=s2ui-20261207-owl: SourcesDialog ditarikan ke AppChrome — sumber
  // tunggal (tombol header ChatPane + nav Sources di sidebar, termasuk saat
  // user berada di halaman Research). onQuick diarahkan ke route chat.
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const openSourcesDialog = useCallback(() => setSourcesOpen(true), []);
  const projWs = proj ?? wsChat;

  // W20: daftar workspace nyata untuk picker New Project global (refresh saat
  // modal dibuka supaya workspace baru langsung muncul).
  useEffect(() => {
    if (!projModalOpen) return;
    let alive = true;
    getWorkspaces()
      .then((r) => { if (alive) setWsList(r.workspaces); })
      .catch(() => { if (alive) setWsList([]); });
    return () => { alive = false; };
  }, [projModalOpen]);

  useEffect(() => {
    if (ready && !token) router.replace("/login");
  }, [ready, token, router]);
  useEffect(() => {
    if (unauthorized) {
      clearSession();
      router.replace("/login");
    }
  }, [unauthorized, router]);
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  // keluar dari /dashboard -> view internal kembali ke dashboard
  // w20: satu-satunya view internal "rubric" sudah tidak ada (Rubric keluar dari nav)
  useEffect(() => {
    if (!isDash) setView("dashboard");
  }, [isDash]);

  const openModal = () => {
    setMenuOpen(false);
    setModalOpen(true);
  };
  const openNewProject = () => {
    setMenuOpen(false);
    setProjModalOpen(true);
  };
  const onView = (v: SidebarView) => {
    setView(v);
    if (!isDash) router.push("/dashboard");
  };
  const user = data?.user ?? null;
  const common = { lang: v2Lang, user, userReady: state === "ok", view, onView, onNewWorkspace: openModal };
  const ctx = useMemo<ChromeCtx>(() => ({ lang: v2Lang, view, state, data, refetch, openModal, openNewProject, workspaces: wsList }), [v2Lang, view, state, data, refetch, wsList]); // eslint-disable-line react-hooks/exhaustive-deps
  const mainId = isDash ? "w9-main" : "v2-main";

  return (
    <div className="v2-shell flex h-dvh overflow-hidden bg-[#F6F5F0] text-[#1A1A18]">
      <a
        href={`#${mainId}`}
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-[8px] focus:border focus:border-[#0E6F59] focus:bg-[#FFFFFF] focus:px-4 focus:py-2 focus:text-[14px] focus:font-medium focus:text-[#1A1A18] focus-visible:w9-focus"
      >
        {lang === "en" ? "Skip to main content" : "Langkau ke kandungan utama"}
      </a>
      {!proj && !wsChat && <MobileDrawer open={menuOpen} onClose={() => setMenuOpen(false)} {...common} />}
      <div className="flex min-h-0 min-w-0 flex-1">
        {proj || wsChat ? (
          ready && token ? (
            <Ctx.Provider value={ctx}>
              <ProjectShell
                key={proj ? proj.wid : wsChat!.wid}
                wid={proj ? proj.wid : wsChat!.wid}
                pid={proj ? proj.pid : "general"}
                scope={proj ? "project" : "workspace"}
                user={user} userReady={state === "ok"} onNewProject={openNewProject}
                onOpenSources={openSourcesDialog}
              >
                {children}
                {/* RUN_ID=s2ui-20261207-owl FIX QA: ProjectSources harus hidup
                    DI DALAM ProjectShell — useProject() butuh Ctx.Provider.
                    Sebelumnya di-render sebagai sibling shell → crash
                    "useProject di luar ProjectShell" (global-error) di semua
                    route /workspace/{wid}. SourcesDialog render null saat
                    open=false sehingga tidak menambah node di konten halaman. */}
                <ProjectSources
                  wid={projWs!.wid}
                  pid={proj ? proj.pid : undefined}
                  open={sourcesOpen}
                  onClose={() => setSourcesOpen(false)}
                  onQuick={(p) => {
                    setSourcesOpen(false);
                    // quick-preset (Ask dokumen/template) → isi composer halaman chat.
                    const target = proj ? `/workspace/${projWs!.wid}/project/${proj.pid}` : `/workspace/${projWs!.wid}`;
                    router.push(target);
                    window.setTimeout(() => window.dispatchEvent(new CustomEvent("studex:quick-preset", { detail: p })), 120);
                  }}
                />
              </ProjectShell>
            </Ctx.Provider>
          ) : (
            <div role="status" aria-busy="true" className="flex w-full flex-col gap-3 p-8">
              <span className="v2-skeleton block h-[40px] w-[360px] max-w-full" />
              <span className="v2-skeleton block h-[160px] w-full" />
              <span className="sr-only">{lang === "en" ? "Loading..." : "Memuatkan..."}</span>
            </div>
          )
        ) : (
        <>
        <Sidebar {...common} collapsed={appSidebarCollapsed} onToggleCollapse={toggleAppSidebar} />
        <div className="flex min-h-0 min-w-0 flex-[999_1_560px] flex-col">
          <TopBar lang={v2Lang} onMenu={() => setMenuOpen(true)} onAdd={openModal} />
          <main id={mainId} className="relative min-h-0 flex-1 overflow-y-auto">
            <div className="mx-auto flex max-w-[1080px] flex-col gap-10 px-5 py-10 min-[600px]:px-8 min-[900px]:px-10">
              {ready && token ? (
                <Ctx.Provider value={ctx}>{children}</Ctx.Provider>
              ) : (
                // chrome tetap tampil; konten = skeleton selama auth belum terbaca
                <div role="status" aria-busy="true" className="flex flex-col gap-3">
                  <span className="v2-skeleton block h-[11px] w-[220px]" />
                  <span className="v2-skeleton block h-[40px] w-[360px] max-w-full" />
                  <span className="v2-skeleton block h-[160px] w-full" />
                  <span className="sr-only">{lang === "en" ? "Loading..." : "Memuatkan..."}</span>
                </div>
              )}
            </div>
          </main>
        </div>
        </>
        )}
      </div>
      {ready && token && <QuizModal />}
      <NewWorkspaceModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={(ws) => {
          refetch();
          setModalOpen(false);
          router.push(`/workspace/${ws.id}`);
        }}
        lang={v2Lang}
      />
      {/* W20: New Project global — dropdown workspace wajib + preselect terakhir dibuka */}
      <NewProjectModal
        open={projModalOpen}
        onClose={() => setProjModalOpen(false)}
        onCreated={(p, w) => {
          refetch();
          setProjModalOpen(false);
          router.push(`/workspace/${w}/project/${p.id}`);
        }}
        lang={v2Lang}
        workspaces={wsList ?? undefined}
      />
    </div>
  );
}
