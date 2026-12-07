"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// RUN_ID=s1-20261206-owl Wave 3: tanpa Mode dropdown — Bubble render per
// intent router (lit / clarify / chat / adv) + kind lama (assist/history/
// relevance/error). Tombol clarify mengirim ulang question (parent ChatPane).
import { useState } from "react";
import { AdvisorResult } from "@/components/AdvisorPanel";
import { CredibilityBadge } from "@/components/CredibilityBadge";
import type { Paper } from "@/lib/types";
import type { AdvisorResponse, WsAskResponse } from "@/lib/workspace";
import type { AssistAnswer } from "./api";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { C, tr, type L, type Pair } from "./copy";
import { S } from "./sourcesCopy";
import { RelevanceResult } from "./RelevanceResult";
import type { AskRelevanceResponse } from "@/lib/relevanceAdapter";
import { ThinkingIndicator } from "@/components/ThinkingIndicator";
import { splitAnswer, type ParsedCitation } from "@/lib/citationParse";
import type { Tier } from "@/lib/results";
import { t as ti18n } from "@/i18n";
import { paperScoreTier } from "./paperScore";
import type { PaperLite, RouterPaper } from "./logic";
import { qFromLitEmpty } from "./logic";
import { MODE_LABEL } from "./modeLabelShim";
import { TypewriterText } from "./TypewriterText";

/** M8b R3 B8: kutipan halaman URL ter-ingest (kontrak R3 web_ingest). */
export interface IngestQuote {
  url: string;
  title: string | null;
  quote: string;
}

export type Msg =
  | { id: number; kind: "user"; text: string }
  | { id: number; kind: "chat"; res: WsAskResponse; ingest?: IngestQuote }
  | { id: number; kind: "chatreading" }
  | { id: number; kind: "relevance"; res: AskRelevanceResponse; reference: string }
  | { id: number; kind: "assist"; res: AssistAnswer; doc: string }
  | { id: number; kind: "lit"; query: string; papers: PaperLite[]; source_errors?: { source: string; reason: string }[]; sourcesLink?: { href: string; label: string } | null }
  | { id: number; kind: "clarify"; res: WsAskResponse; clarifyOptions: string[] }
  | { id: number; kind: "adv"; res: AdvisorResponse; doc: string }
  | { id: number; kind: "history"; q: string; a: string; papers?: PaperLite[] }
  | { id: number; kind: "error"; text: string };

const CARD = "flex flex-col gap-3 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-4";
const CITE = "flex min-h-[44px] w-full flex-col items-start rounded-[var(--radius-sm)] border border-[var(--line)] px-3 py-2 text-left hover:border-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]";
const USER = "max-w-[85%] whitespace-pre-line rounded-[var(--radius-md)] bg-[var(--accent)] px-4 py-3 text-[16px] text-white [overflow-wrap:anywhere]";
const CHOOSE = "v2-btn-secondary";

// s2uifinal-FE run-2: TIER_STYLE badge = punya ResultsList (ok/warn/bad) —
// satu arah visual tier di seluruh app (reuse i18n res.tier.* en/ms).
const TIER_STYLE: Record<Tier, string> = {
  High: "v2-badge-ok",
  Medium: "v2-badge-warn",
  Low: "v2-badge-bad",
};

export type SaveState = "saving" | "saved" | "error";

/**
 * s2uifinal-FE run-2: PaperList kecil — kartu paper dipakai bubble lit (live)
 * dan bubble history (session detail), satu tampilan: judul link /search/{id},
 * meta, badge skor+tier (reuse scoreOf/tierOf via RouterPaper paperScoreTier),
 * tombol simpan (opsional, hanya bubble live).
 */
