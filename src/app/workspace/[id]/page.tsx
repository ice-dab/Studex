"use client";

// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7: /workspace/[id] — workspace view: project list + workspace-mode ask.
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { useT } from "@/i18n/w12b";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { AskPanel } from "@/components/AskPanel";
import { getProjects, type WsProject } from "@/lib/workspace";
import { WorkspaceEmptyState } from "@/components/dashboard-v2/WorkspaceEmptyState";

export default function WorkspaceViewPage() {
  const { t } = useLang();
  const router = useRouter();
  const { t: x } = useT();
  const params = useParams<{ id: string }>();
  const wid = params?.id ?? "";
  const [projects, setProjects] = useState<WsProject[] | null>(null);
  const [error, setError] = useState(false);
  // w11: type workspace (Journal → Entries) — marker localStorage dari modal
  // create (mock). TODO nyata: ambil dari GET /api/workspaces/<id> bila backend
  // sudah expose type per workspace.
  const [isJournal, setIsJournal] = useState(false);

  useEffect(() => {
    if (!wid) return;
    try {
      setIsJournal(window.localStorage.getItem(`w11-ws-type-${wid}`) === "journal");
    } catch { /* private mode — fallback Add project */ }
  }, [wid]);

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

  useEffect(() => {
    if (!wid) return;
    getProjects(wid)
      .then((r) => setProjects(r.projects))
      .catch((e) => {
        if (!handleAuthErr(e)) setError(true);
      });
  }, [wid, handleAuthErr]);

  return (
    <PageShell>
      <div className="flex flex-col gap-8">
        <Link href="/workspace" className="v2-backlink">
          ← {t("workspace.backToWorkspaces")}
        </Link>
        <PageHead eyebrow={x("eyebrow.ws")} title={t("workspace.title")} />

        {projects === null && !error && <SkeletonRows n={3} label={t("common.loading")} />}

        {error && <ErrorBlock message={t("workspace.errLoad")} />}

        {projects !== null && (
          <div className="flex flex-col gap-8 lg:flex-row lg:gap-8">
            <div className="min-w-0 flex-1 flex flex-col gap-8">
              <section aria-labelledby="wv-projects-heading" className="flex flex-col gap-3">
                <h2 id="wv-projects-heading" className="v2-h3">
                  {t("workspace.projects")}
                </h2>
                {projects.length === 0 && (
                  <WorkspaceEmptyState
                    lang={(typeof window !== "undefined" && document.documentElement.lang === "ms") ? "bm" : "en"}
                    isJournal={isJournal}
                    onAdd={() => {/* placeholder — form project out of scope (spec) */}}
                  />
                )}
                <ul className="flex flex-col gap-2">
                  {projects.map((p) => (
                    <li key={p.id}>
                      <Link
                        href={`/workspace/${wid}/project/${p.id}`}
                        className="v2-card flex flex-col gap-1 p-5"
                      >
                        <span className="font-[family-name:var(--font-serif-v2)] text-[20px] leading-[1.25]">{p.name}</span>
                        <span className="v2-meta">
                          {fmt(t("workspace.docCount"), { n: p.document_count })} ·{" "}
                          {fmt(t("workspace.sessionCount"), { n: p.ask_session_count })}
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
                <Link href="/workspace" className="v2-btn-secondary w-fit">
                  {t("workspace.newProject")}
                </Link>
              </section>

              <AskPanel mode={{ kind: "workspace", wid }} onAuthError={handleAuthErr} ariaTitleId="wv-ask-heading" />
            </div>
          </div>
        )}
      </div>
    </PageShell>
  );
}
