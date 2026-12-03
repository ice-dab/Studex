"use client";

// RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
// W20: /workspace — list "Workspaces". Form inline "Name a new workspace"
// DIHAPUS (spec §2: modal = satu-satunya pintu; tombol New workspace membuka
// modal sama). Judul "Workspaces"; plural {n} benar; error spesifik + Retry.
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { NewWorkspaceModal } from "@/components/dashboard-v2/NewWorkspaceModal";
import {
  errorKind,
  getProjects,
  getWorkspaces,
  type WsProject,
  type WsWorkspace,
} from "@/lib/workspace";
import type { Lang } from "@/components/dashboard-v2/i18n";

type ProjectMap = Record<string, WsProject[]>;

/** label eyebrow tipe (RESEARCH PAPER dsb.) — uppercase kunci enum. */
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

function errKey(kind: "not_found" | "forbidden" | "server" | "offline"): string {
  switch (kind) {
    case "not_found": return "workspace.errNotFound";
    case "forbidden": return "workspace.errForbidden";
    case "offline": return "workspace.errOffline";
    default: return "workspace.errServer";
  }
}

export default function WorkspaceListPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const [workspaces, setWorkspaces] = useState<WsWorkspace[] | null>(null);
  const [projects, setProjects] = useState<ProjectMap>({});
  const [errKind, setErrKind] = useState<"not_found" | "forbidden" | "server" | "offline" | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const v2Lang: Lang = lang === "ms" ? "bm" : "en";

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

  const reload = useCallback(() => {
    setErrKind(null);
    setWorkspaces(null);
    getWorkspaces()
      .then(async (r) => {
        setWorkspaces(r.workspaces);
        const map: ProjectMap = {};
        await Promise.all(
          r.workspaces.map(async (w) => {
            try {
              const p = await getProjects(w.id);
              map[w.id] = p.projects;
            } catch (e) {
              if (!handleAuthErr(e)) map[w.id] = [];
            }
          }),
        );
        setProjects({ ...map });
      })
      .catch((e) => {
        if (!handleAuthErr(e)) setErrKind(errorKind(e));
      });
  }, [handleAuthErr]);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <PageShell>
      <PageHead
        eyebrow={t("v2.eyebrow.workspace")}
        title={t("workspace.title")}
        lead={t("workspace.sub")}
        actions={
          <button type="button" className="v2-btn" onClick={() => setModalOpen(true)}>
            {t("workspace.newWs")}
          </button>
        }
      />

      {workspaces === null && !errKind && <SkeletonRows n={3} label={t("common.loading")} />}

      {errKind && <ErrorBlock message={t(errKey(errKind))} onRetry={reload} retryLabel={t("v2.retry")} />}

      {workspaces !== null && (
        <div className="flex flex-col gap-8">
          {workspaces.length === 0 && (
            <div className="v2-empty p-6">
              <p className="text-[14px] text-[#3F3E38]">{t("workspace.emptyWs")}</p>
            </div>
          )}

          {workspaces.map((w) => (
            <section key={w.id} aria-labelledby={`ws-${w.id}-heading`} className="flex flex-col gap-3">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <span>
                  <p className="v2-eyebrow">{wsTypeLabel(w.type)}</p>
                  <h2 id={`ws-${w.id}-heading`} className="v2-h2">
                    <Link href={`/workspace/${w.id}`} className="v2-focus">
                      {w.name}
                    </Link>
                  </h2>
                </span>
                <Link href={`/workspace/${w.id}`} className="v2-link">
                  {fmt(t("workspace.projectCount"), { n: projects[w.id]?.length ?? w.project_count })} →
                </Link>
              </div>

              <ul className="grid grid-cols-1 gap-2 min-[600px]:grid-cols-2">
                {(projects[w.id] ?? []).map((p) => (
                  <li key={p.id}>
                    <Link
                      href={`/workspace/${w.id}/project/${p.id}`}
                      className="v2-card v2-focus flex flex-col gap-1.5 p-4"
                    >
                      <span className="font-serif text-[19px] leading-tight text-[#1A1A18]">{p.name}</span>
                      <span className="v2-meta">
                        {fmt(t("workspace.docCount"), { n: p.document_count })} ·{" "}
                        {fmt(t("workspace.sessionCount"), { n: p.ask_session_count })}
                      </span>
                      <span className="text-[13px] font-medium text-[#0E6F59]">{t("workspace.openProject")} →</span>
                    </Link>
                  </li>
                ))}
                {projects[w.id] && projects[w.id].length === 0 && (
                  <li className="v2-empty col-span-full p-4">
                    <p className="text-[14px] text-[#3F3E38]">{t("workspace.emptyProjects")}</p>
                  </li>
                )}
              </ul>
            </section>
          ))}
        </div>
      )}

      <NewWorkspaceModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={(ws) => {
          reload();
          router.push(`/workspace/${ws.id}`);
        }}
        lang={v2Lang}
      />
    </PageShell>
  );
}
