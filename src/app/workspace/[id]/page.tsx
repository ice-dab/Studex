"use client";

// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7: /workspace/[id] — workspace view: project list + workspace-mode ask.
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { AskPanel } from "@/components/AskPanel";
import { getProjects, type WsProject } from "@/lib/workspace";
import { WorkspaceEmptyState } from "@/components/dashboard-v2/WorkspaceEmptyState";

export default function WorkspaceViewPage() {
  const { t } = useLang();
  const router = useRouter();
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
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <Link href="/workspace" className="text-sm font-medium text-teal-hover hover:underline">
            ← {t("workspace.backToWorkspaces")}
          </Link>
          <h1 className="mt-1 font-serif text-2xl font-bold">{t("workspace.title")}</h1>
        </div>

        {projects === null && !error && (
          <div role="status" aria-busy="true" className="flex flex-col gap-2">
            {Array.from({ length: 3 }, (_, i) => (
              <div key={i} className="h-16 rounded border border-ink/10 bg-ink/5" />
            ))}
            <span className="sr-only">{t("common.loading")}</span>
          </div>
        )}

        {error && (
          <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
            {t("workspace.errLoad")}
          </p>
        )}

        {projects !== null && (
          <div className="flex flex-col gap-8 lg:flex-row lg:gap-8">
            <div className="min-w-0 flex-1 flex flex-col gap-8">
              <section aria-labelledby="wv-projects-heading" className="flex flex-col gap-3">
                <h2 id="wv-projects-heading" className="font-semibold">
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
                        className="card flex flex-col gap-1 p-4 hover:border-teal/40"
                      >
                        <span className="font-serif text-base font-semibold text-ink">{p.name}</span>
                        <span className="text-sm text-ink/70">
                          {fmt(t("workspace.docCount"), { n: p.document_count })} ·{" "}
                          {fmt(t("workspace.sessionCount"), { n: p.ask_session_count })}
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
                <Link href="/workspace" className="btn-secondary w-fit">
                  {t("workspace.newProject")}
                </Link>
              </section>

              <AskPanel mode={{ kind: "workspace", wid }} onAuthError={handleAuthErr} ariaTitleId="wv-ask-heading" />
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
