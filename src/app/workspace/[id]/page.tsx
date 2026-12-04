// RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
"use client";
/* W20: /workspace/[id] — detail workspace.
   - Judul = NAMA workspace (bukan "Workspace"); eyebrow = tipe (RESEARCH PAPER).
   - GET /api/workspaces/{id} (nyata; touch last_opened_at di backend).
   - Empty state: "Add your first project" + template saran per tipe
     (GET /api/workspaces/{id}/templates), boleh edit/skip.
   - New Project: dari dalam workspace — tanpa picker (NewProjectModal).
   - Error spesifik (not found / no permission / server / offline) + Retry. */

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { AskPanel } from "@/components/AskPanel";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { NewProjectModal } from "@/components/dashboard-v2/NewProjectModal";
import { DeleteAction } from "@/components/m8/DeleteAction";
import { M, tr } from "@/components/m8/copy";
import {
  deleteProject,
  deleteWorkspace,
  errorKind,
  type ErrorKind,
  getProjects,
  getWorkspace,
  getWorkspaceTemplates,
  type WsProject,
  type WsTemplateItem,
  type WsWorkspace,
} from "@/lib/workspace";
import { MODAL_COPY, pick } from "@/components/dashboard-v2/modal-i18n";
import type { Lang } from "@/components/dashboard-v2/i18n";

function wsTypeLabel(type: string | null): string {
  switch (type) {
    case "research_paper": return "RESEARCH PAPER";
    case "assignment": return "ASSIGNMENT";
    case "journal": return "JOURNAL";
    case "essay": return "ESSAY";
    case "others": return "OTHERS";
    default: return "WORKSPACE";
  }
}

function errKey(kind: ErrorKind): string {
  switch (kind) {
    case "not_found": return "workspace.errNotFound";
    case "forbidden": return "workspace.errForbidden";
    case "offline": return "workspace.errOffline";
    default: return "workspace.errServer";
  }
}

const EMPTY_CPY = {
  heading: ["Add your first project.", "Tambah projek pertama anda."],
  headingJournal: ["Add your first entry.", "Tambah entri pertama anda."],
  body: [
    "Projects can be chapters of a long work — Chapter 1, Chapter 2, Chapter 3 — or separate tasks and assignments inside this workspace.",
    "Projek boleh jadi bab bagi kerja panjang — Bab 1, Bab 2, Bab 3 — atau tugasan berasingan di dalam ruang kerja ini.",
  ],
  bodyJournal: [
    "Entries are dated pieces of ongoing work — reflections, notes, or drafts added over time inside this journal.",
    "Entri ialah kerja berterusan bertarikh — refleksi, nota atau draf yang ditambah dari masa ke semasa dalam jurnal ini.",
  ],
  suggested: ["Suggested sections — edit or skip", "Saranan bahagian — edit atau langkau"],
} as const;

