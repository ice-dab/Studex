"use client";

// RUN_ID=c3b56810-de3e-4b36-8271-9baa998a030a
// Wave 10: research advisor panel — evaluate a proposal document against the
// 6-criterion rule-based checklist (POST /api/research/advisor). Honest
// labeling required: this is a keyword checklist, not a quality judgment.

import { useState } from "react";
import { ApiError } from "@/lib/api";
import {
  evaluateAdvisor,
  type AdvisorCriterion,
  type AdvisorResponse,
} from "@/lib/workspace";
import type { WsDocument } from "@/lib/workspace";

export function AdvisorPanel({
  documents,
  onAuthError,
  ariaTitleId = "advisor-heading",
}: {
  documents: WsDocument[];
  onAuthError: (e: unknown) => boolean;
  ariaTitleId?: string;
}) {
  const [selectedId, setSelectedId] = useState<string>("");
  const [result, setResult] = useState<AdvisorResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const eligible = documents.filter((d) => d.kind === "pdf" || d.kind === "docx" || d.kind === "txt" || d.kind === "md" || d.kind === "pptx");

  const run = () => {
    if (!selectedId || busy) return;
    setBusy(true);
    setError(null);
    setResult(null);
    evaluateAdvisor(selectedId)
      .then(setResult)
      .catch((e) => {
        if (!onAuthError(e)) setError("Advisor check failed. Please try again.");
      })
      .finally(() => setBusy(false));
  };

  return (
    <section aria-labelledby={ariaTitleId} className="flex flex-col gap-3">
      <div>
        <h2 id={ariaTitleId} className="v2-h3">
          Proposal advisor
        </h2>
        <p className="v2-body">
          Check a proposal document against a 6-criterion research structure checklist.
        </p>
      </div>

      <p className="v2-ok px-4 py-3">
        <strong>Rule-based checklist (English only).</strong> This evaluates document{" "}
        <em>structure</em>, not the quality of your proposal.
      </p>

      {eligible.length === 0 ? (
        <p className="v2-empty p-6 v2-body">
          No checkable documents in this project yet. Upload a proposal (.pdf, .docx, .txt, .md or .pptx) to use the advisor.
        </p>
      ) : (
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
          <label htmlFor="advisor-doc" className="sr-only">
            Choose a proposal document
          </label>
          <select
            id="advisor-doc"
            className="v2-input sm:flex-1"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
          >
            <option value="">Choose a document…</option>
            {eligible.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} ({d.kind})
              </option>
            ))}
          </select>
          <button
            type="button"
            className="v2-btn sm:w-fit"
            disabled={!selectedId || busy}
            onClick={run}
          >
            {busy ? "Checking…" : "Check proposal"}
          </button>
        </div>
      )}

      {busy && (
        <p role="status" aria-busy="true" className="v2-body">
          Running the checklist…
        </p>
      )}

      {error && (
        <p role="alert" className="v2-error px-4 py-3">
          {error}
        </p>
      )}

      {result && (
        <AdvisorResult result={result} />
      )}
    </section>
  );
}

function AdvisorResult({ result }: { result: AdvisorResponse }) {
  const total = result.total_score;
  const of = result.criteria.length;
  return (
    <div className="flex flex-col gap-4">
      <div className="v2-card flex flex-wrap items-baseline justify-between gap-2 p-4" role="group" aria-label="Advisor total score">
        <span className="font-[family-name:var(--font-serif-v2)] text-[22px]">
          {total} / {of} criteria met
        </span>
        <span className="v2-meta uppercase">{result.mode}</span>
      </div>
      <ul className="flex flex-col gap-2">
        {result.criteria.map((c, i) => (
          <li key={i}>
            <AdvisorCriterionCard c={c} />
          </li>
        ))}
      </ul>
      <p className="v2-meta">
        Checklist criteria and guidance are derived from the Leedy &amp; Ormrod undergraduate
        research corpus (cited per criterion). This is a structure check, not a grade — a high
        score does not mean the proposal is good.
      </p>
    </div>
  );
}

function AdvisorCriterionCard({ c }: { c: AdvisorCriterion }) {
  const [open, setOpen] = useState(false);
  const badge = c.present ? "met" : "missing";
  return (
    <div className="v2-card p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="font-medium text-[var(--ink)]">{c.criterion}</h3>
          <span
            className={`mt-1 inline-block rounded px-2 py-0.5 text-xs font-medium ${
              c.present ? "bg-[var(--ok-bg)] text-[var(--accent)]" : "bg-badsoft text-bad"
            }`}
          >
            {badge}
          </span>
        </div>
        <button
          type="button"
          className="v2-btn-secondary shrink-0"
          aria-expanded={open}
          onClick={() => setOpen((o) => !o)}
        >
          {open ? "Hide detail" : "Detail"}
        </button>
      </div>
      {open && (
        <div className="mt-3 flex flex-col gap-3 border-t border-[var(--line-soft)] pt-3 text-sm">
          {c.quote ? (
            <div>
              <h4 className="v2-eyebrow">Evidence in your document</h4>
              <blockquote className="mt-1 rounded border border-[var(--line-soft)] bg-ink/5 px-3 py-2 text-sm leading-relaxed text-[var(--ink-2)]">
                “{c.quote}”
                {c.document_citation && (
                  <footer className="mt-1 v2-meta">
                    — your document{c.document_citation.slide != null ? `, page ${c.document_citation.slide}` : ""}
                  </footer>
                )}
              </blockquote>
            </div>
          ) : (
            <p className="v2-body">No matching evidence found in your document.</p>
          )}
          <div>
            <h4 className="v2-eyebrow">Guidance</h4>
            <p className="mt-1 leading-relaxed text-[var(--ink-2)]">{c.guidance}</p>
          </div>
          {c.corpus_citations.length > 0 && (
            <div>
              <h4 className="v2-eyebrow">Corpus citation</h4>
              <ul className="mt-1 flex list-disc flex-col gap-0.5 pl-5 v2-meta">
                {c.corpus_citations.map((cc, j) => (
                  <li key={j}>
                    {cc.source} · Slide {cc.slide}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
