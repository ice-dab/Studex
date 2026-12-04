"use client";

// RUN_ID=05902b13-cf26-42aa-9686-8cc6954d2d0d
// M8: /workspace = grid SEMUA card workspace, TANPA project di dalamnya (spec sir poin 2).
// Tiap card: link ke workspace + tombol hapus (konfirmasi). Loading/kosong/galat/berhasil.
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import { NewWorkspaceModal } from "@/components/dashboard-v2/NewWorkspaceModal";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { DeleteAction } from "@/components/m8/DeleteAction";
import { M } from "@/components/m8/copy";
import { deleteWorkspace, errorKind, getWorkspaces, type ErrorKind, type WsWorkspace } from "@/lib/workspace";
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

export default function WorkspaceListPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const [workspaces, setWorkspaces] = useState<WsWorkspace[] | null>(null);
  const [errKind, setErrKind] = useState<ErrorKind | null>(null);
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
      .then((r) => setWorkspaces(r.workspaces))
      .catch((e) => { if (!handleAuthErr(e)) setErrKind(errorKind(e)); });
  }, [handleAuthErr]);

  useEffect(() => { reload(); }, [reload]);

  return (
    <PageShell>
      <PageHead
        eyebrow={t("v2.eyebrow.workspace")}
        title={t("workspace.title")}
        lead={t("workspace.sub")}
        actions={<button type="button" className="v2-btn" onClick={() => setModalOpen(true)}>{t("workspace.newWs")}</button>}
      />

      {workspaces === null && !errKind && (
        <div role="status" aria-busy="true" className="grid grid-cols-1 gap-4 min-[600px]:grid-cols-2 min-[1025px]:grid-cols-3">
          {Array.from({ length: 3 }, (_, i) => (
            <div key={i} className="v2-card flex flex-col gap-3 p-5">
              <span className="v2-skeleton block h-[11px] w-[40%]" />
              <span className="v2-skeleton block h-[26px] w-[80%]" />
              <span className="v2-skeleton block h-[12px] w-[50%]" />
            </div>
          ))}
          <span className="sr-only">{t("common.loading")}</span>
        </div>
      )}

      {errKind && <ErrorBlock message={t(errKey(errKind))} onRetry={reload} retryLabel={t("v2.retry")} />}

      {workspaces !== null && workspaces.length === 0 && (
        <div className="v2-empty flex flex-col items-start gap-3 p-6">
          <V2Icon name="book" size={28} strokeWidth={1.5} className="text-[var(--accent)]" />
          <p className="max-w-[520px] text-[16px] text-[var(--ink-2)]">{t("workspace.emptyWs")}</p>
          <button type="button" className="v2-btn" onClick={() => setModalOpen(true)}>{t("workspace.newWs")}</button>
        </div>
      )}

      {workspaces !== null && workspaces.length > 0 && (
        <ul className="grid grid-cols-1 gap-4 min-[600px]:grid-cols-2 min-[1025px]:grid-cols-3">
          {workspaces.map((w) => (
            <li key={w.id} className="v2-card relative flex min-h-[132px] flex-col">
              <Link
                href={`/workspace/${w.id}`}
                className="v2-focus flex flex-1 flex-col gap-1.5 rounded-[var(--radius-md)] p-5 pr-14"
              >
                <span className="v2-eyebrow">{wsTypeLabel(w.type)}</span>
                <span className="font-[family-name:var(--font-serif-v2)] text-[22px] leading-tight text-[var(--ink)] [overflow-wrap:anywhere]">{w.name}</span>
                <span className="v2-meta mt-auto pt-2">{fmt(t("workspace.projectCount"), { n: w.project_count })}</span>
              </Link>
              <div className="absolute right-2 top-2">
                <DeleteAction
                  lang={lang} label={`${lang === "en" ? M.wsDel[0] : M.wsDel[1]}: ${w.name}`}
                  title={M.delWsT} body={M.delWsB} expected={w.name}
                  run={() => deleteWorkspace(w.id)} onDone={reload} onAuthError={handleAuthErr}
                />
              </div>
            </li>
          ))}
        </ul>
      )}

      <NewWorkspaceModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={(ws) => { reload(); router.push(`/workspace/${ws.id}`); }}
        lang={v2Lang}
      />
    </PageShell>
  );
}
