"use client";

// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7: /workspace — list workspaces + projects per workspace.
// w12a: restyle v2 (PageShell + kartu hairline + empty dashed).
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import {
  createProject,
  createWorkspace,
  getProjects,
  getWorkspaces,
  type WsProject,
  type WsWorkspace,
} from "@/lib/workspace";

type ProjectMap = Record<string, WsProject[]>;

export default function WorkspaceListPage() {
  const { t } = useLang();
  const router = useRouter();
  const [workspaces, setWorkspaces] = useState<WsWorkspace[] | null>(null);
  const [projects, setProjects] = useState<ProjectMap>({});
  const [error, setError] = useState(false);
  const [busyWs, setBusyWs] = useState(false);
  const [wsName, setWsName] = useState("");
  const [wsErr, setWsErr] = useState<string | null>(null);
  // new-project form state per workspace (only one open at a time)
  const [openForm, setOpenForm] = useState<string | null>(null);
  const [projName, setProjName] = useState("");
  const [projErr, setProjErr] = useState<string | null>(null);
  const [busyProj, setBusyProj] = useState(false);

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
    setError(false);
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
        if (!handleAuthErr(e)) setError(true);
      });
  }, [handleAuthErr]);

  useEffect(() => {
    // GET /api/workspaces auto-creates a default workspace (idempotent).
    reload();
  }, [reload]);

  const submitWorkspace = async () => {
    const name = wsName.trim();
    if (!name) {
      setWsErr(t("workspace.nameRequired"));
      return;
    }
    setBusyWs(true);
    setWsErr(null);
    try {
      const w = await createWorkspace(name);
      setWorkspaces((cur) => [...(cur ?? []), w]);
      setProjects((cur) => ({ ...cur, [w.id]: [] }));
      setWsName("");
    } catch (e) {
      if (!handleAuthErr(e)) setWsErr(t("workspace.errLoad"));
    } finally {
      setBusyWs(false);
    }
  };

  const submitProject = async (wid: string) => {
    const name = projName.trim();
    if (!name) {
      setProjErr(t("workspace.nameRequired"));
      return;
    }
    setBusyProj(true);
    setProjErr(null);
    try {
      const p = await createProject(wid, name);
      setProjects((cur) => ({ ...cur, [wid]: [...(cur[wid] ?? []), p] }));
      setProjName("");
      setOpenForm(null);
    } catch (e) {
      if (!handleAuthErr(e)) setProjErr(t("workspace.errLoad"));
    } finally {
      setBusyProj(false);
    }
  };

  return (
    <PageShell>
      <PageHead eyebrow={t("v2.eyebrow.workspace")} title={t("workspace.title")} lead={t("workspace.sub")} />

      {workspaces === null && !error && <SkeletonRows n={3} label={t("common.loading")} />}

      {error && <ErrorBlock message={t("workspace.errLoad")} onRetry={reload} retryLabel={t("v2.retry")} />}

      {workspaces !== null && (
        <div className="flex flex-col gap-8">
          <section aria-labelledby="ws-new-heading" className="flex flex-col gap-2">
            <h2 id="ws-new-heading" className="sr-only">
              {t("workspace.createWs")}
            </h2>
            <div className="v2-card flex flex-col gap-2 p-4 min-[600px]:flex-row min-[600px]:items-center">
              <label htmlFor="ws-new-name" className="sr-only">
                {t("v2.ws.hint")}
              </label>
              <input
                id="ws-new-name"
                className="v2-input min-[600px]:flex-1"
                type="text"
                value={wsName}
                maxLength={200}
                placeholder={t("v2.ws.hint")}
                onChange={(e) => setWsName(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !busyWs) void submitWorkspace();
                }}
                aria-invalid={wsErr ? true : undefined}
                aria-describedby={wsErr ? "ws-new-err" : undefined}
              />
              <button className="v2-btn min-[600px]:w-fit" disabled={busyWs} onClick={() => void submitWorkspace()}>
                {busyWs ? t("workspace.creating") : t("workspace.newWs")}
              </button>
            </div>
            {wsErr && (
              <p id="ws-new-err" role="alert" className="text-[13px] text-[#A3291F]">
                {wsErr}
              </p>
            )}
          </section>

          {workspaces.length === 0 && (
            <div className="v2-empty p-6">
              <p className="text-[14px] text-[#3F3E38]">{t("workspace.emptyWs")}</p>
            </div>
          )}

          {workspaces.map((w) => (
            <section key={w.id} aria-labelledby={`ws-${w.id}-heading`} className="flex flex-col gap-3">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h2 id={`ws-${w.id}-heading`} className="v2-h2">
                  {w.name}
                </h2>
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

              {openForm === w.id ? (
                <div className="flex flex-col gap-2">
                  <div className="flex flex-col gap-2 min-[600px]:flex-row">
                    <label htmlFor={`np-${w.id}`} className="sr-only">
                      {t("workspace.nameLabel")}
                    </label>
                    <input
                      id={`np-${w.id}`}
                      className="v2-input min-[600px]:flex-1"
                      type="text"
                      value={projName}
                      maxLength={200}
                      placeholder={t("workspace.namePlaceholder")}
                      onChange={(e) => setProjName(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && !busyProj) void submitProject(w.id);
                      }}
                      aria-invalid={projErr ? true : undefined}
                      aria-describedby={projErr ? `np-err-${w.id}` : undefined}
                    />
                    <button
                      className="v2-btn min-[600px]:w-fit"
                      disabled={busyProj}
                      onClick={() => void submitProject(w.id)}
                    >
                      {busyProj ? t("workspace.creating") : t("workspace.save")}
                    </button>
                    <button
                      className="v2-btn-secondary min-[600px]:w-fit"
                      onClick={() => {
                        setOpenForm(null);
                        setProjErr(null);
                        setProjName("");
                      }}
                    >
                      {t("workspace.cancel")}
                    </button>
                  </div>
                  {projErr && (
                    <p id={`np-err-${w.id}`} role="alert" className="text-[13px] text-[#A3291F]">
                      {projErr}
                    </p>
                  )}
                </div>
              ) : (
                <button
                  className="v2-btn-secondary w-fit"
                  onClick={() => {
                    setOpenForm(w.id);
                    setProjErr(null);
                  }}
                >
                  {t("workspace.newProject")}
                </button>
              )}
            </section>
          ))}
        </div>
      )}
    </PageShell>
  );
}
