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
import type { DashUser } from "@/components/dashboard-v2/shared";
import { ProjectSidebar } from "./ProjectSidebar";
import { C, tr, type L } from "./copy";

export interface ProjectCtx {
  lang: L;
  wid: string;
  pid: string;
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
  onAuthError: (e: unknown) => boolean;
}
const Ctx = createContext<ProjectCtx | null>(null);
export function useProject(): ProjectCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useProject di luar ProjectShell");
  return c;
}

export function ProjectShell({
  wid, pid, user, userReady, onNewProject, children,
}: {
  wid: string; pid: string; user: DashUser | null; userReady: boolean; onNewProject: () => void; children: ReactNode;
}) {
  const { lang } = useLang();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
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
    void reload();
  }, [reload]);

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
    lang, wid, pid, workspace, workspaces, projects, projectsError, project, documents, error,
    reload, reloadProjects: () => setNonce((n) => n + 1), setProject,
    openMenu: () => setMenuOpen(true), onAuthError,
  }), [lang, wid, pid, workspace, workspaces, projects, projectsError, project, documents, error, reload, onAuthError]);

  return (
    <Ctx.Provider value={value}>
      {/* sidebar desktop/tablet (>=768) */}
      <aside className="hidden w-[272px] shrink-0 border-r border-[var(--line)] bg-[var(--bg)] md:block">
        <ProjectSidebar user={user} userReady={userReady} onNewProject={onNewProject} />
      </aside>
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
