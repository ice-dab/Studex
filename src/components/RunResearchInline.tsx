"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useLang } from "@/i18n";
import { postResearchRun, ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";

export function RunResearchInline({ topicId, onDone }: { topicId: string; onDone: (ok: boolean) => void }) {
  const { t } = useLang();
  const router = useRouter();
  const [busy, setBusy] = useState(false);

  const run = async () => {
    setBusy(true);
    try {
      await postResearchRun(topicId);
      onDone(true);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      onDone(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <button onClick={run} disabled={busy} aria-busy={busy} className="v2-btn w-fit">
      {busy ? t("res.running") : t("res.start")}
    </button>
  );
}
