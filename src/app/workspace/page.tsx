"use client";

// RUN_ID=7e8b155c-9c27-403a-aa4e-55ad1c7b8233
// FIXER (sir): /workspace = LANDING Research Assistant (chat General), bukan grid
// daftar. Perilaku: muat daftar workspace -> pindah (client nav, TETAP dalam
// layout workspace/ProjectShell) ke /workspace/{id pertama}. Bila 0 workspace
// -> empty-state ajakan buat workspace (tetap dalam shell + modal).
// Grid daftar lama tetap bisa diakses dari dashboard (Your workspaces).
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import { NewWorkspaceModal } from "@/components/dashboard-v2/NewWorkspaceModal";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { getWorkspaces, errorKind, type ErrorKind } from "@/lib/workspace";
import type { Lang } from "@/components/dashboard-v2/i18n";

function errKey(kind: ErrorKind): string {
  switch (kind) {
    case "not_found": return "workspace.errNotFound";
    case "forbidden": return "workspace.errForbidden";
    case "offline": return "workspace.errOffline";
    default: return "workspace.errServer";
  }
}

export default function WorkspaceLandingPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const [state, setState] = useState<"loading" | "empty" | ErrorKind>("loading");
  const [modalOpen, setModalOpen] = useState(false);
  const v2Lang: Lang = lang === "ms" ? "bm" : "en";

  const reload = useCallback(() => {
    setState("loading");
    getWorkspaces()
      .then((r) => {
        if (r.workspaces.length > 0) {
          router.replace(`/workspace/${r.workspaces[0]!.id}`);
        } else {
          setState("empty");
        }
      })
      .catch((e: unknown) => {
        if (e instanceof ApiError && e.status === 401) { clearSession(); router.replace("/login"); return; }
        setState(errorKind(e));
      });
  }, [router]);

  useEffect(() => { reload(); }, [reload]);

  if (state === "loading") {
    return (
      <PageShell>
        <PageHead eyebrow={t("v2.eyebrow.workspace")} title={t("workspace.title")} lead={t("workspace.sub")} />
        <div role="status" aria-busy="true" className="flex flex-col gap-3">
          <span className="v2-skeleton block h-[26px] w-[40%] max-w-[420px]" />
          <span className="v2-skeleton block h-[160px] w-full" />
          <span className="sr-only">{t("common.loading")}</span>
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell>
      <PageHead
        eyebrow={t("v2.eyebrow.workspace")}
        title={t("workspace.title")}
        lead={t("workspace.sub")}
        actions={<button type="button" className="v2-btn" onClick={() => setModalOpen(true)}>{t("workspace.newWs")}</button>}
      />
      {state === "empty" ? (
        <div className="v2-empty flex flex-col items-start gap-3 p-6">
          <V2Icon name="book" size={28} strokeWidth={1.5} className="text-[var(--accent)]" />
          <p className="max-w-[520px] text-[16px] text-[var(--ink-2)]">{t("workspace.emptyWs")}</p>
          <button type="button" className="v2-btn" onClick={() => setModalOpen(true)}>{t("workspace.newWs")}</button>
        </div>
      ) : (
        <ErrorBlock message={t(errKey(state))} onRetry={reload} retryLabel={t("v2.retry")} />
      )}
      <NewWorkspaceModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={(ws) => { router.replace(`/workspace/${ws.id}`); }}
        lang={v2Lang}
      />
    </PageShell>
  );
}
