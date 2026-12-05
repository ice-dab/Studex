"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7b: gelembung pesan di thread chat proyek, satu varian per mode.
import { useState } from "react";
import { AdvisorResult } from "@/components/AdvisorPanel";
import { CredibilityBadge } from "@/components/CredibilityBadge";
import type { Paper } from "@/lib/types";
import type { AdvisorResponse, WsAskResponse } from "@/lib/workspace";
import type { AssistAnswer } from "./api";
import type { Mode } from "./logic";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { C, tr, type L, type Pair } from "./copy";
import { S } from "./sourcesCopy";
import { RelevanceResult } from "./RelevanceResult";
import type { AskRelevanceResponse } from "@/lib/relevanceAdapter";
import { ThinkingIndicator } from "@/components/ThinkingIndicator";
import { splitAnswer, type ParsedCitation } from "@/lib/citationParse";

/** M8b R3 B8: kutipan halaman URL ter-ingest (kontrak R3 web_ingest). */
export interface IngestQuote {
  url: string;
  title: string | null;
  quote: string;
}

export type Msg =
  | { id: number; kind: "user"; text: string; mode: Mode }
  | { id: number; kind: "chat"; res: WsAskResponse; ingest?: IngestQuote }
  | { id: number; kind: "chatreading" }
  | { id: number; kind: "relevance"; res: AskRelevanceResponse; reference: string }
  | { id: number; kind: "assist"; res: AssistAnswer; doc: string }
  | { id: number; kind: "lit"; query: string; papers: Paper[]; source_errors?: { source: string; reason: string }[] }
  | { id: number; kind: "adv"; res: AdvisorResponse; doc: string }
  | { id: number; kind: "history"; q: string; a: string }
  | { id: number; kind: "error"; text: string };

export const MODE_LABEL: Record<Mode, Pair> = { chat: C.modeChat, literature: C.modeLit, assistant: C.modeAsst, advisor: C.modeAdv };
export const MODE_HINT: Record<Mode, Pair> = { chat: C.modeChatHint, literature: C.modeLitHint, assistant: C.modeAsstHint, advisor: C.modeAdvHint };

const CARD = "flex flex-col gap-3 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-4";
const CITE = "flex min-h-[44px] w-full flex-col items-start rounded-[var(--radius-sm)] border border-[var(--line)] px-3 py-2 text-left hover:border-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]";
const USER = "max-w-[85%] whitespace-pre-line rounded-[var(--radius-md)] bg-[var(--accent)] px-4 py-3 text-[16px] text-white [overflow-wrap:anywhere]";

export type SaveState = "saving" | "saved" | "error";

/** M8b-4: panel kartu citation hasil splitAnswer (judul/page/snippet).
 *  data-testid=citation-panel untuk e2e m8b4. */
