"use client";

// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7: /workspace/[id]/project/[pid] — project view: upload, docs, rename, project-mode ask.
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { AskPanel } from "@/components/AskPanel";
import { AdvisorPanel } from "@/components/AdvisorPanel";
import {
  detachProjectFile,
  getProjectDetail,
  renameProject,
  uploadProjectFile,
  type WsDocument,
  type WsProject,
} from "@/lib/workspace";

const ACCEPTED_EXTS = ["pdf", "md", "txt", "docx", "pptx"] as const;
const MAX_MB = 25;

function validateFile(name: string, sizeBytes: number): string | null {
  const i = name.lastIndexOf(".");
  const ext = i > 0 ? name.slice(i + 1).toLowerCase() : "";
  if (!(ACCEPTED_EXTS as readonly string[]).includes(ext)) {
    return `Unsupported file type .${ext}. Allowed: ${ACCEPTED_EXTS.join(", ")}.`;
  }
  if (sizeBytes > MAX_MB * 1024 * 1024) return `File exceeds ${MAX_MB}MB limit.`;
  return null;
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function ProjectViewPage() {
  const { t } = useLang();
  const router = useRouter();
  const params = useParams<{ id: string; pid: string }>();
  const wid = params?.id ?? "";
  const pid = params?.pid ?? "";
  const [project, setProject] = useState<WsProject | null>(null);
  const [documents, setDocuments] = useState<WsDocument[] | null>(null);
  const [error, setError] = useState(false);
  const [busyUpload, setBusyUpload] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [removingId, setRemovingId] = useState<string | null>(null);
  const [renaming, setRenaming] = useState(false);
  const [renameValue, setRenameValue] = useState("");
  const [renameBusy, setRenameBusy] = useState(false);
  const [renameError, setRenameError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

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

  const load = useCallback(async () => {
    if (!wid || !pid) return;
    try {
      const r = await getProjectDetail(wid, pid);
      setProject(r.project);
      setDocuments(r.documents);
    } catch (e) {
      if (!handleAuthErr(e)) setError(true);
    }
  }, [wid, pid, handleAuthErr]);

  useEffect(() => {
    void load();
  }, [load]);

  const onPick = (f: File | null) => {
    if (!f || busyUpload) return;
    const err = validateFile(f.name, f.size);
    if (err) {
      setUploadError(err);
      return;
    }
    setUploadError(null);
    setBusyUpload(true);
    uploadProjectFile(wid, pid, f)
      .then(() => load())
      .catch((e) => {
        if (!handleAuthErr(e)) setUploadError(t("workspace.errUpload"));
      })
      .finally(() => {
        setBusyUpload(false);
        if (inputRef.current) inputRef.current.value = "";
      });
  };

  const onRemove = (doc: WsDocument) => {
    if (removingId || !window.confirm(t("workspace.confirmRemove"))) return;
    setRemovingId(doc.id);
    detachProjectFile(wid, pid, doc.id)
      .then(() => load())
      .catch((e) => {
        if (!handleAuthErr(e)) setError(true);
      })
      .finally(() => setRemovingId(null));
  };

  const submitRename = async () => {
    const name = renameValue.trim();
    if (!name) {
      setRenameError(t("workspace.nameRequired"));
      return;
    }
    setRenameBusy(true);
    setRenameError(null);
    try {
      const p = await renameProject(wid, pid, name);
      setProject(p);
      setRenaming(false);
    } catch (e) {
      if (!handleAuthErr(e)) setRenameError(t("workspace.errLoad"));
    } finally {
      setRenameBusy(false);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div>
          <Link href={`/workspace/${wid}`} className="text-sm font-medium text-teal-hover hover:underline">
            ← {t("workspace.backToWorkspace")}
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-3">
            {renaming ? (
              <div className="flex w-full flex-col gap-2 sm:flex-row sm:items-center">
                <label htmlFor="proj-rename" className="sr-only">
                  {t("workspace.nameLabel")}
                </label>
                <input
                  id="proj-rename"
                  className="field-input flex-1"
                  type="text"
                  value={renameValue}
                  maxLength={200}
                  onChange={(e) => setRenameValue(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !renameBusy) void submitRename();
                  }}
                  aria-invalid={renameError ? true : undefined}
                  aria-describedby={renameError ? "proj-rename-err" : undefined}
                />
                <button className="btn-primary sm:w-fit" disabled={renameBusy} onClick={() => void submitRename()}>
                  {renameBusy ? t("workspace.saving") : t("workspace.save")}
                </button>
                <button
                  className="btn-secondary sm:w-fit"
                  onClick={() => {
                    setRenaming(false);
                    setRenameError(null);
                  }}
                >
                  {t("workspace.cancel")}
                </button>
              </div>
            ) : (
              <>
                <h1 className="font-serif text-2xl font-bold">{project?.name ?? t("common.loading")}</h1>
                {project && (
                  <button
                    className="btn-secondary w-fit"
                    onClick={() => {
                      setRenameValue(project.name);
                      setRenaming(true);
                    }}
                  >
                    {t("workspace.rename")}
                  </button>
                )}
              </>
            )}
          </div>
          {renameError && (
            <p id="proj-rename-err" role="alert" className="mt-2 text-sm text-bad">
              {renameError}
            </p>
          )}
        </div>

        {error && (
          <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
            {t("workspace.errLoad")}
          </p>
        )}

        {project === null && !error && (
          <div role="status" aria-busy="true" className="h-16 rounded border border-ink/10 bg-ink/5" />
        )}

        <div className="flex flex-col gap-8 lg:flex-row lg:gap-8">
          <div className="min-w-0 flex-1 flex flex-col gap-8">
            <section aria-labelledby="proj-upload-heading" className="flex flex-col gap-2">
              <h2 id="proj-upload-heading" className="font-semibold">
                {t("workspace.upload")}
              </h2>
              <button
                type="button"
                aria-describedby="proj-upload-hint"
                disabled={busyUpload}
                onClick={() => inputRef.current?.click()}
                className="card flex min-h-[44px] flex-col items-center gap-2 p-6 text-center hover:border-teal/50 disabled:opacity-50"
              >
                <span className="text-sm text-ink/70">
                  {busyUpload ? t("workspace.uploading") : t("workspace.upload")}
                </span>
                <span id="proj-upload-hint" className="text-xs text-ink/60">
                  {t("workspace.uploadHint")}
                </span>
              </button>
              <input
                ref={inputRef}
                id="proj-file-input"
                type="file"
                accept={ACCEPTED_EXTS.map((e) => `.${e}`).join(",")}
                className="sr-only"
                onChange={(e) => onPick(e.target.files?.[0] ?? null)}
              />
              {uploadError && (
                <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
                  {uploadError}
                </p>
              )}
            </section>

            <section aria-labelledby="proj-docs-heading" className="flex flex-col gap-2">
              <h2 id="proj-docs-heading" className="font-semibold">
                {t("workspace.docs")}
              </h2>
              {documents === null && !error && (
                <div role="status" aria-busy="true" className="h-16 rounded border border-ink/10 bg-ink/5" />
              )}
              {documents !== null && documents.length === 0 && (
                <p className="card p-6 text-sm text-ink/70">{t("workspace.emptyDocs")}</p>
              )}
              {documents !== null && documents.length > 0 && (
                <ul className="flex flex-col gap-2">
                  {documents.map((d) => (
                    <li key={d.id} className="card flex items-center justify-between gap-4 p-4">
                      <span className="min-w-0">
                        <span className="block truncate font-medium text-ink">{d.name}</span>
                        <span className="block text-sm text-ink/70">
                          {d.kind} · {formatSize(d.size_bytes)}
                        </span>
                      </span>
                      <button
                        className="btn-secondary shrink-0"
                        disabled={removingId === d.id}
                        onClick={() => onRemove(d)}
                        aria-label={`${t("workspace.remove")} ${d.name}`}
                      >
                        {removingId === d.id ? t("workspace.removing") : t("workspace.remove")}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {documents !== null && (
              <AdvisorPanel documents={documents} onAuthError={handleAuthErr} />
            )}

            {project && (
              <AskPanel
                mode={{ kind: "project", wid, pid }}
                onAuthError={handleAuthErr}
                ariaTitleId="proj-ask-heading"
              />
            )}
          </div>
        </div>

        {project && (
          <p className="text-xs text-ink/60">
            {fmt(t("workspace.docCount"), { n: project.document_count })} ·{" "}
            {fmt(t("workspace.sessionCount"), { n: project.ask_session_count })}
          </p>
        )}
      </div>
    </AppShell>
  );
}
