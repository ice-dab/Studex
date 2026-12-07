"use client";
// RUN_ID=9589b4c6-60c1-40c2-864c-ef520504cf37
// M8b poin 14-17: pop-up Sources menggantikan kolom Resources permanen.
// Modal (>=640 center) / 390px layar penuh; fokus trap, Esc, overlay tutup,
// target >=44px. Tab Resources (upload/quick/docs, dari ResourcesPanel lama)
// + tab Sources (kartu paper: Relevansi + Kredibilitas terpisah, Summarize
// on-demand, Citation APA/MLA/IEEE/BibTeX, PRISMA).
import { useCallback, useEffect, useRef, useState } from "react";
import { PrismaFlow } from "@/components/PrismaFlow";
import { ThinkingIndicator } from "@/components/ThinkingIndicator";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { ApiError } from "@/lib/api";
import { useProject } from "./ProjectShell";
import { ResourcesPanel } from "./ResourcesPanel";
import { C, tr, type L, type Pair } from "./copy";
import { S } from "./sourcesCopy";
import { formatCitation, sourceScores, serverTierOf, scoreTiers, CITE_STYLES, type CiteStyle } from "./sourcesLogic";
import { RelevanceAskButton, RelevanceResult } from "./RelevanceResult";
import { VenueBadge } from "./VenueBadge";
import { askRelevance, type AskRelevanceInput, type AskRelevanceResponse } from "@/lib/relevanceAdapter";
import type { useUploads } from "./useUploads";
import type { PrismaStage } from "@/lib/types";

type Uploads = ReturnType<typeof useUploads>;
const FOCUS = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";

interface SourcePaper {
  /** ProjectSource.id (kontrak M8b-BE) — kunci aksi */
  id: string;
  title: string;
  authors: string[] | string | null;
  year: number | null;
  venue: string | null;
  doi: string | null;
  source_url: string | null;
  citation_count?: number | null;
  relevance?: number | null;
  /** kontrak BE: credibility = skor int; tier string terpisah (server-side) */
  credibility?: number | null;
  tier?: "High" | "Medium" | "Low" | null;
  citations?: Record<string, string> | null;
  /** M8b R3 B7: bahasa asli + terjemahan server-side. */
  language?: string | null;
  title_translated?: string | null;
  abstract_translated?: string | null;
  /** s2ui7 (RUN_ID=s2ui7-20261207-owl): kontrak terkunci — venue indexing. */
  is_doaj?: boolean;
  venue_h_index?: number | null;
}

export interface SourcesState {
  papers: SourcePaper[] | null;
  error: boolean;
  /** nama sumber yang gagal (fallback degradasi, poin B4f) */
  source_errors: string[];
  prisma: PrismaStage[] | null;
}

