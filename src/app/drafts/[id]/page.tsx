"use client";

import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { useT } from "@/i18n/w12b";
import { ApiError, getDraft, getTopic } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { DraftEditor } from "@/components/DraftEditor";
import type { Draft, TopicJournal } from "@/lib/types";

export default function DraftByIdPage() {
  const { t } = useLang();
  const x = useT().t;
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

  return (
    <PageShell>
      <PageHead eyebrow={x("eyebrow.draft")} title={t("draft.title")} />
      {loading && <SkeletonRows n={4} label={t("common.loading")} />}
      {!loading && (error || !draft) && <ErrorBlock message={error ?? t("draft.errGeneric")} onRetry={load} retryLabel={x("retry")} />}
      {!loading && !error && draft && <DraftEditor draft={draft} journals={journals} />}
    </PageShell>
  );
}
