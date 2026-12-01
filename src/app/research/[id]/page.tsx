"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, getSummary, getTopic } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { JournalBadge } from "@/components/JournalBadge";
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
      <AppShell>
        <p role="status" className="text-sm text-ink/70">
          {t("topic.loadingTopic")}
        </p>
      </AppShell>
    );
  }

  if (error || !topic) {
    return (
      <AppShell>
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
          {error}
        </p>
        <Link href="/history" className="btn-secondary mt-4 w-fit">
          {t("hist.title")}
        </Link>
      </AppShell>
    );
  }

  const hasRun = topic.prisma.length > 0;
  const included = [...topic.journals.filter((j) => j.prisma_stage === "included")].sort(
    (a, b) => (b.credibility_rubric?.score ?? 0) - (a.credibility_rubric?.score ?? 0),
  );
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
              className="mx-0.5 rounded bg-teal-soft px-1 font-medium text-teal-hover hover:underline"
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

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <h1 className="font-serif text-2xl font-bold">{topic.topic.title || topic.topic.derived_query}</h1>
            <p className="mt-1 text-sm text-ink/70">
              {t("hist.purpose")}:{" "}
              {topic.topic.purpose
                ? PURPOSE_LABEL[topic.topic.purpose]?.[lang] ?? topic.topic.purpose
                : "—"}{" "}
              · {t("dash.status")}: <StatusPill status={topic.topic.status} />
            </p>
          </div>
          <div className="flex gap-2">
            {topic.draft_id ? (
              <Link href={`/drafts/${topic.draft_id}`} className="btn-primary">
                {t("topic.draft")}
              </Link>
            ) : (
              hasRun && (
                <Link href={`/research/${id}/draft`} className="btn-primary">
                  {t("topic.generateDraft")}
                </Link>
              )
            )}
          </div>
        </div>

        {!hasRun && (
          <div className="card flex flex-col gap-3 p-6">
            <p className="text-sm text-ink/70">{t("res.runningHint")}</p>
            <RunResearchInline
              topicId={id}
              onDone={() => setReloadKey((k) => k + 1)}
            />
          </div>
        )}

        {hasRun && (
          <>
            <section aria-labelledby="prisma-heading" className="flex flex-col gap-2">
              <h2 id="prisma-heading" className="font-semibold">
                {t("topic.prisma")}
              </h2>
              <PrismaFlow stages={stages} />
            </section>

            {topic.citation_stats && Object.keys(topic.citation_stats).length > 0 && (
              <section aria-labelledby="chart-heading" className="flex flex-col gap-2">
                <h2 id="chart-heading" className="font-semibold">
                  {t("topic.citations")}
                </h2>
                <CitationChart stats={topic.citation_stats} />
              </section>
            )}

            <section aria-labelledby="summary-heading" className="flex flex-col gap-2">
              <h2 id="summary-heading" className="font-semibold">
                {t("topic.summary")}
              </h2>
              {summary ? (
                <div className="card p-4 text-sm leading-relaxed">{renderSummary(summary)}</div>
              ) : (
                <p className="card p-4 text-sm text-ink/70">{t("topic.summaryPending")}</p>
              )}
            </section>

            <section aria-labelledby="included-heading" className="flex flex-col gap-2">
              <h2 id="included-heading" className="font-semibold">
                {t("topic.included")}{" "}
                <span className="text-sm font-normal text-ink/70">({t("topic.ranked")})</span>
              </h2>
              {included.length === 0 ? (
                <p className="card p-4 text-sm text-ink/70">{t("topic.noIncluded")}</p>
              ) : (
                <ol className="flex flex-col gap-2">
                  {included.map((j) => (
                    <li key={j.id} id={`journal-${j.id}`} className="card flex flex-col gap-2 p-4">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <h3 className="font-serif text-base font-semibold">
                          {j.source_url ? (
                            <a href={j.source_url} target="_blank" rel="noopener noreferrer" className="hover:underline">
                              {j.title}
                            </a>
                          ) : (
                            j.title
                          )}
                        </h3>
                        <JournalBadge journal={j} />
                      </div>
                      <p className="text-sm text-ink/70">
                        {j.authors.slice(0, 4).join(", ")}
                        {j.authors.length > 4 ? " et al." : ""} · {j.year ?? "—"} ·{" "}
                        {j.citation_count} {t("paper.citations")}
                      </p>
                    </li>
                  ))}
                </ol>
              )}
            </section>

            <section aria-labelledby="papers-heading" className="flex flex-col gap-2">
              <h2 id="papers-heading" className="font-semibold">
                {t("topic.papers")}
              </h2>
              <details className="card p-4">
                <summary className="cursor-pointer text-sm font-medium text-teal-hover">
                  {fmt(t("topic.papersListed"), { n: topic.journals.length })}
                </summary>
                <ol className="mt-4 flex flex-col gap-3">
                  {topic.journals.map((j) => (
                    <li key={j.id} className="flex flex-col gap-1 border-t border-ink/10 pt-3 first:border-0 first:pt-0">
                      <span className="font-serif text-sm font-semibold text-ink">{j.title}</span>
                      <span className="flex flex-wrap items-center gap-2 text-xs text-ink/70">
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
    </AppShell>
  );
}
