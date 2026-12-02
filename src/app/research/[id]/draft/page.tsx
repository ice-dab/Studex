"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { useT } from "@/i18n/w12b";
import { ApiError, getDraft, getTopic, postDraft } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { DraftEditor } from "@/components/DraftEditor";
import type { Draft, TopicJournal } from "@/lib/types";

export default function TopicDraftPage() {
  const { t } = useLang();
  const x = useT().t;
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const id = Array.isArray(params?.id) ? params.id[0] : params?.id ?? "";

  const [draft, setDraft] = useState<Draft | null>(null);
  const [journals, setJournals] = useState<TopicJournal[]>([]);
  const [topicTitle, setTopicTitle] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const topic = await getTopic(id);
      setJournals(topic.journals);
      setTopicTitle(topic.topic.title || topic.topic.derived_query);
      if (topic.draft_id) {
        const d = await getDraft(topic.draft_id);
        setDraft(d);
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setError(t("topic.notFound"));
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const generate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const d = await postDraft(id, "ieee");
      setDraft(d);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      if (e instanceof ApiError && e.status === 409) setError(t("draft.errExists"));
      else if (e instanceof ApiError && e.status === 400) setError(t("draft.errNotRun"));
      else setError(t("draft.errGeneric"));
    } finally {
      setGenerating(false);
    }
  };

  return (
    <PageShell>
      <PageHead
        eyebrow={x("eyebrow.draft")}
        title={t("draft.title")}
        lead={topicTitle || undefined}
        actions={
          !loading && !draft && !error ? (
            <button onClick={generate} disabled={generating} className="v2-btn">
              {generating ? t("draft.generating") : t("draft.generate")}
            </button>
          ) : undefined
        }
      />
      {loading && <SkeletonRows n={4} label={t("common.loading")} />}
      {!loading && error && (
        <div className="flex flex-col gap-3">
          <ErrorBlock message={error} onRetry={load} retryLabel={x("retry")} />
          <Link href={`/research/${id}`} className="v2-backlink">
            ← {t("paper.back")}
          </Link>
        </div>
      )}
      {!loading && generating && (
        <div role="status" aria-busy="true" className="v2-card flex flex-col gap-3 p-5">
          <span className="v2-skeleton block h-[22px] w-[50%]" />
          <span className="v2-skeleton block h-[11px] w-[80%]" />
          <p className="v2-body">{t("draft.generating")}</p>
        </div>
      )}
      {!loading && draft && <DraftEditor draft={draft} journals={journals} />}
      {!loading && !draft && !generating && !error && (
        <div className="v2-empty p-6">
          <p className="v2-body">{t("topic.generateDraft")}</p>
        </div>
      )}
    </PageShell>
  );
}