export function SourcesDialog({
  open, onClose, uploads, onQuick, sources, onSummarize,
}: {
  open: boolean; onClose: () => void;
  uploads: Uploads;
  onQuick: (p: { text: string; docId?: string }) => void;
  sources: SourcesState;
  onSummarize: (fileId: string) => Promise<{ summary: string; degraded?: boolean } | null>;
}) {
  const { lang, project, workspace, scope, documents, onAuthError } = useProject();
  const t = (p: Pair) => tr(lang, p);
  const [tab, setTab] = useState<"res" | "src">("res");
  const ref = useRef<HTMLDivElement>(null);
  const openerRef = useRef<HTMLElement | null>(null);
  // M8b R3 poin 21: topik konteks = nama project (scope project) / workspace
  // (scope workspace) + judul dokumen teratas. Fallback: judul paper sendiri.
  const topic = [
    scope === "project" ? project?.name : workspace?.name,
    (documents ?? []).slice(0, 2).map((d) => d.name).join(", "),
  ].filter(Boolean).join(" · ") || "";
  // Handler: POST /ask-relevance (kontrak R3); 401 -> onAuthError; mock bila
  // endpoint belum terpasang (adapter memberi label jelas, bukan hasil palsu).
  const onAskRelevance = useCallback(
    async (inp: AskRelevanceInput) => {
      try {
        return await askRelevance({ ...inp, topic: inp.topic || topic }, onAuthError);
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null;
        return null; // error state di tombol (retry)
      }
    },
    [topic, onAuthError],
  );

  // Fokus awal + kembalikan fokus ke pembuka saat tutup; trap Tab; Esc.
  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement as HTMLElement | null;
    const first = ref.current?.querySelector<HTMLElement>("button, select, input, [href], textarea");
    first?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.stopPropagation(); onClose(); return; }
      if (e.key !== "Tab") return;
      const root = ref.current;
      if (!root) return;
      const els = Array.from(root.querySelectorAll<HTMLElement>("button:not([disabled]), select, input, [href], textarea"))
        .filter((el) => el.offsetParent !== null);
      if (els.length === 0) return;
      const firstEl = els[0], lastEl = els[els.length - 1];
      if (e.shiftKey && document.activeElement === firstEl) { e.preventDefault(); lastEl.focus(); }
      else if (!e.shiftKey && document.activeElement === lastEl) { e.preventDefault(); firstEl.focus(); }
    };
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("keydown", onKey, true);
      openerRef.current?.focus?.();
    };
  }, [open, onClose]);

  const quick = useCallback((p: { text: string; docId?: string }) => {
    onClose();
    onQuick(p);
  }, [onClose, onQuick]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[70] flex items-end justify-center min-[640px]:items-center" role="presentation">
      <div className="absolute inset-0 bg-[var(--ink)]/40 transition-opacity duration-200 motion-reduce:transition-none" onClick={onClose} aria-hidden="true" />
      <div
        ref={ref}
        role="dialog" aria-modal="true" aria-label={t(S.dialogTitle)}
        data-testid="sources-dialog"
        className="relative flex h-[92vh] w-full flex-col overflow-hidden rounded-t-[var(--radius-md)] border border-[var(--line)] bg-[var(--bg)] shadow-[0_18px_60px_rgba(26,26,24,0.25)] min-[640px]:h-[min(84vh,760px)] min-[640px]:w-[min(720px,calc(100vw-48px))] min-[640px]:rounded-[var(--radius-md)]"
      >
        <header className="flex items-center gap-1 border-b border-[var(--line)] px-3 pt-3">
          <h2 className="min-w-0 flex-1 truncate font-[family-name:var(--font-serif-v2)] text-[22px] font-normal leading-tight px-2 pb-2 text-[var(--ink)]">{t(S.dialogTitle)}</h2>
          <button type="button" onClick={onClose} aria-label={t(C.closePanel)} className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-sm)] text-[var(--ink)] hover:bg-[var(--hover)] ${FOCUS}`}>
            <V2Icon name="x" size={18} strokeWidth={1.8} />
          </button>
          <div role="tablist" aria-label={t(S.dialogTitle)} className="flex w-full gap-1 pb-1">
            {([["res", S.tabDocs], ["src", S.tabSources]] as ["res" | "src", Pair][]).map(([k, label]) => (
              <button
                key={k} role="tab" id={`src-tab-${k}`} aria-selected={tab === k} aria-controls={`src-panel-${k}`} tabIndex={tab === k ? 0 : -1}
                onClick={() => setTab(k)}
                onKeyDown={(e) => { if (e.key === "ArrowRight" || e.key === "ArrowLeft") setTab(tab === "res" ? "src" : "res"); }}
                className={`min-h-[44px] flex-1 border-b-2 px-2 text-[16px] ${tab === k ? "border-[var(--accent)] font-medium text-[var(--ink)]" : "border-transparent text-[var(--muted)] hover:text-[var(--ink)]"} ${FOCUS}`}
              >{t(label)}</button>
            ))}
          </div>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto">
          {tab === "res" ? (
            <div role="tabpanel" id="src-panel-res" aria-labelledby="src-tab-res">
              <ResourcesPanel inDialog uploads={uploads} onClose={onClose} onQuick={quick} />
            </div>
          ) : (
            <div role="tabpanel" id="src-panel-src" aria-labelledby="src-tab-src" className="flex flex-col gap-6 p-4">
              <SourcesTab sources={sources} onSummarize={onSummarize} onAskRelevance={onAskRelevance} topic={topic} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function TierPill({ label, value, tier }: { label: string; value: number | null; tier: "High" | "Medium" | "Low" }) {
  const cls = tier === "High" ? "v2-badge-ok" : tier === "Medium" ? "v2-badge-warn" : "v2-badge-bad";
  return (
    <span className={`v2-badge ${value == null ? "v2-badge-idle" : cls}`}>
      {label}: {value == null ? "-" : value} ({tier})
    </span>
  );
}

function SourcesTab({ sources, onSummarize, onAskRelevance, topic }: {
  sources: SourcesState;
  onSummarize: (fileId: string) => Promise<{ summary: string; degraded?: boolean } | null>;
  onAskRelevance: (inp: AskRelevanceInput) => Promise<AskRelevanceResponse | null>;
  topic: string;
}) {
  const { lang } = useProject();
  const t = (p: Pair) => tr(lang, p);
  const { papers, error, source_errors, prisma } = sources;

  if (error) {
    return (
      <div role="alert" className="v2-error flex flex-col gap-2 px-3 py-3 text-[16px]">
        {t(S.sourcesErr)}
      </div>
    );
  }
  if (papers === null) {
    // M8b-4: skeleton -> ThinkingIndicator.
    return <ThinkingIndicator lang={lang} stage="stSearchSources" dotsLabel={t(S.sourcesLoading)} />;
  }

  return (
    <>
      {source_errors.length > 0 && (
        <div role="status" className="v2-empty flex flex-col gap-1 px-3 py-3 text-[16px]">
          {source_errors.map((src) => (
            <p key={src}>{src} {t(S.sourceUnavailable)}</p>
          ))}
          <p className="text-[14px] text-[var(--muted)]">{t(S.degraded)}</p>
        </div>
      )}
      {papers.length === 0 ? (
        <div className="v2-empty flex flex-col items-center gap-2 px-4 py-6 text-center">
          <V2Icon name="search" size={28} strokeWidth={1.5} className="text-[var(--accent)]" />
          <p className="text-[16px] font-medium text-[var(--ink)]">{t(S.sourcesEmpty)}</p>
        </div>
      ) : (
        <ul className="flex flex-col gap-3" data-testid="sources-list">
          {papers.map((p) => <SourceCard key={p.id} p={p} onSummarize={onSummarize} onAskRelevance={onAskRelevance} topic={topic} />)}
        </ul>
      )}
      {prisma && prisma.length > 0 && (
        <section aria-label={t(S.prisma)} className="flex flex-col gap-2">
          <h3 className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">{t(S.prisma)}</h3>
          <PrismaFlow stages={prisma} />
        </section>
      )}
    </>
  );
}

function SourceCard({ p, onSummarize, onAskRelevance, topic }: {
  p: SourcePaper;
  onSummarize: (fileId: string) => Promise<{ summary: string; degraded?: boolean } | null>;
  onAskRelevance: (inp: AskRelevanceInput) => Promise<AskRelevanceResponse | null>;
  topic: string;
}) {
  const { lang } = useProject();
  const t = (p2: Pair) => tr(lang, p2);
  const [sumState, setSumState] = useState<"idle" | "loading" | "ok" | "error">("idle");
  const [summary, setSummary] = useState<{ text: string; degraded?: boolean } | null>(null);
  const [citeOpen, setCiteOpen] = useState(false);
  const [style, setStyle] = useState<CiteStyle>("apa");
  const [copied, setCopied] = useState<null | boolean>(null);
  // M8b R3 B7: paper non-EN — label bahasa asli + toggle terjemahan judul/abstrak.
  const nonEn = p.language != null && p.language.toLowerCase() !== "en";
  const [showTr, setShowTr] = useState(false);
  const { relevance, credibility } = sourceScores(p);
  const tiers = scoreTiers({ relevance, credibility });
  // M8b-BE: tier kredibilitas dari server (B4d — satu sumber kebenaran);
  // relevansi tetap tier lokal (BE hanya mengirim skor int).
  const credTier = serverTierOf(p.tier, credibility);
  const authors = Array.isArray(p.authors) ? p.authors : (p.authors ?? "").split(/\s*[,;]\s*/).filter(Boolean);
  // Sitasi: pakai format server (kontrak M8b-BE citations{}) bila ada;
  // fallback format lokal dari metadata (BE lama).
  const citeOf = (style: CiteStyle) => p.citations?.[style] ?? formatCitation({ ...p, authors }, style);

  const runSummarize = async () => {
    setSumState("loading");
    const r = await onSummarize(p.id);
    if (!r) { setSumState("error"); return; }
    setSummary({ text: r.summary, degraded: r.degraded });
    setSumState("ok");
  };

  const copy = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch {
      setCopied(false);
    }
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <li className="flex flex-col gap-2 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-4">
      <p className="text-[16px] font-medium text-[var(--ink)] [overflow-wrap:anywhere]">{p.title}</p>
      {nonEn && (
        <div className="flex flex-wrap items-center gap-2" data-testid="orig-lang">
          <span className="v2-badge v2-badge-idle">{t(S.origLang)}: {p.language}</span>
          {(p.title_translated || p.abstract_translated) && (
            <button
              type="button" onClick={() => setShowTr((v) => !v)} aria-expanded={showTr}
              data-testid="lang-translate-toggle"
              className="v2-btn-secondary !min-h-[36px] !px-3 !text-[14px]"
            >{showTr ? t(S.hideTranslation) : t(S.showTranslation)}</button>
          )}
        </div>
      )}
      {nonEn && showTr && (p.title_translated || p.abstract_translated) && (
        <div className="flex flex-col gap-1 rounded-[var(--radius-sm)] border border-[var(--line-soft)] bg-[var(--bg)] p-3" data-testid="lang-translation">
          {p.title_translated && <p className="text-[16px] font-medium text-[var(--ink)] [overflow-wrap:anywhere]">{p.title_translated}</p>}
          {p.abstract_translated && <p className="text-[14px] leading-relaxed text-[var(--ink-2)] [overflow-wrap:anywhere]">{p.abstract_translated}</p>}
        </div>
      )}
      <p className="text-[14px] text-[var(--muted)]">{authors.slice(0, 3).join(", ")}{authors.length > 3 ? " et al." : ""}{p.year != null ? ` · ${p.year}` : ""}</p>
      <div className="flex flex-wrap gap-2" data-testid="source-scores">
        <TierPill label={t(S.relevance)} value={relevance} tier={tiers.relevance} />
        <TierPill label={t(S.credibility)} value={credibility} tier={credTier} />
        {/* s2ui7 (RUN_ID=s2ui7-20261207-owl): indikator indexing venue. */}
        <VenueBadge p={p} />
        <span className="v2-badge v2-badge-idle">{t(S.citations)}: {p.citation_count ?? 0}</span>
      </div>

      <div className="mt-1 flex flex-wrap items-center gap-2">
        <button
          type="button" onClick={() => void runSummarize()} disabled={sumState === "loading"}
          className="v2-btn-secondary"
        >{sumState === "loading" ? t(S.summarizing) : t(S.summarize)}</button>
        <button
          type="button" onClick={() => setCiteOpen((v) => !v)} aria-expanded={citeOpen} aria-controls={`cite-${p.id}`}
          className="v2-btn-secondary"
        >{t(S.citeBtn)}</button>
        {(p.source_url || p.doi) && (
          <a href={p.source_url ?? (p.doi ? `https://doi.org/${p.doi}` : "#")} target="_blank" rel="noreferrer" className="v2-link inline-flex min-h-[44px] items-center !text-[16px]">{t(C.openPaper)}</a>
        )}
      </div>
      {/* M8b R3 poin 21: "Tanya relevansi" per kartu paper (sebelum masuk workspace). */}
      <RelevanceAskButton
        reference={p.title}
        sourceId={p.id}
        topic={topic || p.title}
        lang={lang}
        onAsk={onAskRelevance}
      />

      {sumState === "loading" && (
        // M8b-4: skeleton -> ThinkingIndicator.
        <ThinkingIndicator lang={lang} stage="stSummarizing" dotsLabel={t(S.summarizing)} />
      )}
      {sumState === "error" && (
        <div role="alert" className="v2-error flex flex-col gap-2 px-3 py-2 text-[16px]">
          {t(C.errServer)}
          <button type="button" className="v2-btn-secondary w-fit" onClick={() => void runSummarize()}>{t(S.retry)}</button>
        </div>
      )}
      {sumState === "ok" && summary && (
        <div className="flex flex-col gap-2 rounded-[var(--radius-sm)] border border-[var(--line-soft)] bg-[var(--bg)] p-3">
          <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]">{summary.text}</p>
          {summary.degraded && <p role="status" className="v2-empty px-3 py-2 text-[14px]">{t(S.degraded)}</p>}
        </div>
      )}

      {citeOpen && (
        <div id={`cite-${p.id}`} className="flex flex-col gap-2 rounded-[var(--radius-sm)] border border-[var(--line-soft)] bg-[var(--bg)] p-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="text-[14px] font-medium text-[var(--muted)]">{t(S.citeHeading)}</h4>
            <div className="flex flex-wrap items-center gap-2">
              <label htmlFor={`style-${p.id}`} className="sr-only">{t(S.citeStyle)}</label>
              <select
                id={`style-${p.id}`} value={style} onChange={(e) => { setStyle(e.target.value as CiteStyle); setCopied(null); }}
                className="min-h-[44px] rounded-[var(--radius-sm)] border border-[var(--field-line)] bg-[var(--surface)] px-3 text-[16px] text-[var(--ink)]"
              >
                {CITE_STYLES.map((s) => <option key={s} value={s}>{s.toUpperCase()}</option>)}
              </select>
              <button type="button" onClick={() => void copy(citeOf(style))} className="v2-btn !min-h-[44px]">
                {copied === true ? t(S.copied) : copied === false ? t(S.copyFail) : t(S.copy)}
              </button>
            </div>
          </div>
          <output className="block max-h-[160px] overflow-y-auto whitespace-pre-line break-words rounded-[var(--radius-sm)] bg-[var(--surface)] p-3 text-[14px] leading-relaxed text-[var(--ink)] [overflow-wrap:anywhere]">
            {citeOf(style)}
          </output>
        </div>
      )}
    </li>
  );
}
