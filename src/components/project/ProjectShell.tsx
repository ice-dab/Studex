"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7a: kerangka halaman proyek = sidebar workspace | konten (chat + panel kanan).
// Dipasang AppChrome untuk route /workspace/[id]/project/[pid]. State proyek
// (project/documents/workspace/daftar proyek) hidup di sini, dibagi lewat context.
import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import {
  errorKind, getProjectDetail, getProjects, getWorkspace, getWorkspaces,
  type WsDocument, type WsProject, type WsWorkspace,
} from "@/lib/workspace";
import { getWorkspaceSources, type SourcesPaper } from "@/lib/sourcesAdapter";
import { readSidebarOpen, writeSidebarOpen } from "@/lib/sidebarState";
import type { DashUser } from "@/components/dashboard-v2/shared";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { ProjectSidebar } from "./ProjectSidebar";
import { C, tr, type L } from "./copy";

export interface ProjectCtx {
  lang: L;
  wid: string;
  pid: string;
  /** M8b: scope shell — "project" (chat proyek) atau "workspace" (chat General). */
  scope: "workspace" | "project";
  workspace: WsWorkspace | null;
  workspaces: WsWorkspace[] | null;
  projects: WsProject[] | null;
  projectsError: boolean;
  project: WsProject | null;
  documents: WsDocument[] | null;
  /** kode pesan C.* bila gagal memuat proyek */
  error: "loadErr" | "notFound" | null;
  reload: () => Promise<void>;
  reloadProjects: () => void;
  setProject: (p: WsProject) => void;
  openMenu: () => void;
  /** RUN_ID=s2ui-20261207-owl: buka SourcesDialog global (AppChrome ProjectSources). */
  openSources: () => void;
  onAuthError: (e: unknown) => boolean;
}
const Ctx = createContext<ProjectCtx | null>(null);
export function useProject(): ProjectCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useProject di luar ProjectShell");
  return c;
}

