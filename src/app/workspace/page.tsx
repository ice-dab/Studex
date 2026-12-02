"use client";

// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7: /workspace — list workspaces + projects per workspace.
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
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

  useEffect(() => {
    // GET /api/workspaces auto-creates a default workspace (idempotent).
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
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-serif text-2xl font-bold">{t("workspace.title")}</h1>
            <p className="mt-1 max-w-2xl text-sm text-ink/70">{t("workspace.sub")}</p>
          </div>
        </div>

        {workspaces === null && !error && (
          <div role="status" aria-busy="true" className="flex flex-col gap-2">
            {Array.from({ length: 3 }, (_, i) => (
              <div key={i} className="h-20 rounded border border-ink/10 bg-ink/5" />
            ))}
            <span className="sr-only">{t("common.loading")}</span>
          </div>
        )}

        {error && (
          <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
            {t("workspace.errLoad")}
          </p>
        )}

        {workspaces !== null && (
          <div className="flex flex-col gap-6">
            <section aria-labelledby="ws-new-heading" className="flex flex-col gap-2">
              <h2 id="ws-new-heading" className="sr-only">
                {t("workspace.createWs")}
              </h2>
              <div className="card flex flex-col gap-2 p-4 sm:flex-row sm:items-center">
                <label htmlFor="ws-new-name" className="sr-only">
                  {t("workspace.createWs")}
                </label>
                <input
                  id="ws-new-name"
                  className="field-input flex-1"
                  type="text"
                  value={wsName}
                  maxLength={200}
                  placeholder={t("workspace.createWs")}
                  onChange={(e) => setWsName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !busyWs) void submitWorkspace();
                  }}
                  aria-invalid={wsErr ? true : undefined}
                  aria-describedby={wsErr ? "ws-new-err" : undefined}
                />
                <button className="btn-primary sm:w-fit" disabled={busyWs} onClick={() => void submitWorkspace()}>
                  {busyWs ? t("workspace.creating") : t("workspace.newWs")}
                </button>
              </div>
              {wsErr && (
                <p id="ws-new-err" role="alert" className="text-sm text-bad">
                  {wsErr}
                </p>
              )}
            </section>

            {workspaces.length === 0 && (
              <p className="card p-6 text-sm text-ink/70">{t("workspace.emptyWs")}</p>
            )}

            {workspaces.map((w) => (
              <section key={w.id} aria-labelledby={`ws-${w.id}-heading`} className="flex flex-col gap-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 id={`ws-${w.id}-heading`} className="font-serif text-xl font-bold">
                    {w.name}
                  </h2>
                  <Link
                    href={`/workspace/${w.id}`}
                    className="text-sm font-medium text-teal-hover hover:underline"
                  >
                    {fmt(t("workspace.projectCount"), { n: projects[w.id]?.length ?? w.project_count })} →
                  </Link>
                </div>

                <ul className="flex flex-col gap-2">
                  {(projects[w.id] ?? []).map((p) => (
                    <li key={p.id}>
                      <Link
                        href={`/workspace/${w.id}/project/${p.id}`}
                        className="card flex flex-col gap-1 p-4 hover:border-teal/40"
                      >
                        <span className="font-serif text-base font-semibold text-ink">{p.name}</span>
                        <span className="text-sm text-ink/70">
                          {fmt(t("workspace.docCount"), { n: p.document_count })} ·{" "}
                          {fmt(t("workspace.sessionCount"), { n: p.ask_session_count })}
                        </span>
                        <span className="text-sm text-teal-hover">{t("workspace.openProject")} →</span>
                      </Link>
                    </li>
                  ))}
                  {projects[w.id] && projects[w.id].length === 0 && (
                    <li className="card p-4 text-sm text-ink/70">{t("workspace.emptyProjects")}</li>
                  )}
                </ul>

                {openForm === w.id ? (
                  <div className="flex flex-col gap-2">
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <label htmlFor={`np-${w.id}`} className="sr-only">
                        {t("workspace.nameLabel")}
                      </label>
                      <input
                        id={`np-${w.id}`}
                        className="field-input flex-1"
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
                        className="btn-primary sm:w-fit"
                        disabled={busyProj}
                        onClick={() => void submitProject(w.id)}
                      >
                        {busyProj ? t("workspace.creating") : t("workspace.save")}
                      </button>
                      <button
                        className="btn-secondary sm:w-fit"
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
                      <p id={`np-err-${w.id}`} role="alert" className="text-sm text-bad">
                        {projErr}
                      </p>
                    )}
                  </div>
                ) : (
                  <button
                    className="btn-secondary w-fit"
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
      </div>
    </AppShell>
  );
}