export default function WorkspaceViewPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const v2Lang: Lang = lang === "ms" ? "bm" : "en";
  const tp = (pair: readonly [string, string]) => pick(v2Lang, pair);
  const params = useParams<{ id: string }>();
  const wid = params?.id ?? "";
  const [ws, setWs] = useState<WsWorkspace | null>(null);
  const [projects, setProjects] = useState<WsProject[] | null>(null);
  const [templates, setTemplates] = useState<WsTemplateItem[] | null>(null);
  const [errKind, setErrKind] = useState<ErrorKind | null>(null);
  const [projModalOpen, setProjModalOpen] = useState(false);

  const handleAuthErr = useCallback(
    (e: unknown) => {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return true;
      }
      return false;
    },
    [router],
  );

  const load = useCallback(() => {
    if (!wid) return;
    setErrKind(null);
    setWs(null);
    setProjects(null);
    setTemplates(null);
    getWorkspace(wid)
      .then((w) => {
        setWs(w);
        return getProjects(wid);
      })
      .then((r) => {
        setProjects(r.projects);
        return getWorkspaceTemplates(wid);
      })
      .then((r) => setTemplates(r.templates))
      .catch((e) => {
        if (!handleAuthErr(e)) setErrKind(errorKind(e));
      });
  }, [wid, handleAuthErr]);

  useEffect(() => {
    load();
  }, [load]);

  const isJournal = ws?.type === "journal";
  const empty = projects !== null && projects.length === 0;

  return (
    <PageShell>
      <div className="flex flex-col gap-8">
        <Link href="/workspace" className="v2-backlink">
          ← {t("workspace.backToWorkspaces")}
        </Link>

        {ws === null && !errKind && <SkeletonRows n={3} label={t("common.loading")} />}

        {errKind && <ErrorBlock message={t(errKey(errKind))} onRetry={load} retryLabel={t("v2.retry")} />}

        {ws !== null && (
          <>
            <PageHead
              eyebrow={wsTypeLabel(ws.type)}
              title={ws.name}
              lead={ws.description || undefined}
              actions={
                <>
                  <DeleteAction
                    lang={lang} withText label={tr(lang, M.wsDel)} title={M.delWsT} body={M.delWsB} expected={ws.name}
                    run={() => deleteWorkspace(wid)} onDone={() => router.replace("/workspace")} onAuthError={handleAuthErr}
                  />
                  <button type="button" className="v2-btn" onClick={() => setProjModalOpen(true)}>
                    {isJournal ? tp(MODAL_COPY.ctaJournal) : t("workspace.newProject")}
                  </button>
                </>
              }
            />

            {projects !== null && (
              <div className="flex flex-col gap-8 lg:flex-row lg:gap-8">
                <div className="min-w-0 flex-1 flex flex-col gap-8">
                  <section aria-labelledby="wv-projects-heading" className="flex flex-col gap-3">
                    <h2 id="wv-projects-heading" className="v2-h3">
                      {isJournal ? (lang === "ms" ? "Entri" : "Entries") : t("workspace.projects")}
                    </h2>

                    {empty && (
                      <div className="rounded-[12px] border border-dashed border-[#B9B7AB] bg-[#FFFFFF]/40 px-6 py-8">
                        <V2Icon name="book" size={28} strokeWidth={1.5} className="mb-3 text-[#0E6F59]" />
                        <p className="font-serif text-[24px] leading-[1.2] text-[#1A1A18]">
                          {tp(isJournal ? EMPTY_CPY.headingJournal : EMPTY_CPY.heading)}
                        </p>
                        <p className="mt-2 max-w-[520px] text-[14.5px] leading-[1.5] text-[#3F3E38]">
                          {tp(isJournal ? EMPTY_CPY.bodyJournal : EMPTY_CPY.body)}
                        </p>
                        <button
                          type="button"
                          onClick={() => setProjModalOpen(true)}
                          className="focus-visible:w9-focus mt-5 flex h-11 cursor-pointer items-center gap-2 rounded-[8px] border border-[#0E6F59] bg-[#0E6F59] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:border-[#0B594A] hover:bg-[#0B594A]"
                        >
                          {isJournal ? tp(MODAL_COPY.ctaJournal) : tp(MODAL_COPY.cta)}
                        </button>

                        {/* template saran per tipe (backend /templates) — edit/skip */}
                        {templates !== null && templates.length > 0 && (
                          <div className="mt-6">
                            <p className="v2-eyebrow">{tp(EMPTY_CPY.suggested)}</p>
                            <ul className="mt-3 flex flex-wrap gap-2">
                              {templates.map((tpl) => (
                                <li key={tpl.name}>
                                  <button
                                    type="button"
                                    className="v2-focus flex min-h-[44px] cursor-pointer items-center rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 text-[13.5px] text-[#1A1A18] transition-colors duration-[120ms] hover:border-[#1A1A18]"
                                    onClick={() => setProjModalOpen(true)}
                                  >
                                    {tpl.name}
                                  </button>
                                </li>
                              ))}
                            </ul>
                            <p className="mt-2 text-[12.5px] text-[#5C5B53]">
                              {lang === "ms"
                                ? "Klik saranan untuk mula, atau langkau dan namakan sendiri."
                                : "Tap a suggestion to start, or skip and name it yourself."}
                            </p>
                          </div>
                        )}
                      </div>
                    )}

                    {/* M8: sesi awal "General" = chat tingkat workspace (urutan 1). Konteks = seluruh dokumen workspace. */}
                    <a href="#wv-ask-heading" className="v2-card v2-focus flex flex-col gap-1 p-5">
                      <span className="flex items-center gap-2.5">
                        <span aria-hidden="true" className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[var(--ok-bg)] font-mono text-[12px] text-[var(--accent)]">1</span>
                        <span className="min-w-0 font-[family-name:var(--font-serif-v2)] text-[20px] leading-[1.25]">{tr(lang, M.general)}</span>
                      </span>
                      <span className="v2-meta">{tr(lang, M.generalHint)}</span>
                    </a>

                    {!empty && (
                      <ul className="flex flex-col gap-2">
                        {projects.map((p) => (
                          <li key={p.id} className="relative">
                            <Link
                              href={`/workspace/${wid}/project/${p.id}`}
                              className="v2-card v2-focus flex flex-col gap-1 p-5 pr-14"
                            >
                              <span className="flex items-center gap-2.5">
                                <V2Icon name="chat" size={18} strokeWidth={1.6} className="shrink-0 text-[var(--accent)]" />
                                <span className="min-w-0 font-[family-name:var(--font-serif-v2)] text-[20px] leading-[1.25]">{p.name}</span>
                              </span>
                              <span className="v2-meta">
                                {fmt(t("workspace.docCount"), { n: p.document_count })} ·{" "}
                                {fmt(t("workspace.sessionCount"), { n: p.ask_session_count })}
                              </span>
                            </Link>
                            <div className="absolute right-2 top-2">
                              <DeleteAction
                                lang={lang} label={`${tr(lang, M.projDel)}: ${p.name}`} title={M.delProjT} body={M.delProjB}
                                run={() => deleteProject(wid, p.id)} onDone={load} onAuthError={handleAuthErr}
                              />
                            </div>
                          </li>
                        ))}
                      </ul>
                    )}

                    {!empty && (
                      <button type="button" className="v2-btn-secondary w-fit" onClick={() => setProjModalOpen(true)}>
                        {t("workspace.newProject")}
                      </button>
                    )}
                  </section>

                  <AskPanel mode={{ kind: "workspace", wid }} onAuthError={handleAuthErr} ariaTitleId="wv-ask-heading" />
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* New Project dari DALAM workspace — tanpa picker */}
      {ws && (
        <NewProjectModal
          open={projModalOpen}
          onClose={() => setProjModalOpen(false)}
          onCreated={(p, w) => {
            load();
            router.push(`/workspace/${w}/project/${p.id}`);
          }}
          lang={v2Lang}
          workspace={{ id: ws.id, name: ws.name }}
        />
      )}
    </PageShell>
  );
}
