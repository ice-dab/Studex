"use client";
// RUN_ID=s1b-20261207-owl
// S1b #1: panel riset project di bawah ChatPane — PRISMA (PrismaFlow), sitasi
// per tahun (CitationChart), daftar paper (CredibilityBadge reuse dari
// /research/[id] + gaya daftar SourcesDialog: kartu ringkas). State jujur:
// loading/empty/error terpisah; angka hanya dari data server (sources.prisma),
// tidak pernah dipalsukan.
import { useLang } from "@/i18n";
import { PrismaFlow } from "@/components/PrismaFlow";
import { CitationChart } from "@/components/CitationChart";
import { CredibilityBadge } from "@/components/SemanticBadge";
import { VenueBadge } from "./VenueBadge";
import { V2Icon } from "@/components/dashboard-v2/icons";
import type { SourcesState } from "@/lib/sourcesAdapter";
import { C, tr } from "./copy";
import { S } from "./sourcesCopy";
import { GuidedResearchForm } from "./GuidedResearchForm";

function PaperRow({ p, lang }: { p: NonNullable<SourcesState["papers"]>[number]; lang: "en" | "ms" }) {
  const t = (pair: Parameters<typeof tr>[1]) => tr(lang, pair);
  const authors = Array.isArray(p.authors) ? p.authors : (p.authors ?? "").split(/[,;]\s*/).filter(Boolean);
  const href = p.doi ? `https://doi.org/${p.doi}` : p.source_url;
  return (
    <li className="flex flex-col gap-2 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-4">
      <p className="text-[16px] font-medium text-[var(--ink)] [overflow-wrap:anywhere]">
        {href ? (
          <a href={href} target="_blank" rel="noreferrer" className="hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]">
            {p.title}
          </a>
        ) : (
          p.title
        )}
      </p>
      <p className="text-[14px] text-[var(--muted)]">
        {authors.slice(0, 3).join(", ")}
        {authors.length > 3 ? " et al." : ""}
        {p.year != null ? ` · ${p.year}` : ""}
        {p.venue ? ` · ${p.venue}` : ""}
      </p>
      <div className="flex flex-wrap gap-2">
        {/* S1b #1: CredibilityBadge reuse (kontrak SourcesPaper: credibility int). */}
        <CredibilityBadge score={p.credibility ?? null} />
        {p.tier && (
          <span className="v2-badge v2-badge-idle">
            {p.tier}
          </span>
        )}
        <span className="v2-badge v2-badge-idle">
          {t(C.citations)}: {p.citation_count ?? 0}
        </span>
        {/* s2ui7 (RUN_ID=s2ui7-20261207-owl): indikator indexing venue,
            varian netral agar berbeda visual dari tier credibility di atas. */}
        <VenueBadge p={p} />
      </div>
    </li>
  );
}

export function ProjectResearchPanel({
  sources,
  wid,
  pid,
  formOpen,
  onToggleForm,
  onCloseForm,
  onRunDone,
  runNotice,
}: {
  sources: SourcesState;
  wid: string;
  pid: string;
  formOpen: boolean;
  onToggleForm: () => void;
  onCloseForm: () => void;
  onRunDone: (count: number) => void;
  runNotice: { count: number } | null;
}) {
  const { lang } = useLang();
  const t = (pair: Parameters<typeof tr>[1]) => tr(lang, pair);
  const { papers, error, prisma, citationStats, reload } = sources;
  const hasCitations = Object.keys(citationStats).length > 0;

  return (
    <section
      aria-labelledby="research-panel-title"
      data-testid="project-research-panel"
      className="flex w-full flex-col gap-6 border-t border-[var(--line)] px-4 py-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2
          id="research-panel-title"
          className="font-[family-name:var(--font-serif-v2)] text-[22px] font-normal text-[var(--ink)]"
        >
          {t(C.researchPanelTitle)}
        </h2>
        <button
          type="button"
          onClick={onToggleForm}
          aria-expanded={formOpen}
          data-testid="research-open-form"
          className="v2-btn-secondary inline-flex min-h-[44px] items-center gap-2"
        >
          <V2Icon name="plus" size={16} strokeWidth={1.8} />
          {t(C.researchNew)}
        </button>
      </div>

      {runNotice && (
        <p role="status" data-testid="research-saved-notice" className="v2-ok px-3 py-2 text-[14px]">
          {runNotice.count} {t(C.researchSaved)}
        </p>
      )}

      {formOpen && (
        <GuidedResearchForm
          wid={wid}
          pid={pid}
          onClose={onCloseForm}
          onDone={(r) => {
            reload();
            onRunDone(r.count);
          }}
        />
      )}

      {error ? (
        <div role="alert" className="v2-error flex flex-col gap-2 px-3 py-3 text-[16px]">
          {t(C.researchError)}
          <button type="button" onClick={reload} className="v2-btn-secondary w-fit">
            {t(S.retry)}
          </button>
        </div>
      ) : papers === null ? (
        <p role="status" aria-busy="true" className="flex items-center gap-3 px-1 py-2 text-[16px] text-[var(--muted)]">
          <span className="v2-skeleton block h-5 w-[60%]" />
          <span className="sr-only">{t(C.researchLoading)}</span>
        </p>
      ) : (
        <>
          {prisma && prisma.length > 0 && (
            <section aria-label={t(S.prisma)} className="flex flex-col gap-2">
              <h3 className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">
                {t(S.prisma)}
              </h3>
              <PrismaFlow stages={prisma} />
            </section>
          )}

          {hasCitations && (
            <section aria-label={t(C.citations)} className="flex flex-col gap-2">
              <h3 className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">
                {t(C.citations)}
              </h3>
              <CitationChart stats={citationStats} />
            </section>
          )}

          {papers.length === 0 ? (
            <div className="v2-empty flex flex-col items-center gap-2 px-4 py-6 text-center">
              <V2Icon name="search" size={28} strokeWidth={1.5} className="text-[var(--accent)]" />
              <p className="text-[16px] font-medium text-[var(--ink)]">{t(C.researchEmpty)}</p>
            </div>
          ) : (
            <section aria-label={t(C.researchPapers)} className="flex flex-col gap-2">
              <h3 className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">
                {t(C.researchPapers)} ({papers.length})
              </h3>
              <ul className="flex flex-col gap-3" data-testid="research-papers">
                {papers.map((p) => (
                  <PaperRow key={p.id} p={p} lang={lang} />
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </section>
  );
}
