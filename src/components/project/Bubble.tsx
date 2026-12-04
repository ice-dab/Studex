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
import { C, tr, type L, type Pair } from "./copy";

export type Msg =
  | { id: number; kind: "user"; text: string; mode: Mode }
  | { id: number; kind: "chat"; res: WsAskResponse }
  | { id: number; kind: "assist"; res: AssistAnswer; doc: string }
  | { id: number; kind: "lit"; query: string; papers: Paper[] }
  | { id: number; kind: "adv"; res: AdvisorResponse; doc: string }
  | { id: number; kind: "history"; q: string; a: string }
  | { id: number; kind: "error"; text: string };

export const MODE_LABEL: Record<Mode, Pair> = { chat: C.modeChat, literature: C.modeLit, assistant: C.modeAsst, advisor: C.modeAdv };
export const MODE_HINT: Record<Mode, Pair> = { chat: C.modeChatHint, literature: C.modeLitHint, assistant: C.modeAsstHint, advisor: C.modeAdvHint };

const CARD = "flex flex-col gap-3 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-4";
const CITE = "flex min-h-[44px] w-full flex-col items-start rounded-[var(--radius-sm)] border border-[var(--line)] px-3 py-2 text-left hover:border-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]";
const USER = "max-w-[85%] whitespace-pre-line rounded-[var(--radius-md)] bg-[var(--accent)] px-4 py-3 text-[16px] text-white [overflow-wrap:anywhere]";

export type SaveState = "saving" | "saved" | "error";

export function Bubble({ m, lang, saved, onSave }: { m: Msg; lang: L; saved: Record<string, SaveState>; onSave: (p: Paper) => void }) {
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

  if (m.kind === "history") {
    return (
      <div className="flex flex-col items-end gap-3">
        <p className={USER}>{m.q}</p>
        <div className={`${CARD} w-full items-start`}><p className="whitespace-pre-line text-[16px] text-[var(--ink)]">{m.a}</p></div>
      </div>
    );
  }

  if (m.kind === "chat") {
    const r = m.res;
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(C.situdex)}</span>
        {r.mode === "general" && r.grounded === false && <span className="v2-badge v2-badge-warn">{t(C.notGrounded)}</span>}
        <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]">{r.answer}</p>
        {r.mode === "general" && !r.degraded_reason && <p role="status" className="v2-error px-3 py-2 text-[16px]">{t(C.noDocs)}</p>}
        {r.mode === "general" && r.degraded_reason === "llm_unavailable" && <p role="status" className="v2-error px-3 py-2 text-[16px]">{t(C.llmDown)}</p>}
        {!!r.search_results?.length && (
          <div className="border-t border-[var(--line-soft)] pt-3">
            <p className="text-[14px] font-medium text-[var(--muted)]">{t(C.sources)}</p>
            <ul className="mt-1 flex flex-col gap-1">
              {r.search_results.map((s, i) => (
                <li key={i} className="text-[16px] text-[var(--ink-2)] [overflow-wrap:anywhere]">
                  [{i + 1}] {s.title ?? "-"}
                  {s.url && <> <a className="v2-link break-all !text-[16px]" href={s.url} target="_blank" rel="noreferrer">{s.url}</a></>}
                </li>
              ))}
            </ul>
          </div>
        )}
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
      </div>
    );
  }

  if (m.kind === "assist") {
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(C.modeAsst)} · {m.doc}</span>
        <p className="whitespace-pre-line text-[16px] leading-relaxed text-[var(--ink)]">{m.res.answer}</p>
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
    return (
      <div className={CARD}>
        <span className="text-[14px] text-[var(--muted)]">{t(C.modeLit)} · {m.query}</span>
        {m.papers.length === 0 ? (
          <p className="v2-empty px-3 py-3 text-[16px] text-[var(--ink-2)]">{t(C.litEmpty)}</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {m.papers.map((p) => {
              const st = saved[p.id];
              const href = p.source_url ?? (p.doi ? `https://doi.org/${p.doi}` : null);
              return (
                <li key={p.id} className="flex flex-col gap-1 border-b border-[var(--line-soft)] pb-3 last:border-b-0 last:pb-0">
                  <p className="text-[16px] font-medium text-[var(--ink)] [overflow-wrap:anywhere]">{p.title}</p>
                  <p className="text-[14px] text-[var(--muted)]">{p.authors.slice(0, 3).join(", ")}{p.authors.length > 3 ? " et al." : ""} · {p.year}</p>
                  <CredibilityBadge paper={p} />
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <button type="button" className="v2-btn-secondary" disabled={st === "saving" || st === "saved"} onClick={() => onSave(p)}>
                      {st === "saving" ? t(C.saving) : st === "saved" ? t(C.saved) : t(C.savePaper)}
                    </button>
                    {href && <a href={href} target="_blank" rel="noreferrer" className="v2-link inline-flex min-h-[44px] items-center !text-[16px]">{t(C.openPaper)}</a>}
                  </div>
                  {st === "error" && <p role="alert" className="text-[16px] text-[var(--bad-fg)]">{t(C.saveFail)}</p>}
                </li>
              );
            })}
          </ul>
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
