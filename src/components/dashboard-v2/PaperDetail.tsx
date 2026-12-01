"use client";
/* Paper detail column: score, alert + stamp, weighted signal breakdown, abstract, exports. */

import { PAPERS, STATUS_UI, type Paper } from "./data";
import { V2Icon } from "./icons";

export function PaperDetail({ paper }: { paper: Paper }) {
  const ui = STATUS_UI[paper.status];
  const statusLabel = paper.status === "retracted" ? "Retracted" : paper.status === "flagged" ? "Flagged" : paper.status === "check" ? "Check" : "Credible";

  return (
    <section aria-label="Paper detail" className="flex flex-col bg-[#F1F0E9]">
      <div className="px-5 py-8 sm:px-7 lg:px-9 lg:py-12">
        <div className="flex items-center justify-between">
          <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Paper detail</p>
          <p className="font-mono text-[10px] text-[#6E6E68]">{paper.id} / {String(PAPERS.length).padStart(2, "0")}</p>
        </div>

        <h2 className="mt-4 font-serif text-[26px] leading-[1.15] text-[#1A1A18] lg:text-[30px]">{paper.title}</h2>
        <p className="mt-2 font-mono text-[10px] uppercase tracking-[0.08em] text-[#6E6E68]">DOI · {paper.doi}</p>

        <div className="mt-6 flex flex-wrap items-baseline gap-3">
          <p className="font-serif text-[56px] leading-none text-[#1A1A18] lg:text-[64px]">
            {paper.score}
            <span className="font-sans text-[14px] text-[#7A7972]">/100</span>
          </p>
          <span className={`flex items-center gap-1.5 rounded-full px-2.5 py-1 font-mono text-[11px] uppercase tracking-[0.08em] ${ui.pill}`}>
            <StatusIcon status={paper.status} />
            {statusLabel}
          </span>
        </div>

        {/* alert / callout */}
        {paper.alert ? (
          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border border-[#E5B9B4] bg-[#F8EAE8] p-4">
            <div className="flex min-w-0 items-start gap-3">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="mt-0.5 shrink-0 text-[#B9382C]">
                <circle cx="12" cy="12" r="10" />
                <path d="m12 7v5" />
                <path d="m12 16h.01" />
              </svg>
              <div className="min-w-0">
                <p className="text-[13px] font-medium text-[#B9382C]">{paper.alert.title}</p>
                <p className="mt-1 text-[12px] leading-relaxed text-[#5C3B38]">{paper.alert.body}</p>
              </div>
            </div>
            <span aria-hidden="true" className="rotate-[-6deg] border-2 border-double border-[#B9382C] px-2.5 py-1.5 font-mono text-[10px] font-semibold uppercase leading-tight tracking-[0.12em] text-[#B9382C]">
              Retraction<br />caught
            </span>
          </div>
        ) : (
          paper.callout && (
            <div className="mt-6 flex items-start gap-3 border border-[#BFE3D2] bg-[#ECF7F2] p-4">
              <V2Icon name="shieldCheck" size={18} className="mt-0.5 shrink-0 text-[#0A6847]" />
              <p className="text-[13px] leading-relaxed text-[#0A6847]">{paper.callout}</p>
            </div>
          )
        )}

        {/* signal breakdown */}
        <div className="mt-8">
          <div className="flex items-center justify-between">
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Signal breakdown</p>
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#8E8D86]">Weighted model</p>
          </div>
          <div className="mt-4 flex flex-col gap-4">
            {paper.signals.map((s) => (
              <div key={s.label}>
                <div className="mb-1.5 flex items-center justify-between">
                  <p className="text-[12px] text-[#1A1A18]">{s.label}</p>
                  <p className="font-mono text-[10px] text-[#6E6E68]">{s.weight}</p>
                </div>
                <div className="h-1 w-full bg-[#E3E1D8]" role="presentation">
                  <div className={`h-full ${s.red ? "bg-[#B9382C]" : "bg-[#0A6847]"}`} style={{ width: `${s.pct}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* abstract */}
        <div className="mt-8">
          <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Abstract note</p>
          <p className="mt-2.5 max-w-[52ch] font-serif text-[14px] leading-relaxed text-[#1A1A18]">{paper.abstract}</p>
        </div>

        {/* exports */}
        <div className="mt-8 flex gap-3 pb-4">
          <button
            type="button"
            className="flex h-11 flex-1 cursor-pointer items-center justify-center gap-2 bg-[#1A1A18] text-[13px] font-medium text-[#F8F7F2] transition-colors hover:bg-[#2A2A26]"
          >
            <V2Icon name="download" size={14} />
            Export .md
          </button>
          <button
            type="button"
            className="flex h-11 flex-1 cursor-pointer items-center justify-center gap-2 border border-[#1A1A18] bg-transparent text-[13px] font-medium text-[#1A1A18] transition-colors hover:bg-[#1A1A18]/5"
          >
            <V2Icon name="fileText" size={14} />
            Export .pdf
          </button>
        </div>
      </div>
    </section>
  );
}

function StatusIcon({ status }: { status: Paper["status"] }) {
  const cls = "shrink-0";
  if (status === "credible")
    return (
      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={cls}>
        <path d="m5 12 5 5 9-9" />
      </svg>
    );
  if (status === "check")
    return (
      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={cls}>
        <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" />
        <path d="M12 9v4" />
        <path d="M12 17h.01" />
      </svg>
    );
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={cls}>
      <circle cx="12" cy="12" r="10" />
      <path d="m9 9 6 6" />
      <path d="m15 9-6 6" />
    </svg>
  );
}
