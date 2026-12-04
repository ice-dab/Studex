"use client";
// M8b R3 (RUN_ID=9d34721b-042e-4009-9ac1-37898f2635ef): hasil "Tanya relevansi"
// (poin 21): skor + alasan + konsep tercakup/hilang + rekomendasi Include/Skip.
// Dipakai di kartu SourcesDialog dan bubble chat.
import { useState } from "react";
import { tr, type L, type Pair } from "./copy";
import { S } from "./sourcesCopy";
import { relevanceTierOf, type AskRelevanceResponse } from "@/lib/relevanceAdapter";

export function RelevanceResult({ r, lang }: { r: AskRelevanceResponse; lang: L }) {
  const t = (p: Pair) => tr(lang, p);
  const tier = relevanceTierOf(r.score);
  const cls = tier === "High" ? "v2-badge-ok" : tier === "Medium" ? "v2-badge-warn" : "v2-badge-bad";
  return (
    <div
      data-testid="relevance-answer"
      className="flex flex-col gap-2 rounded-[var(--radius-sm)] border border-[var(--line-soft)] bg-[var(--bg)] p-3"
    >
      <h4 className="text-[14px] font-medium text-[var(--muted)]">{t(S.relevanceAnswer)}</h4>
      {r.score != null && (
        <span className={`v2-badge ${r.score == null ? "v2-badge-idle" : cls}`} data-testid="relevance-score">
          {t(S.relevance)}: {r.score} ({tier.toUpperCase()})
        </span>
      )}
      {r.reason && <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]">{r.reason}</p>}
      {(r.covered_concepts.length > 0 || r.missing_concepts.length > 0) && (
        <dl className="flex flex-col gap-1.5 text-[14px]">
          {r.covered_concepts.length > 0 && (
            <div className="flex flex-col gap-0.5">
              <dt className="font-medium text-[var(--ink-2)]">{t(S.coveredConcepts)}</dt>
              <dd className="text-[var(--ink)]">{r.covered_concepts.join(", ")}</dd>
            </div>
          )}
          {r.missing_concepts.length > 0 && (
            <div className="flex flex-col gap-0.5">
              <dt className="font-medium text-[var(--ink-2)]">{t(S.missingConcepts)}</dt>
              <dd className="text-[var(--ink)]">{r.missing_concepts.join(", ")}</dd>
            </div>
          )}
        </dl>
      )}
      {r.recommendation && (
        <p
          role="status"
          data-testid="relevance-recommendation"
          className={`rounded-[var(--radius-sm)] px-3 py-2 text-[16px] ${r.recommendation === "Include" ? "v2-badge-ok text-[var(--ink)]" : "v2-badge-warn text-[var(--ink)]"}`}
        >
          {t(r.recommendation === "Include" ? S.recInclude : S.recSkip)}
        </p>
      )}
      {r.degraded_reason && (
        <p role="status" className="v2-empty px-3 py-2 text-[14px]">{t(S.mockNote)} <span className="sr-only">({r.degraded_reason})</span></p>
      )}
    </div>
  );
}

/** Tombol + state; dipakai di SourceCard. Topik = nama project/workspace. */
export function RelevanceAskButton({
  reference, sourceId, topic, lang, onAsk, disabled,
}: {
  reference: string; sourceId?: string; topic: string; lang: L;
  onAsk: (inp: { reference: string; topic: string; sourceId?: string }) => Promise<AskRelevanceResponse | null>;
  disabled?: boolean;
}) {
  const t = (p: Pair) => tr(lang, p);
  const [state, setState] = useState<"idle" | "loading" | "ok" | "error">("idle");
  const [res, setRes] = useState<AskRelevanceResponse | null>(null);
  const [open, setOpen] = useState(true);
  const run = async () => {
    if (state === "loading") return;
    setState("loading");
    const r = await onAsk({ reference, topic, sourceId });
    if (!r) { setState("error"); return; }
    setRes(r);
    setState("ok");
    setOpen(true);
  };
  return (
    <div className="flex w-full flex-col gap-2">
      <button
        type="button" onClick={() => void run()} disabled={disabled || state === "loading"}
        data-testid="ask-relevance-btn"
        className="v2-btn-secondary w-fit"
      >
        {state === "loading" ? t(S.askingRelevance) : t(S.askRelevance)}
      </button>
      {state === "loading" && (
        <div role="status" aria-busy="true" className="flex flex-col gap-2">
          <span className="v2-skeleton block h-4 w-[80%]" /><span className="v2-skeleton block h-4 w-[50%]" />
          <span className="sr-only">{t(S.askingRelevance)}</span>
        </div>
      )}
      {state === "error" && (
        <p role="alert" className="v2-error px-3 py-2 text-[16px]">{t(S.relErr)}</p>
      )}
      {state === "ok" && res && (
        <div className="flex flex-col gap-1">
          <button
            type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} data-testid="relevance-toggle"
            className="v2-link w-fit text-left !text-[14px]"
          >{open ? t(S.hideTranslation) : t(S.relevanceAnswer)}</button>
          {open && <RelevanceResult r={res} lang={lang} />}
        </div>
      )}
    </div>
  );
}
