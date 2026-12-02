"use client";
// W14 F6 — grounded advisor: thread chat, [n] citations klik -> panel sumber
// (judul/venue/DOI; DOI hanya tampil bila doi_status=="verified"), no-support
// + offer-search, label AI-assisted draft, jawab sesuai bahasa UI (EN/BM).
// Endpoint stateless; thread persist di localStorage per session browser
// (backend contract: no thread persistence; AskSession wave7 out of scope).
// RUN_ID=3a54f0c2-e66d-4a65-a4a2-9de45c846b3b

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { postGroundedAdvisor } from "@/lib/research-ai";
import type { GroundedCitation, GroundedResponse } from "@/lib/research-ai";
import { clearSession } from "@/lib/auth";
import { PageHead, PageShell } from "@/components/v2/PageShell";

interface Turn {
  question: string;
  answer: string;
  citations: GroundedCitation[];
  offer_search: boolean;
  mode: string;
}

const STORE_KEY = "studex-w14-advisor";

/** Split answer jadi segmen teks + marker [n] supaya tiap sitasi jadi tombol. */
function parseAnswer(raw: string): (string | { n: number })[] {
  // backend sudah menempelkan label draf di akhir answer; UI render label sendiri (i18n)
  const answer = raw.replace(/\s*AI-assisted draft - review before use\s*$/i, "");
  const out: (string | { n: number })[] = [];
  const re = /\[(\d+)\]/g;
  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(answer)) !== null) {
    if (m.index > last) out.push(answer.slice(last, m.index));
    out.push({ n: Number(m[1]) });
    last = m.index + m[0].length;
  }
  if (last < answer.length) out.push(answer.slice(last));
  return out;
}