function PaperList({
  papers, lang, t, saved, onSave,
}: {
  papers: PaperLite[]; lang: L; t: (p: Pair) => string;
  saved?: Record<string, SaveState>; onSave?: (p: PaperLite) => void;
}) {
  const st = saved ?? {};
  return (
    <ul data-testid="lit-papers" className="flex max-h-[420px] flex-col gap-2 overflow-y-auto pr-1">
      {papers.map((p) => {
        const s = paperScoreTier(p as unknown as RouterPaper);
        return (
          <li key={p.id} data-testid={`lit-paper-${p.id}`} className="flex flex-col gap-2 rounded-[var(--radius-sm)] border border-[var(--line-soft)] bg-[var(--bg)] p-3">
            {/* S1 F2: judul → /search/[id] (paper sudah di localStorage). */}
            <div className="flex flex-wrap items-start justify-between gap-2">
              <a href={`/search/${encodeURIComponent(p.id)}`} className="min-w-0 flex-1 font-[family-name:var(--font-serif-v2)] text-[17px] font-normal leading-snug text-[var(--ink)] hover:underline [overflow-wrap:anywhere]">{p.title}</a>
              {s && (
                <span className={`v2-badge ${TIER_STYLE[s.tier]}`} data-testid="paper-tier-badge">
                  {ti18n(lang, `res.tier.${s.tier}`)} · {s.score}
                </span>
              )}
            </div>
            <p className="text-[14px] text-[var(--muted)]">
              {p.authors.length > 0 ? `${p.authors.slice(0, 4).join(", ")}${p.authors.length > 4 ? " et al." : ""} · ` : ""}
              {p.year || "—"} · {p.citation_count} {t(C.citations)}
            </p>
            {p.doi && (
              <a href={`https://doi.org/${p.doi}`} target="_blank" rel="noreferrer" className="v2-link w-fit text-[14px] [overflow-wrap:anywhere]">{p.doi}</a>
            )}
            {/* S1 B2: tombol Simpan per paper (live ask saja; history read-only). */}
            {onSave && (
              <button type="button" className="v2-btn-secondary w-fit" disabled={st[p.id] === "saving" || st[p.id] === "saved"} onClick={() => onSave(p)}>
                {st[p.id] === "saving" ? t(C.saving) : st[p.id] === "saved" ? t(C.saved) : t(C.savePaper)}
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}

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

export function Bubble({
  m, lang, saved, onSave, onOpenSources, onClarify,
}: {
  m: Msg; lang: L; saved: Record<string, SaveState>; onSave: (p: PaperLite) => void; onOpenSources?: () => void;
  onClarify?: (choice: string) => void;
}) {
  const t = (p: Pair) => tr(lang, p);
  const [openCite, setOpenCite] = useState<number | null>(null);

  if (m.kind === "user") {
    return (
      <div className="flex flex-col items-end gap-1">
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
    // s2uifinal-FE run-2: paper session (s2ui12 papers/search_results)
    // dirender via PaperList — hasil literature TIDAK hilang lagi setelah
    // navigasi/reload (root bug prod).
    const parsed = splitAnswer(m.a);
    return (
      <div className="flex flex-col items-end gap-3">
        <p className={USER}>{m.q}</p>
        <div className={`${CARD} w-full items-start`}>
          {m.papers && m.papers.length > 0 && (
            <PaperList papers={m.papers} lang={lang} t={t} />
          )}
          <p className="whitespace-pre-line text-[16px] text-[var(--ink)]"><TypewriterText key={`a-${m.id}`} text={parsed.text} /></p>
          <ParsedCitations cites={parsed.citations} lang={lang} t={t} />
        </div>
      </div>
    );
  }

  // Wave 3 S1: clarify -> bubble chat bertanya balik + tombol pilihan.
  if (m.kind === "clarify") {
    const parsed = splitAnswer(m.res.answer);
    const reqs = (m.res.requirements ?? []).filter((r) => r?.label);
    // S1b fix: field missing BE (kunci kebutuhan) — senyap bila kosong.
    const missing = m.res.missing ?? [];
    return (
      <div className={CARD} data-testid="clarify-bubble">
        <span className="text-[14px] text-[var(--muted)]">{t(C.situdex)}</span>
        <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]"><TypewriterText key={m.id} text={parsed.text} /></p>
        {reqs.length > 0 && (
          <p data-testid="clarify-requirements" className="text-[14px] text-[var(--ink-2)]">
            {t(C.needThese)} {reqs.map((r) => r.label).join(", ")}
          </p>
        )}
        {missing.length > 0 && (
          <p data-testid="clarify-missing" className="text-[14px] text-[var(--muted)]">
            {t(C.missingThese)} {missing.join(", ")}
          </p>
        )}
        {m.clarifyOptions.length > 0 && onClarify && (
          <div role="group" aria-label={t(C.mode)} className="flex flex-wrap gap-2">
            {m.clarifyOptions.map((o) => (
              <button
                key={o} type="button" data-testid={`clarify-choice-${o}`} onClick={() => onClarify(o)}
                className={`${CHOOSE} !min-h-[44px]`}
              >
                {clarifyChoiceLabel(o, reqs, t)}
              </button>
            ))}
          </div>
        )}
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
        <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]"><TypewriterText key={m.id} text={parsed.text} /></p>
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
            literatur milik intent literature (router BE), bukan jawaban atas konteks proyek. */}
        {(r.citations?.length ?? 0) > 0 && (
          <div className="border-t border-[var(--line-soft)] pt-3">
            <p className="text-[14px] font-medium text-[var(--muted)]">{t(C.citations)}</p>
            <ul className="mt-1 flex flex-col gap-2">
              {r.citations?.map((c, i) => (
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
        <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]"><TypewriterText key={m.id} text={parsed.text} /></p>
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
    // S1 B2/Wave 3: bubble lit dari router — semua paper + save per paper +
    // deep-link Sources (sources_link respons bila ada).
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(C.modeLit)} · {m.query}</span>
        {m.source_errors && m.source_errors.length > 0 && (
          <div role="status" data-testid="source-errors" className="v2-empty px-3 py-2 text-[14px]">
            {/* S1 UX-copy: pesan ramah — reason mentah (429/rate limited) TIDAK dirender. */}
            <p>{t(S.sourceFallback)}</p>
          </div>
        )}
        {m.papers.length === 0 ? (
          <div className="flex flex-col gap-3">
            <p className="v2-empty px-3 py-3 text-[16px] text-[var(--ink-2)]">{t(C.litEmpty)}</p>
            {/* S1 W3 R3: papers=[] + intent=literature → jalan keluar ke halaman
                Search (jalur /api/search) dengan query sama; teks kosong tetap jujur. */}
            <a
              href={qFromLitEmpty(m.query)}
              data-testid="lit-try-search"
              className="v2-btn-secondary w-fit"
            >
              {t(C.litTrySearch)}
            </a>
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            <p className="text-[16px] text-[var(--ink)]">
              {m.papers.length} {t(S.litFound)}
            </p>
            {/* S1 B2: render SEMUA paper (tanpa slice) — PaperList (kartu
                + badge skor/tier + save per paper + link /search/{id}). */}
            <PaperList papers={m.papers} lang={lang} t={t} saved={saved} onSave={onSave} />
            {(onOpenSources || m.sourcesLink) && (
              <button
                type="button" onClick={onOpenSources} data-testid="lit-open-sources"
                className="v2-btn-secondary w-fit"
              >{t(S.openInSources)}</button>
            )}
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

/**
 * S1b fix: label tombol pilihan clarify. BE kirim clarify_options berupa
 * string opsi. Prioritas:
 * 1. label dari requirements BE (r.key === opsi) — teks BE, bukan tebakan FE;
 * 2. i18n MODE_LABEL bila opsi adalah intent dikenal (literature/assistant/
 *    advisor/chat);
 * 3. fallback masuk akal: string opsi itu sendiri (title-case), bukan "Chat"
 *    generik untuk opsi tak dikenal.
 */
function clarifyChoiceLabel(o: string, reqs: { key: string; label: string }[], t: (p: Pair) => string): string {
  const be = reqs.find((r) => r.key === o && r.label);
  if (be?.label) return be.label;
  const pair = MODE_LABEL[o as keyof typeof MODE_LABEL];
  if (pair) return t(pair);
  return o.charAt(0).toUpperCase() + o.slice(1);
}
