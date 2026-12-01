"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, getDraft, getTopic, patchDraft, postDraft } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { DraftEditor } from "@/components/DraftEditor";
import type { Draft, TopicJournal } from "@/lib/types";

export default function TopicDraftPage() {
  const { t } = useLang();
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

  if (loading) {
    return (
      <AppShell>
        <p role="status" className="text-sm text-ink/70">
          {t("common.loading")}
        </p>
      </AppShell>
    );
  }

  if (error) {
    return (
      <AppShell>
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
          {error}
        </p>
        <Link href={`/research/${id}`} className="btn-secondary mt-4 w-fit">
          {t("paper.back")}
        </Link>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <h1 className="font-serif text-2xl font-bold">{t("draft.title")}</h1>
            <p className="mt-1 text-sm text-ink/70">{topicTitle}</p>
          </div>
          {!draft && (
            <button onClick={generate} disabled={generating} className="btn-primary">
              {generating ? t("draft.generating") : t("draft.generate")}
            </button>
          )}
        </div>

        {generating && (
          <div role="status" className="card p-4">
            <p className="text-sm text-ink/70">{t("draft.generating")}</p>
          </div>
        )}

        {draft ? (
          <DraftEditor draft={draft} journals={journals} />
        ) : (
          !generating && (
            <div className="card p-6">
              <p className="text-sm text-ink/70">{t("topic.generateDraft")}</p>
            </div>
          )
        )}
      </div>
    </AppShell>
  );
}
