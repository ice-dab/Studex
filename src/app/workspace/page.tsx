"use client";

// RUN_ID=wl-20261206-owl
// (sir 2026-12-06, menggantikan perilaku fixer 7e8b155c): /workspace = GRID
// daftar semua workspace (bukan auto-redirect ke workspace pertama).
// - kartu klik -> /workspace/{id} (chat General).
// - 0 workspace -> empty-state ajakan buat + modal tetap jalan.
// - styling kartu reuse grid §5.5 "Your workspaces" (Sections.tsx).
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import { NewWorkspaceModal } from "@/components/dashboard-v2/NewWorkspaceModal";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { getWorkspaces, errorKind, type ErrorKind, type WsWorkspace } from "@/lib/workspace";
import { COPY, pick, type Lang } from "@/components/dashboard-v2/i18n";
import { relDate } from "@/components/dashboard-v2/shared";
import { wsTypeLabel } from "@/components/dashboard-v2/wsTypeLabel";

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
  const [state, setState] = useState<"loading" | "empty" | "ok" | ErrorKind>("loading");
  const [items, setItems] = useState<WsWorkspace[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const v2Lang: Lang = lang === "ms" ? "bm" : "en";

  const reload = useCallback(() => {
    setState("loading");
    getWorkspaces()
      .then((r) => {
        setItems(r.workspaces);
        setState(r.workspaces.length > 0 ? "ok" : "empty");
      })
      .catch((e: unknown) => {
        if (e instanceof ApiError && e.status === 401) { clearSession(); router.replace("/login"); return; }
        setState(errorKind(e));
      });
  }, [router]);

  useEffect(() => { reload(); }, [reload]);

  return (
    <PageShell>
      <PageHead
        eyebrow={t("v2.eyebrow.workspace")}
        title={t("workspace.title")}
        lead={t("workspace.sub")}
        actions={<button type="button" className="v2-btn" onClick={() => setModalOpen(true)}>{t("workspace.newWs")}</button>}
      />
      <div className="mt-6">
        {state === "loading" && (
          <div role="status" aria-busy="true" className="grid grid-cols-1 gap-4 min-[600px]:grid-cols-2 min-[1025px]:grid-cols-3">
            {Array.from({ length: 3 }, (_, i) => (
              <div key={i} className="flex flex-col gap-3.5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] p-5">
                <span className="v2-skeleton block h-[11px] w-[72px]" />
                <span className="v2-skeleton block h-[26px] w-[80%]" />
                <span className="v2-skeleton mt-auto block h-[12px] w-[60%]" />
              </div>
            ))}
            <span className="sr-only">{t("common.loading")}</span>
          </div>
        )}
        {state === "empty" && (
          <div className="v2-empty flex flex-col items-start gap-3 p-6">
            <V2Icon name="book" size={28} strokeWidth={1.5} className="text-[var(--accent)]" />
            <p className="max-w-[520px] text-[16px] text-[var(--ink-2)]">{t("workspace.emptyWs")}</p>
            <button type="button" className="v2-btn" onClick={() => setModalOpen(true)}>{t("workspace.newWs")}</button>
          </div>
        )}
        {state !== "loading" && state !== "empty" && state !== "ok" && (
          <ErrorBlock message={t(errKey(state))} onRetry={reload} retryLabel={t("v2.retry")} />
        )}
        {state === "ok" && items.length > 0 && (
          <ul className="grid grid-cols-1 gap-4 min-[600px]:grid-cols-2 min-[1025px]:grid-cols-3">
            {items.map((w) => (
              <li key={w.id}>
                <Link
                  href={`/workspace/${w.id}`}
                  className="flex h-full min-h-[120px] flex-col gap-3.5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] p-5 text-inherit no-underline transition-colors duration-[120ms] hover:border-[#1A1A18] focus-visible:w9-focus"
                >
                  <span className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#5C5B53]">{wsTypeLabel(w.type, v2Lang) ?? "Workspace"}</span>
                  <span className="font-serif text-[22px] leading-[1.2] text-[#1A1A18]">{w.name}</span>
                  <span className="mt-auto font-mono text-[12px] text-[#5C5B53]">
                    {pick(v2Lang, COPY.ws.meta).replace("{n}", String(w.project_count)).replace("{date}", relDate(w.updated_at, v2Lang))}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
      <NewWorkspaceModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={(ws) => { router.replace(`/workspace/${ws.id}`); }}
        lang={v2Lang}
      />
    </PageShell>
  );
}