export default function AdvisorGroundedPage() {
  const { t, lang } = useLang();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [restored, setRestored] = useState(false);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [openCite, setOpenCite] = useState<string | null>(null); // "turnIdx:n"
  const listRef = useRef<HTMLDivElement | null>(null);

  // restore thread dari localStorage (persistent sesuai kontrak front-end)
  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORE_KEY);
      if (raw) setTurns(JSON.parse(raw) as Turn[]);
    } catch {
      /* corrupt store -> mulai kosong */
    }
    setRestored(true);
  }, []);

  const persist = (next: Turn[]) => {
    setTurns(next);
    try {
      window.localStorage.setItem(STORE_KEY, JSON.stringify(next));
    } catch {
      /* storage penuh/blocked -> thread tetap di memori */
    }
  };

  useEffect(() => {
    if (restored) listRef.current?.scrollTo({ top: listRef.current.scrollHeight });
  }, [turns, restored]);

  const ask = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = question.trim();
    if (!q || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r: GroundedResponse = await postGroundedAdvisor(q, lang === "ms" ? "ms" : "en");
      persist([...turns, { question: q, answer: r.answer, citations: r.citations, offer_search: r.offer_search, mode: r.mode }]);
      setQuestion("");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setError(t("w14.f6.err"));
    } finally {
      setBusy(false);
    }
  };

  const citeKey = (turnIdx: number, n: number) => `${turnIdx}:${n}`;
  const citeById = (c: GroundedCitation) => (
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <p className="font-serif text-[18px] leading-tight text-[#1A1A18]">{c.title}</p>
      <span className="v2-meta">[{c.n}]</span>
    </div>
  );

  return (
    <PageShell>
      <PageHead eyebrow={t("w14.f6.eyebrow")} title={t("w14.f6.title")} lead={t("w14.f6.lead")} />

      <div ref={listRef} className="v2-card v2-rows overflow-hidden">
        {restored && turns.length === 0 && (
          <div className="v2-empty m-5 flex flex-col items-start gap-2 p-6">
            <p className="v2-h3">{t("w14.f6.empty")}</p>
            <p className="max-w-[560px] text-[14px] text-[#3F3E38]">{t("w14.f6.emptyHint")}</p>
          </div>
        )}

        {turns.map((turn, ti) => (
          <div key={ti} className="flex flex-col gap-3 px-5 py-4">
            <p className="v2-meta">{t("w14.f6.you")}</p>
            <p className="text-[15px] leading-[1.55] text-[#1A1A18]">{turn.question}</p>
            <p className="v2-meta">{t("w14.f6.advisor")}</p>
            {turn.offer_search ? (
              <div className="v2-empty flex flex-col items-start gap-3 p-4">
                <p className="text-[14px] leading-[1.5] text-[#3F3E38]">{turn.answer}</p>
                <Link href="/search" className="v2-btn">
                  {t("w14.f6.searchOffer")}
                </Link>
              </div>
            ) : (
              <div>
                <p className="whitespace-pre-wrap text-[14px] leading-[1.6] text-[#3F3E38]">
                  {parseAnswer(turn.answer).map((seg, si) =>
                    typeof seg === "string" ? (
                      <span key={si}>{seg}</span>
                    ) : (
                      <button
                        key={si}
                        type="button"
                        aria-expanded={openCite === citeKey(ti, seg.n)}
                        aria-controls={`w14-cite-${ti}-${seg.n}`}
                        className="v2-link mx-0.5 font-mono text-[12px] align-super"
                        onClick={() => setOpenCite(openCite === citeKey(ti, seg.n) ? null : citeKey(ti, seg.n))}
                      >
                        [{seg.n}]
                      </button>
                    ),
                  )}
                </p>
                <p className="v2-meta mt-2">{t("w14.f6.aiLabel")}</p>
                {turn.citations.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {turn.citations.map((c) => (
                      <button
                        key={c.n}
                        type="button"
                        className="v2-btn-secondary !min-h-[36px] !px-3 !py-1 !text-[12px]"
                        aria-expanded={openCite === citeKey(ti, c.n)}
                        aria-controls={`w14-cite-${ti}-${c.n}`}
                        onClick={() => setOpenCite(openCite === citeKey(ti, c.n) ? null : citeKey(ti, c.n))}
                      >
                        {fmt(t("w14.f6.source"), { n: c.n })}
                      </button>
                    ))}
                  </div>
                )}
                {turn.citations.map((c) =>
                  openCite === citeKey(ti, c.n) ? (
                    <div key={c.n} id={`w14-cite-${ti}-${c.n}`} className="v2-card mt-3">
                      <div className="px-5 py-4">{citeById(c)}</div>
                      <div className="flex flex-col gap-1 border-t border-[#E6E4DA] px-5 py-4">
                        {c.authors && <p className="text-[14px] text-[#3F3E38]">{c.authors}{c.year ? ` · ${c.year}` : ""}</p>}
                        {c.venue && <p className="v2-meta">{c.venue}</p>}
                        {c.doi && c.doi_status === "verified" && (
                          <p className="v2-meta">
                            DOI:{" "}
                            <a href={c.url ?? `https://doi.org/${c.doi}`} target="_blank" rel="noreferrer" className="v2-link !text-[12px]">
                              {c.doi}
                            </a>
                          </p>
                        )}
                        {c.doi && c.doi_status === "unverified" && (
                          <p className="v2-meta">{t("w14.f6.doiUnverified")}</p>
                        )}
                      </div>
                    </div>
                  ) : null,
                )}
              </div>
            )}
          </div>
        ))}

        {busy && (
          <div role="status" aria-busy="true" className="flex flex-col gap-2 px-5 py-4">
            <span className="v2-skeleton block h-[11px] w-[20%]" />
            <span className="v2-skeleton block h-[16px] w-[75%]" />
            <span className="v2-skeleton block h-[16px] w-[60%]" />
            <span className="sr-only">{t("w14.f6.thinking")}</span>
          </div>
        )}
      </div>

      {error && (
        <div role="alert" className="v2-error px-5 py-4">
          <p className="text-[14px]">{error}</p>
        </div>
      )}

      <form onSubmit={ask} className="v2-card flex flex-col gap-3 p-5">
        <label htmlFor="w14-q" className="v2-label">
          {t("w14.f6.label")}
        </label>
        <textarea
          id="w14-q"
          className="v2-input min-h-[88px] resize-y"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder={t("w14.f6.placeholder")}
          disabled={busy}
        />
        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" className="v2-btn" disabled={busy || !question.trim()}>
            {busy ? t("w14.f6.thinking") : t("w14.f6.ask")}
          </button>
          {turns.length > 0 && (
            <button type="button" className="v2-btn-secondary" onClick={() => persist([])} disabled={busy}>
              {t("w14.f6.clear")}
            </button>
          )}
        </div>
      </form>
    </PageShell>
  );
}