export function ProjectShell({
  wid, pid, user, userReady, onNewProject, children, scope = "project", onOpenSources,
}: {
  wid: string; pid: string; user: DashUser | null; userReady: boolean; onNewProject: () => void; children: ReactNode;
  /** M8b: "workspace" = route /workspace/[id] (chat General); "project" = route proyek. */
  scope?: "workspace" | "project";
  /** RUN_ID=s2ui-20261207-owl: buka SourcesDialog dari nav utama sidebar (Sources = dialog, bukan route). */
  onOpenSources: () => void;
}) {
  const { lang } = useLang();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  // M8b poin 18: state collapse sidebar project (localStorage, per sidebar).
  // <768 = drawer (mobile): default tertutup. >=768: nilai tersimpan.
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [sidebarIsMobile, setSidebarIsMobile] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(min-width: 768px)");
    const apply = () => {
      const isMobile = !mq.matches;
      setSidebarIsMobile(isMobile);
      setSidebarOpen(readSidebarOpen("project", isMobile));
      if (isMobile) setMenuOpen(false);
    };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, []);
  const toggleSidebar = useCallback(() => {
    setSidebarOpen((cur) => {
      const next = !cur;
      if (!sidebarIsMobile) writeSidebarOpen("project", next);
      else setMenuOpen(next);
      return sidebarIsMobile ? false : next;
    });
  }, [sidebarIsMobile]);
  const openMenu2 = useCallback(() => {
    setSidebarOpen(true);
    setMenuOpen(true);
  }, []);
  const [workspace, setWorkspace] = useState<WsWorkspace | null>(null);
  const [workspaces, setWorkspaces] = useState<WsWorkspace[] | null>(null);
  const [projects, setProjects] = useState<WsProject[] | null>(null);
  const [projectsError, setProjectsError] = useState(false);
  const [project, setProject] = useState<WsProject | null>(null);
  const [documents, setDocuments] = useState<WsDocument[] | null>(null);
  const [error, setError] = useState<ProjectCtx["error"]>(null);
  const [nonce, setNonce] = useState(0);

  const onAuthError = useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 401) {
      clearSession();
      router.replace("/login");
      return true;
    }
    return false;
  }, [router]);

  const reload = useCallback(async () => {
    try {
      const r = await getProjectDetail(wid, pid);
      setProject(r.project);
      setDocuments(r.documents);
      setError(null);
    } catch (e) {
      if (onAuthError(e)) return;
      setError(errorKind(e) === "not_found" || errorKind(e) === "forbidden" ? "notFound" : "loadErr");
    }
  }, [wid, pid, onAuthError]);

  // ganti proyek: kosongkan state supaya tidak menampilkan data proyek lama
  useEffect(() => {
    setProject(null);
    setDocuments(null);
    setError(null);
    if (scope === "project") void reload();
  }, [reload, scope]); // eslint-disable-line react-hooks/exhaustive-deps

  // M8b scope=workspace: "documents" = dokumen source workspace (kontrak
  // M8b-BE GET /api/workspaces/{wid}/sources) — konteks chat General (poin 16).
  useEffect(() => {
    if (scope !== "workspace") return;
    let alive = true;
    getWorkspaceSources(wid)
      .then((r: SourcesPaper[]) => {
        if (!alive) return;
        setDocuments(r.map((p: SourcesPaper): WsDocument => ({
          id: p.id, name: p.title, kind: "pdf", size_bytes: 0, source: "search_saved",
          paper_id: null, created_at: "",
        })));
        setError(null);
      })
      .catch((e: unknown) => { if (alive && !onAuthError(e)) setError("loadErr"); });
    return () => { alive = false; };
  }, [scope, wid, nonce, onAuthError]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    let alive = true;
    getWorkspace(wid).then((w) => { if (alive) setWorkspace(w); }).catch((e) => { onAuthError(e); });
    return () => { alive = false; };
  }, [wid, onAuthError]);

  useEffect(() => {
    let alive = true;
    getWorkspaces().then((r) => { if (alive) setWorkspaces(r.workspaces); }).catch((e) => { onAuthError(e); });
    return () => { alive = false; };
  }, [onAuthError]);

  useEffect(() => {
    let alive = true;
    setProjectsError(false);
    getProjects(wid)
      .then((r) => { if (alive) setProjects(r.projects); })
      .catch((e) => { if (!onAuthError(e) && alive) { setProjects([]); setProjectsError(true); } });
    return () => { alive = false; };
  }, [wid, nonce, onAuthError]);

  const value = useMemo<ProjectCtx>(() => ({
    lang, wid, pid, scope, workspace, workspaces, projects, projectsError, project, documents, error,
    reload, reloadProjects: () => setNonce((n) => n + 1), setProject,
    openMenu: openMenu2, openSources: onOpenSources, onAuthError,
  }), [lang, wid, pid, scope, workspace, workspaces, projects, projectsError, project, documents, error, reload, onAuthError, openMenu2, onOpenSources]);

  const t = (p: readonly [string, string]) => tr(lang, p);

  return (
    <Ctx.Provider value={value}>
      {/* M8b poin 18: tombol collapse sidebar project (>=768). Sidebar project
          isi/posisinya TIDAK diubah. Saat tertutup tombol buka tetap di tepi.
          RUN_ID=s2ui-20261207-owl: width 272↔56px transisi 200ms fast-out
          (width-animate hanya sidebar; konten flex-1 reflow saja). */}
      {sidebarOpen && !sidebarIsMobile ? (
        <aside className="relative hidden w-[272px] shrink-0 border-r border-[var(--line)] bg-[var(--bg)] transition-[width] duration-200 ease-[cubic-bezier(0.2,0,0,1)] motion-reduce:transition-none md:block">
          <button
            type="button" onClick={toggleSidebar} aria-expanded={sidebarOpen} aria-controls="pj-sidebar"
            aria-label={t(C.hideSidebar)} data-testid="pj-sidebar-toggle"
            className="absolute right-0 top-4 z-10 flex h-11 w-11 items-center justify-center rounded-[var(--radius-sm)] border border-[var(--line)] bg-[var(--surface)] text-[var(--ink)] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
          >
            <V2Icon name="panelLeft" size={18} strokeWidth={1.7} />
          </button>
          <div id="pj-sidebar" data-testid="pj-sidebar" className="flex h-full min-h-0 flex-col">
            <ProjectSidebar user={user} userReady={userReady} onNewProject={onNewProject} />
          </div>
        </aside>
      ) : (
        !sidebarIsMobile && (
          <div className="hidden shrink-0 md:flex md:w-[56px] md:flex-col md:items-center md:gap-2 md:border-r md:border-[var(--line)] md:bg-[var(--bg)] md:py-4" data-testid="pj-sidebar-collapsed">
            <button
              type="button" onClick={toggleSidebar} aria-expanded={false} aria-controls="pj-sidebar"
              aria-label={t(C.showSidebar)} data-testid="pj-sidebar-expand"
              className="flex h-11 w-11 items-center justify-center rounded-[var(--radius-sm)] text-[var(--ink)] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
            >
              <V2Icon name="panelLeft" size={18} strokeWidth={1.7} />
            </button>
            <span aria-hidden="true" className="mt-2 flex h-5 w-5 items-center justify-center rounded-full bg-[var(--ok-bg)] font-mono text-[12px] text-[var(--accent)]">1</span>
          </div>
        )
      )}
      {/* menu (<768): drawer dari kiri */}
      <div className={`fixed inset-0 z-50 md:hidden ${menuOpen ? "" : "pointer-events-none"}`} aria-hidden={!menuOpen}>
        <div
          className={`absolute inset-0 bg-[var(--ink)]/30 transition-opacity duration-200 motion-reduce:transition-none ${menuOpen ? "opacity-100" : "opacity-0"}`}
          onClick={() => setMenuOpen(false)}
        />
        <div
          role="dialog"
          aria-modal="true"
          aria-label={tr(lang, C.menu)}
          className={`absolute inset-y-0 left-0 w-[300px] max-w-[88vw] overflow-y-auto border-r border-[var(--line)] bg-[var(--bg)] transition-transform duration-200 ease-out motion-reduce:transition-none ${menuOpen ? "translate-x-0" : "-translate-x-full"}`}
        >
          <ProjectSidebar user={user} userReady={userReady} onNewProject={() => { setMenuOpen(false); onNewProject(); }} onNavigate={() => setMenuOpen(false)} onClose={() => setMenuOpen(false)} />
        </div>
      </div>
      <main id="v2-main" className="flex min-h-0 min-w-0 flex-1">{children}</main>
    </Ctx.Provider>
  );
}
