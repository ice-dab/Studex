"use client";

import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, getDraft, getTopic } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { DraftEditor } from "@/components/DraftEditor";
import type { Draft, TopicJournal } from "@/lib/types";

export default function DraftByIdPage() {
  const { t } = useLang();
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const draftId = Array.isArray(params?.id) ? params.id[0] : params?.id ?? "";

  const [draft, setDraft] = useState<Draft | null>(null);
  const [journals, setJournals] = useState<TopicJournal[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await getDraft(draftId);
      setDraft(d);
      const topic = await getTopic(d.topic_id);
      setJournals(topic.journals);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setError(t("draft.errGeneric"));
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [draftId]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) {
    return (
      <AppShell>
        <p role="status" className="text-sm text-ink/70">
          {t("common.loading")}
        </p>
      </AppShell>
    );
  }

  if (error || !draft) {
    return (
      <AppShell>
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
          {error}
        </p>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <h1 className="font-serif text-2xl font-bold">{t("draft.title")}</h1>
        <DraftEditor draft={draft} journals={journals} />
      </div>
    </AppShell>
  );
}
