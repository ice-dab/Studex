"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7a: sidebar workspace (spec M7): Dashboard, My Library, dropdown workspace,
// daftar proyek (+ New Project), alat, History, kartu akun di dasar.
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Avatar } from "@/components/profile/Avatar";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { displayUserName } from "@/components/dashboard-v2/name";
import type { DashUser } from "@/components/dashboard-v2/shared";
import { useSharedProfile } from "@/lib/profile";
import { useProject } from "./ProjectShell";
import { AccountMenu } from "@/components/v2/AccountMenu";
import { C, tr } from "./copy";
import { M as M8, tr as tr8 } from "@/components/m8/copy";
import { researchBus } from "./researchBus";

const ROW = "flex min-h-[44px] w-full items-center gap-3 rounded-[var(--radius-sm)] px-3 text-[16px] text-[var(--ink-2)] transition-colors hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";

export function ProjectSidebar({
  user, userReady, onNewProject, onNavigate, onClose,
}: {
  user: DashUser | null; userReady: boolean; onNewProject: () => void; onNavigate?: () => void; onClose?: () => void;
}) {
  const { lang, wid, pid, scope, workspace, workspaces, projects, projectsError, reloadProjects } = useProject();
  const router = useRouter();
  const { profile, rev } = useSharedProfile();
  const name = displayUserName(profile, user);
  const t = (p: Parameters<typeof tr>[1]) => tr(lang, p);

  /* FIXER 7e8b155c (sir): sidebar bersih — Research Assistant = chat General
     workspace INI (tetap dalam layout, bukan redirect ke /tools/research);
     Media Transcribe & File Converter HAPUS dari sidebar (fitur tetap hidup
     di halaman /transcriber & /tools/pdf, diakses dari /tools — bukan nav). */
  const tools: { href: string; label: string; icon: string }[] = [
    { href: `/workspace/${wid}`, label: t(C.assistant), icon: "search" },
  ];

  return (
    /* FIXER 7e8b155c: outer = h-full tanpa scroll; hanya daftar (kolom tengah)
       yang scroll. History + kartu akun dipin di dasar — akun tidak lagi
       "mengapung" mengikuti panjang daftar proyek. */
    <div className="flex h-full min-h-0 flex-col p-4">
      <div className="flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto">
      <div className="flex items-center justify-between gap-2">
        <Link href="/dashboard" onClick={onNavigate} className={`${ROW} w-auto font-medium text-[var(--ink)]`}>
          <V2Icon name="grid" size={18} strokeWidth={1.6} />
          {t(C.back)}
        </Link>
        {onClose && (
          <button type="button" onClick={onClose} aria-label={t(C.closeMenu)} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-sm)] text-[var(--ink)] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]">
            <V2Icon name="x" size={18} strokeWidth={1.8} />
          </button>
        )}
      </div>

      <div>
        <p className="font-[family-name:var(--font-serif-v2)] text-[22px] leading-tight text-[var(--ink)]">{t(C.library)}</p>
        <p className="mt-1 text-[14px] text-[var(--muted)]">{t(C.libSub)}</p>
      </div>

      <div className="flex flex-col gap-1.5">
        <label htmlFor="pj-ws" className="text-[14px] text-[var(--muted)]">{t(C.workspace)}</label>
        <div className="relative">
          <select
            id="pj-ws"
            value={wid}
            onChange={(e) => { onNavigate?.(); router.push(`/workspace/${e.target.value}`); }}
            className="min-h-[44px] w-full appearance-none rounded-[var(--radius-sm)] border border-[var(--field-line)] bg-[var(--surface)] py-2 pl-3 pr-10 text-[16px] text-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]"
          >
            {!workspaces && <option value={wid}>{workspace?.name ?? t(C.loading)}</option>}
            {workspaces?.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
          <span aria-hidden="true" className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[var(--muted)]"><V2Icon name="chevron" size={14} /></span>
        </div>
      </div>

      <nav aria-label={t(C.projects)} className="flex flex-col gap-1">
        <p className="px-3 text-[14px] text-[var(--muted)]">{t(C.projects)}</p>
        {projects === null && (
          <div role="status" aria-busy="true" className="flex flex-col gap-2 px-3 py-1">
            <span className="v2-skeleton block h-5 w-[70%]" />
            <span className="v2-skeleton block h-5 w-[55%]" />
            <span className="sr-only">{t(C.projectsLoading)}</span>
          </div>
        )}
        {projects !== null && projectsError && (
          <div role="alert" className="v2-error mx-1 flex flex-col gap-2 px-3 py-3 text-[14px]">
            {t(C.projectsError)}
            <button type="button" onClick={reloadProjects} className="v2-btn-secondary w-fit">{t(C.retry)}</button>
          </div>
        )}
        {projects !== null && !projectsError && projects.length === 0 && (
          <p className="px-3 py-2 text-[14px] text-[var(--muted)]">{t(C.projectsEmpty)}</p>
        )}
        {/* M8: sesi awal "General" (urutan 1) = chat tingkat workspace; project bernomor mulai 2 di bawahnya */}
        <Link href={`/workspace/${wid}`} onClick={onNavigate} aria-current={scope === "workspace" ? "page" : undefined} className={`${ROW} ${scope === "workspace" ? "bg-[var(--surface)] font-medium text-[var(--ink)] ring-1 ring-[var(--line)]" : ""}`}>
          <span aria-hidden="true" className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[var(--ok-bg)] font-mono text-[12px] text-[var(--accent)]">1</span>
          <span className="min-w-0 flex-1 truncate">{tr8(lang, M8.general)}</span>
        </Link>
        {projects?.map((p) => {
          const active = p.id === pid;
          return (
            <Link
              key={p.id}
              href={`/workspace/${wid}/project/${p.id}`}
              aria-current={active ? "page" : undefined}
              onClick={onNavigate}
              className={`${ROW} ${active ? "bg-[var(--surface)] font-medium text-[var(--ink)] ring-1 ring-[var(--line)]" : ""}`}
            >
              <V2Icon name="chat" size={16} strokeWidth={1.5} className="shrink-0 text-[var(--muted)]" />
              <span className="min-w-0 flex-1 truncate">{p.name}</span>
              {active && <span aria-hidden="true" className="h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--accent)]" />}
            </Link>
          );
        })}
        <button type="button" onClick={onNewProject} className={`${ROW} text-[var(--accent)]`}>
          <V2Icon name="plus" size={16} strokeWidth={1.8} className="shrink-0" />
          {t(C.newProject)}
        </button>
      </nav>

      {/* S1b #2: bagian Research — buka panel riset + form terpandu di project
          AKTIF (bukan redirect /research/new). Hanya scope project. */}
      {scope === "project" && (
        <nav aria-label={t(C.research)} className="flex flex-col gap-1">
          <p className="px-3 text-[14px] text-[var(--muted)]">{t(C.research)}</p>
          <button
            type="button"
            onClick={() => { onNavigate?.(); researchBus.open(); }}
            className={ROW}
            data-testid="pj-research"
          >
            <V2Icon name="search" size={16} strokeWidth={1.5} className="shrink-0 text-[var(--muted)]" />
            {t(C.researchPanelTitle)}
          </button>
        </nav>
      )}

      {/* FIXER 7e8b155c: Research Assistant (chat General) aktif saat ini di scope workspace. */}
      <nav aria-label="Tools" className="flex flex-col gap-1 border-t border-[var(--line)] pt-4">
        {tools.map((x) => (
          <Link key={x.href} href={x.href} onClick={onNavigate} aria-current={x.href === `/workspace/${wid}` && scope === "workspace" ? "page" : undefined} className={`${ROW} ${x.href === `/workspace/${wid}` && scope === "workspace" ? "bg-[var(--surface)] font-medium text-[var(--ink)] ring-1 ring-[var(--line)]" : ""}`}>
            <V2Icon name={x.icon} size={16} strokeWidth={1.5} className="shrink-0 text-[var(--muted)]" />
            {x.label}
          </Link>
        ))}
      </nav>
      </div>

      {/* FIXER 7e8b155c: blok bawah = anchor (pin dasar, di luar kolom scroll) —
          kartu akun selalu menempel dasar sidebar sejajar History, tidak lagi
          "mengapung" mengikuti panjang daftar proyek. */}
      <div className="shrink-0 pt-4">
        <Link href="/history" onClick={onNavigate} className={ROW}>
          <V2Icon name="clock" size={16} strokeWidth={1.5} className="shrink-0 text-[var(--muted)]" />
          {t(C.history)}
        </Link>
        {userReady ? (
          <AccountMenu
            lang={lang} name={name.split(/\s+/)[0]} sub={t(C.role)}
            avatar={<Avatar profile={profile} rev={rev} name={user?.name} email={user?.email} size={36} testId="pj-avatar" />}
            onNavigate={onNavigate}
          />
        ) : (
          <div aria-busy="true" className="flex items-center gap-3 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] px-3 py-2.5">
            <span className="v2-skeleton block h-9 w-9 rounded-full" /><span className="v2-skeleton block h-4 w-24" />
          </div>
        )}
      </div>
    </div>
  );
}
