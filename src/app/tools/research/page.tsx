"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, uploadFile } from "@/lib/api";
import { API_BASE as BASE_URL } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { useT } from "@/i18n/w12b";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import { ACCEPTED_EXTS, MAX_MB, modeLabel, validateFile, validateQuestion } from "./helpers";
import { askErrorMessage } from "./helpers";
import { acceptAttr, loadFiletypes } from "@/lib/accepted";

interface ResearchCitation {
  page: number;
  snippet: string;
  segment_index: number;
}

interface ResearchAnswer {
  answer: string;
  mode: "ilmu" | "extractive";
  citations: ResearchCitation[];
}

export default function ResearchAssistantPage() {
  const router = useRouter();
  const { t: x } = useT();
  const [file, setFile] = useState<File | null>(null);
  const [fileId, setFileId] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [pickError, setPickError] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [questionError, setQuestionError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"upload" | "ask" | null>(null);
  const [busyMsg, setBusyMsg] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);
  const [result, setResult] = useState<ResearchAnswer | null>(null);
  const [activeCitation, setActiveCitation] = useState<number | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const citationRef = useRef<HTMLDivElement | null>(null);
  // M3: allow-list research_ask dari GET /api/filetypes
  const [askExts, setAskExts] = useState<string[]>([]);

  // Guard auth: no token -> login (AppChrome also redirects; this covers direct loads).
  useEffect(() => {
    if (typeof window !== "undefined" && !window.localStorage.getItem("studex-token")) {
      router.replace("/login");
    }
    loadFiletypes()
      .then((b) => setAskExts(b.research_ask))
      .catch(() => {});
  }, [router]);

  const onPick = (f: File | null) => {
    if (!f) return;
    const err = validateFile(f.name, f.size);
    if (err) {
      setPickError(err.message);
      setFile(null);
      setFileId(null);
      setResult(null);
      return;
    }
    setPickError(null);
    setActionError(null);
    setQuestionError(null);
    setResult(null);
    setActiveCitation(null);
    setFile(f);
    setFileId(null);
  };

  const doAsk = async () => {
    if (busy || !file) return;
    const qErr = validateQuestion(question);
    if (qErr) {
      setQuestionError(qErr.message);
      return;
    }
    setQuestionError(null);
    setActionError(null);
    setResult(null);
    setActiveCitation(null);
    setBusy("upload");
    setBusyMsg(x("ra.uploadingDoc"));
    try {
      let id = fileId;
      if (!id) {
        const up = await uploadFile(file);
        id = up.file_id;
        setFileId(id);
      }
      setBusy("ask");
      setBusyMsg(x("ra.searching"));
      const token = window.localStorage.getItem("studex-token");
      const res = await fetch(`${BASE_URL}/api/research/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ file_id: id, question: question.trim() }),
      });
      if (res.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      if (!res.ok) {
        setActionError(askErrorMessage(res.status, await res.text()));
        return;
      }
      setResult((await res.json()) as ResearchAnswer);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setActionError(
        e instanceof Error && e.message
          ? `${x("ra.errReach")} ${e.message}`
          : x("ra.errReach"),
      );
    } finally {
      setBusy(null);
      setBusyMsg("");
    }
  };

  const onCitationClick = (i: number) => {
    setActiveCitation((cur) => (cur === i ? null : i));
    // Move keyboard focus to the expanded snippet so it is discoverable without a mouse.
    requestAnimationFrame(() => {
      citationRef.current?.focus();
    });
  };

  return (
    <PageShell>
      <PageHead eyebrow={x("eyebrow.assistant")} title={x("ra.title")} lead={x("ra.lead")} />

      <section aria-labelledby="upload-heading" className="flex flex-col gap-3">
        <h2 id="upload-heading" className="v2-h3">{x("ra.upload")}</h2>
        <div
          role="button"
          tabIndex={0}
          aria-label={x("ra.drop")}
          aria-describedby="upload-hint"
          className="v2-dropzone"
          data-drag={dragOver}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            onPick(e.dataTransfer.files?.[0] ?? null);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              inputRef.current?.click();
            }
          }}
          onClick={() => inputRef.current?.click()}
        >
          {/* QA-020: input keluar dari div role=button (nested-interactive). */}
          <p className="text-[16px] text-[var(--ink-2)]">{x("ra.drop")}</p>
          <p id="upload-hint" className="v2-meta">{x("pdf.hint", { n: MAX_MB })}</p>
        </div>
        <input
          ref={inputRef}
          id="research-file-input"
          type="file"
          aria-label={x("ra.drop")}
          accept={acceptAttr(askExts.length ? askExts : ACCEPTED_EXTS)}
          className="sr-only"
          onChange={(e) => onPick(e.target.files?.[0] ?? null)}
        />
        {file && (
          <p className="v2-meta" role="status">
            {file.name} ({(file.size / (1024 * 1024)).toFixed(1)} MB)
            {fileId ? ` · ${x("ra.uploaded")}` : ""}
          </p>
        )}
        {pickError && <ErrorBlock message={pickError} />}
      </section>

      <section aria-labelledby="ask-heading" className="flex flex-col gap-3">
        <h2 id="ask-heading" className="v2-h3">{x("ra.ask")}</h2>
        <label htmlFor="research-question" className="v2-label">
          {x("ra.askLabel")}
        </label>
        <div className="flex flex-col gap-2 min-[600px]:flex-row">
          <input
            id="research-question"
            type="text"
            value={question}
            maxLength={500}
            placeholder={x("ra.placeholder")}
            disabled={!file || busy !== null}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                void doAsk();
              }
            }}
            className="v2-input flex-1 !text-[16px]"
            aria-describedby={questionError ? "question-error" : undefined}
            aria-invalid={questionError ? true : undefined}
          />
          <button onClick={() => void doAsk()} disabled={!file || busy !== null} className="v2-btn shrink-0">
            {x("ra.askBtn")}
          </button>
        </div>
        {questionError && (
          <p id="question-error" role="alert" className="text-[14px]" style={{ color: "var(--bad-fg)" }}>
            {questionError}
          </p>
        )}
      </section>

      {busy && (
        <div role="status" aria-busy="true" className="v2-card flex flex-col gap-3 p-5">
          <span className="v2-skeleton block h-[22px] w-[50%]" />
          <span className="v2-skeleton block h-[11px] w-[80%]" />
          <p className="v2-body">{busyMsg}</p>
        </div>
      )}
      {actionError && <ErrorBlock message={actionError} />}

      {!result && !busy && !actionError && (
        <div className="v2-empty p-6">
          <p className="v2-body">{x("ra.noAnswer")}</p>
        </div>
      )}

      {result && (
        <section aria-labelledby="answer-heading" className="flex flex-col gap-3">
          <h2 id="answer-heading" className="v2-h3">{x("ra.answer")}</h2>
          <div className="v2-card flex flex-col gap-3 p-5">
            <p className="v2-badge v2-badge-ok">{modeLabel(result.mode)}</p>
            <p className="whitespace-pre-line text-[16px] leading-[1.6] text-[var(--ink)]">{result.answer}</p>
          </div>

          {result.citations.length > 0 ? (
            <div className="flex flex-col gap-3">
              <h3 className="v2-eyebrow">{x("ra.citations")}</h3>
              <ul className="flex flex-col gap-2">
                {result.citations.map((c, i) => (
                  <li key={`${c.page}-${c.segment_index}-${i}`}>
                    <button
                      onClick={() => onCitationClick(i)}
                      aria-expanded={activeCitation === i}
                      aria-controls="research-active-citation"
                      className="v2-card w-full min-h-[44px] px-4 py-3 text-left transition-colors hover:border-[var(--ink)]"
                    >
                      <span className="v2-meta" style={{ color: "var(--accent)" }}>
                        [{i + 1}] {x("ra.page", { p: c.page, s: c.segment_index })}
                      </span>
                      <span className="mt-1 block truncate text-[16px] text-[var(--ink-2)]">{c.snippet}</span>
                    </button>
                  </li>
                ))}
              </ul>
              {activeCitation !== null && result.citations[activeCitation] && (
                <div
                  id="research-active-citation"
                  ref={citationRef}
                  tabIndex={-1}
                  role="region"
                  aria-live="polite"
                  aria-label={x("ra.cite", { n: activeCitation + 1 })}
                  className="v2-card p-5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
                >
                  <p className="v2-eyebrow">
                    {x("ra.cite", { n: activeCitation + 1 })} — {x("ra.page", { p: result.citations[activeCitation].page, s: result.citations[activeCitation].segment_index })}
                  </p>
                  <p className="mt-2 text-[16px] leading-[1.6]">
                    <mark className="v2-mark">{result.citations[activeCitation].snippet}</mark>
                  </p>
                </div>
              )}
            </div>
          ) : (
            <p className="v2-body">{x("ra.noCite")}</p>
          )}
        </section>
      )}

      <footer className="border-t border-[var(--line)] pt-5">
        <p className="v2-meta">
          {x("ra.foot")}{" "}
          <a href="/library" className="v2-link v2-link-hit">
            {x("pdf.library")}
          </a>
          .
        </p>
      </footer>
    </PageShell>
  );
}
