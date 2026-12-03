"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, getSummary, getTopic } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { useT } from "@/i18n/w12b";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { ResultsList } from "@/components/ResultsList";
import { PrismaFlow } from "@/components/PrismaFlow";
import { CitationChart } from "@/components/CitationChart";
import { RunResearchInline } from "@/components/RunResearchInline";
import { StatusPill } from "@/components/StatusPill";
import { CredibilityBadge } from "@/components/SemanticBadge";
import { PURPOSE_LABEL } from "@/lib/types";
import type { TopicDetail } from "@/lib/types";

export default function TopicPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const { t: x } = useT();
  const params = useParams<{ id: string }>();
  const id = Array.isArray(params?.id) ? params.id[0] : params?.id ?? "";

  const [topic, setTopic] = useState<TopicDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<string | null>(null);
  const [summaryReason, setSummaryReason] = useState<string | null>(null);
  const [claims, setClaims] = useState<{ marker: string; journal_id: string }[]>([]);
  const [reloadKey, setReloadKey] = useState(0);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    getTopic(id)
      .then((d) => {
        setTopic(d);
        setLoading(false);
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
          return;
        }
        setError(t("topic.notFound"));
        setLoading(false);
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, reloadKey]);

  useEffect(load, [load]);

  useEffect(() => {
    if (!topic) return;
    getSummary(id)
      .then((s) => {
        setSummary(s.summary);
        setSummaryReason(s.reason);
        setClaims(s.claims);
      })
      .catch(() => setSummaryReason("unavailable"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [topic && topic.topic.id]);

  if (loading) {
    return (
      <PageShell>
        <SkeletonRows n={4} label={t("topic.loadingTopic")} />
      </PageShell>
    );
  }

  if (error || !topic) {
    return (
      <PageShell>
        <ErrorBlock message={error ?? t("topic.notFound")} />
        <Link href="/history" className="v2-btn-secondary w-fit">
          {t("hist.title")}
        </Link>
      </PageShell>
    );
  }

  const hasRun = topic.prisma.length > 0;
  const journalById = new Map(topic.journals.map((j) => [j.id, j]));
  const stages = topic.prisma;

  const renderSummary = (text: string) => {
    const parts = text.split(/(\[J\d+\])/g);
    return parts.map((part, i) => {
      const m = part.match(/^\[J(\d+)\]$/);
      if (m) {
        const idx = Number(m[1]) - 1;
        const claim = claims[idx];
        const journal = claim ? journalById.get(claim.journal_id) : null;
        if (journal) {
          return (
            <a
              key={i}
              href={`#journal-${journal.id}`}
              className="v2-link mx-0.5 rounded-[4px] bg-[var(--ok-bg)] px-1"
              title={journal.title}
            >
              {part}
            </a>
          );
        }
      }
      return <span key={i}>{part}</span>;
    });
  };

  const actions = topic.draft_id ? (
    <Link href={`/drafts/${topic.draft_id}`} className="v2-btn">
      {t("topic.draft")}
    </Link>
  ) : (
    hasRun && (
      <Link href={`/research/${id}/draft`} className="v2-btn">
        {t("topic.generateDraft")}
      </Link>
    )
  );

  return (
    <PageShell>
      <div className="flex flex-col gap-8">
        <PageHead
          eyebrow={x("eyebrow.topic")}
          title={topic.topic.title || topic.topic.derived_query}
          actions={actions || undefined}
        />
        <p className="v2-meta -mt-4 flex flex-wrap items-center gap-2">
          {t("hist.purpose")}:{" "}
          {topic.topic.purpose ? PURPOSE_LABEL[topic.topic.purpose]?.[lang] ?? topic.topic.purpose : "—"} ·{" "}
          {t("dash.status")}: <StatusPill status={topic.topic.status} />
        </p>

        {!hasRun && (
          <div className="v2-empty flex flex-col items-start gap-3 p-6">
            <p className="v2-body">{t("res.runningHint")}</p>
            <RunResearchInline
              topicId={id}
              onDone={() => setReloadKey((k) => k + 1)}
            />
          </div>
        )}

        {hasRun && (
          <>
            <section aria-labelledby="prisma-heading" className="flex flex-col gap-3">
              <h2 id="prisma-heading" className="v2-h3">
                {t("topic.prisma")}
              </h2>
              <PrismaFlow stages={stages} />
            </section>

            {topic.citation_stats && Object.keys(topic.citation_stats).length > 0 && (
              <section aria-labelledby="chart-heading" className="flex flex-col gap-3">
                <h2 id="chart-heading" className="v2-h3">
                  {t("topic.citations")}
                </h2>
                <CitationChart stats={topic.citation_stats} />
              </section>
            )}

            <section aria-labelledby="summary-heading" className="flex flex-col gap-3">
              <h2 id="summary-heading" className="v2-h3">
                {t("topic.summary")}
              </h2>
              {summary === null && summaryReason === null ? (
                <div role="status" aria-busy="true" className="v2-card flex flex-col gap-2 p-5">
                  <span className="v2-skeleton block h-[14px] w-[90%]" />
                  <span className="v2-skeleton block h-[14px] w-[75%]" />
                  <span className="sr-only">{t("common.loading")}</span>
                </div>
              ) : summary ? (
                <div className="v2-card p-5 text-[16px] leading-[1.7]">{renderSummary(summary)}</div>
              ) : (
                <p className="v2-empty v2-body p-5">{t("topic.summaryPending")}</p>
              )}
            </section>

            <section aria-labelledby="included-heading" className="flex flex-col gap-3">
              <h2 id="included-heading" className="v2-h3">
                {t("topic.included")}{" "}
                <span className="v2-meta">({t("topic.ranked")})</span>
              </h2>
              {topic.journals.length === 0 ? (
                <p className="v2-empty v2-body p-5">{t("topic.noIncluded")}</p>
              ) : (
                <ResultsList journals={topic.journals} />
              )}
            </section>

            <section aria-labelledby="papers-heading" className="flex flex-col gap-3">
              <h2 id="papers-heading" className="v2-h3">
                {t("topic.papers")}
              </h2>
              <details className="v2-card p-4">
                <summary className="v2-link flex min-h-[44px] cursor-pointer items-center">
                  {fmt(t("topic.papersListed"), { n: topic.journals.length })}
                </summary>
                <ol className="mt-4 flex flex-col gap-3">
                  {topic.journals.map((j) => (
                    <li key={j.id} className="flex flex-col gap-1 border-t border-[var(--line-soft)] pt-3 first:border-0 first:pt-0">
                      <span className="font-[family-name:var(--font-serif-v2)] text-[18px] leading-[1.3]">{j.title}</span>
                      <span className="v2-meta flex flex-wrap items-center gap-2">
                        {j.source} · {j.prisma_stage}
                        <CredibilityBadge
                          score={j.credibility_rubric?.score ?? null}
                          retracted={j.credibility_rubric?.retracted || j.is_retracted}
                        />
                      </span>
                    </li>
                  ))}
                </ol>
              </details>
            </section>
          </>
        )}
      </div>
    </PageShell>
  );
}