export function ParsedCitations({ cites, lang, t }: { cites: ParsedCitation[]; lang: L; t: (p: Pair) => string }) {
  const [openCite, setOpenCite] = useState<number | null>(null);
  if (cites.length === 0) return null;
  return (
    <div data-testid="citation-panel" className="flex flex-col gap-2 border-t border-[var(--line-soft)] pt-3">
      <p className="text-[14px] font-medium text-[var(--muted)]">{t(S.citations)}</p>
      <ul className="flex flex-col gap-2">
        {cites.map((c, i) => (
          <li key={i}>
            <button
              type="button" aria-expanded={openCite === i} data-testid="citation-card"
              onClick={() => setOpenCite((o) => (o === i ? null : i))} className={CITE}
            >
              <span className="text-[16px] font-medium text-[var(--accent)]">
                [{i + 1}] {c.title ?? "-"}{c.page !== null ? ` · ${t(C.page)} ${c.page}` : ""}
              </span>
              <span className={`text-[16px] text-[var(--ink-2)] ${openCite === i ? "" : "line-clamp-1"}`}>{c.snippet}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function Bubble({ m, lang, saved, onSave, onOpenSources }: { m: Msg; lang: L; saved: Record<string, SaveState>; onSave: (p: Paper) => void; onOpenSources?: () => void }) {
  const t = (p: Pair) => tr(lang, p);
  const [openCite, setOpenCite] = useState<number | null>(null);

  if (m.kind === "user") {
    return (
      <div className="flex flex-col items-end gap-1">
        <span className="text-[14px] text-[var(--muted)]">{t(C.you)} · {t(MODE_LABEL[m.mode])}</span>
        <p className={USER}>{m.text}</p>
      </div>
    );
  }
  if (m.kind === "error") return <p role="alert" className="v2-error px-4 py-3 text-[16px]">{m.text}</p>;

  // M8b R3 B8: indikator "membaca halaman…" saat chat mengandung URL.
  // M8b-4: ThinkingIndicator (data-testid=reading-page dipertahankan untuk m8b-r3-e2e).
  if (m.kind === "chatreading") {
    return (
      <div data-testid="reading-page">
        <ThinkingIndicator lang={lang} stage="stReadingPage" dotsLabel={t(S.readingPage)} />
      </div>
    );
  }

  // M8b R3 poin 21: jawaban "relevan kah" via chat.
  if (m.kind === "relevance") {
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(S.relevanceAnswer)}</span>
        <RelevanceResult r={m.res} lang={lang} />
      </div>
    );
  }

  if (m.kind === "history") {
    // M8b-4: jawaban history (session detail) juga dibersihkan.
    const parsed = splitAnswer(m.a);
    return (
      <div className="flex flex-col items-end gap-3">
        <p className={USER}>{m.q}</p>
        <div className={`${CARD} w-full items-start`}>
          <p className="whitespace-pre-line text-[16px] text-[var(--ink)]">{parsed.text}</p>
          <ParsedCitations cites={parsed.citations} lang={lang} t={t} />
        </div>
      </div>
    );
  }

  if (m.kind === "chat") {
    const r = m.res;
    // M8b-4: buang fence json/Note bocor dari jawaban -> panel citation.
    const parsed = splitAnswer(r.answer);
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(C.situdex)}</span>
        {r.mode === "general" && r.grounded === false && <span className="v2-badge v2-badge-warn">{t(C.notGrounded)}</span>}
        <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]">{parsed.text}</p>
        {/* M8b R3 B8: kutipan halaman URL ter-ingest sebagai blok sumber (bukan teks generik). */}
        {m.ingest && (
          <div data-testid="ingest-block" className="flex flex-col gap-1.5 rounded-[var(--radius-sm)] border border-[var(--line-soft)] bg-[var(--bg)] p-3">
            <p className="text-[14px] font-medium text-[var(--muted)]">{t(S.sourceQuote)}</p>
            {m.ingest.title && <p className="text-[16px] font-medium text-[var(--accent)] [overflow-wrap:anywhere]">{m.ingest.title}</p>}
            <blockquote className="border-l-2 border-[var(--line-soft)] pl-3 text-[16px] leading-relaxed text-[var(--ink-2)] [overflow-wrap:anywhere]">{m.ingest.quote}</blockquote>
            <a href={m.ingest.url} target="_blank" rel="noreferrer" className="v2-link w-fit text-[14px] [overflow-wrap:anywhere]">{m.ingest.url}</a>
          </div>
        )}
        {r.mode === "general" && !r.degraded_reason && <p role="status" className="v2-error px-3 py-2 text-[16px]">{t(C.noDocs)}</p>}
        {r.mode === "general" && r.degraded_reason === "llm_unavailable" && <p role="status" className="v2-error px-3 py-2 text-[16px]">{t(C.llmDown)}</p>}
        {r.mode === "general" && r.degraded_reason === "llm_timeout" && <p role="status" className="v2-error px-3 py-2 text-[16px]">{t(C.llmSlow)}</p>}
        {/* M8-B2: search_results SENGAJA tidak dirender di mode Chat. Paper acak hasil pencarian
            literatur milik mode Literature Search, bukan jawaban atas konteks proyek. */}
        {r.citations.length > 0 && (
          <div className="border-t border-[var(--line-soft)] pt-3">
            <p className="text-[14px] font-medium text-[var(--muted)]">{t(C.citations)}</p>
            <ul className="mt-1 flex flex-col gap-2">
              {r.citations.map((c, i) => (
                <li key={i}>
                  <button type="button" aria-expanded={openCite === i} onClick={() => setOpenCite((o) => (o === i ? null : i))} className={CITE}>
                    <span className="text-[16px] font-medium text-[var(--accent)]">[{i + 1}] {c.file_name ?? "-"}{c.page !== null ? ` · ${t(C.page)} ${c.page}` : ""}</span>
                    <span className={`text-[16px] text-[var(--ink-2)] ${openCite === i ? "" : "line-clamp-1"}`}>{c.snippet}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
        <ParsedCitations cites={parsed.citations} lang={lang} t={t} />
      </div>
    );
  }

  if (m.kind === "assist") {
    // M8b-4: buang fence json/Note bocor dari jawaban assist -> panel citation.
    const parsed = splitAnswer(m.res.answer);
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(C.modeAsst)} · {m.doc}</span>
        <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]">{parsed.text}</p>
        {m.res.citations.length > 0 && (
          <ul className="flex flex-col gap-2 border-t border-[var(--line-soft)] pt-3">
            {m.res.citations.map((c, i) => (
              <li key={i}>
                <button type="button" aria-expanded={openCite === i} onClick={() => setOpenCite((o) => (o === i ? null : i))} className={CITE}>
                  <span className="text-[16px] font-medium text-[var(--accent)]">[{i + 1}] {t(C.page)} {c.page}</span>
                  <span className={`text-[16px] text-[var(--ink-2)] ${openCite === i ? "" : "line-clamp-1"}`}>{c.snippet}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    );
  }

  if (m.kind === "lit") {
    // M8b poin 13: chat menampilkan ringkasan + tombol "Buka di Sources", bukan daftar panjang.
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(C.modeLit)} · {m.query}</span>
        {m.source_errors && m.source_errors.length > 0 && (
          <div role="status" className="v2-empty px-3 py-2 text-[14px]">
            {m.source_errors.map((e) => (
              <p key={e.source}>{e.source} {t(S.sourceUnavailable)}</p>
            ))}
          </div>
        )}
        {m.papers.length === 0 ? (
          <p className="v2-empty px-3 py-3 text-[16px] text-[var(--ink-2)]">{t(C.litEmpty)}</p>
        ) : (
          <div className="flex flex-col gap-2">
            <p className="text-[16px] text-[var(--ink)]">
              {m.papers.length} {t(S.litFound)}: {m.papers.slice(0, 3).map((p) => p.title).join("; ")}{m.papers.length > 3 ? "…" : ""}
            </p>
            <div className="flex flex-wrap items-center gap-2">
              {onOpenSources && (
                <button
                  type="button" onClick={onOpenSources} data-testid="lit-open-sources"
                  className="v2-btn-secondary w-fit"
                >{t(S.openInSources)}</button>
              )}
              {m.papers.slice(0, 1).map((p) => (
                <button key={p.id} type="button" className="v2-btn-secondary w-fit" disabled={saved[p.id] === "saving" || saved[p.id] === "saved"} onClick={() => onSave(p)}>
                  {saved[p.id] === "saving" ? t(C.saving) : saved[p.id] === "saved" ? t(C.saved) : t(C.savePaper)}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  }

  // advisor
  return (
    <div className={CARD}>
      <span className="text-[14px] text-[var(--muted)]">{t(C.modeAdv)} · {m.doc}</span>
      <AdvisorResult result={m.res} />
    </div>
  );
}
