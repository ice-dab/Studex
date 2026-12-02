"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, uploadFile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { ACCEPTED_EXTS, MAX_MB, modeLabel, validateFile, validateQuestion } from "./helpers";
import { askErrorMessage } from "./helpers";

const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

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

  // Guard auth: no token -> login (AppShell also redirects; this covers direct loads).
  useEffect(() => {
    if (typeof window !== "undefined" && !window.localStorage.getItem("studex-token")) {
      router.replace("/login");
    }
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
    setBusyMsg("Uploading document…");
    try {
      let id = fileId;
      if (!id) {
        const up = await uploadFile(file);
        id = up.file_id;
        setFileId(id);
      }
      setBusy("ask");
      setBusyMsg("Searching your document…");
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
          ? `Could not reach the research service. ${e.message}`
          : "Could not reach the research service. Please try again.",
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
    <AppShell>
      <div className="flex flex-col gap-6">
        <h1 className="font-serif text-2xl font-bold">Research Assistant</h1>
        <p className="text-sm text-ink/70">
          Upload a document, ask a question, and get an answer with citations to the exact page and
          segment it came from.
        </p>

        <section aria-labelledby="upload-heading" className="flex flex-col gap-2">
          <h2 id="upload-heading" className="font-semibold">
            Upload a document
          </h2>
          <div
            role="button"
            tabIndex={0}
            aria-label={`Upload a PDF, Markdown, text, or Word file (max ${MAX_MB}MB)`}
            aria-describedby="upload-hint"
            className={`card flex flex-col items-center gap-2 p-6 text-center ${
              dragOver ? "border-teal bg-teal-soft" : ""
            }`}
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
            <p className="text-sm text-ink/70">
              Drop a document here or click to browse, then ask a question about it.
            </p>
            <p id="upload-hint" className="text-xs text-ink/60">
              pdf, md, txt, docx · max {MAX_MB}MB
            </p>
            <input
              ref={inputRef}
              id="research-file-input"
              type="file"
              accept={ACCEPTED_EXTS.map((e) => `.${e}`).join(",")}
              className="sr-only"
              onChange={(e) => onPick(e.target.files?.[0] ?? null)}
            />
          </div>
          {file && (
            <p className="text-sm text-ink/70" role="status">
              {file.name} ({(file.size / (1024 * 1024)).toFixed(1)} MB)
              {fileId ? " · uploaded" : ""}
            </p>
          )}
          {pickError && (
            <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
              {pickError}
            </p>
          )}
        </section>

        <section aria-labelledby="ask-heading" className="flex flex-col gap-3">
          <h2 id="ask-heading" className="font-semibold">
            Ask a question
          </h2>
          <label htmlFor="research-question" className="text-sm text-ink/70">
            What do you want to know from this document?
          </label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <input
              id="research-question"
              type="text"
              value={question}
              maxLength={500}
              placeholder="e.g. What method does the paper use?"
              disabled={!file || busy !== null}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  void doAsk();
                }
              }}
              className="field-input flex-1"
              aria-describedby={questionError ? "question-error" : undefined}
              aria-invalid={questionError ? true : undefined}
            />
            <button
              onClick={() => void doAsk()}
              disabled={!file || busy !== null}
              className="btn-primary sm:w-fit shrink-0"
            >
              Ask
            </button>
          </div>
          {questionError && (
            <p id="question-error" role="alert" className="text-sm text-bad">
              {questionError}
            </p>
          )}
        </section>

        {busy && (
          <p role="status" aria-busy="true" className="text-sm text-ink/70">
            {busyMsg}
          </p>
        )}
        {actionError && (
          <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
            {actionError}
          </p>
        )}

        {result && (
          <section aria-labelledby="answer-heading" className="flex flex-col gap-3">
            <h2 id="answer-heading" className="font-semibold">
              Answer
            </h2>
            <div className="card flex flex-col gap-3 p-4">
              <p className="inline-flex w-fit items-center rounded bg-teal-soft px-2 py-0.5 text-xs font-medium text-teal-hover">
                {modeLabel(result.mode)}
              </p>
              <p className="whitespace-pre-line text-base text-ink">{result.answer}</p>
            </div>

            {result.citations.length > 0 ? (
              <div className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold text-ink/80">Citations — click one to view the highlighted snippet</h3>
                <ul className="flex flex-col gap-2">
                  {result.citations.map((c, i) => (
                    <li key={`${c.page}-${c.segment_index}-${i}`}>
                      <button
                        onClick={() => onCitationClick(i)}
                        aria-expanded={activeCitation === i}
                        aria-controls="research-active-citation"
                        className="card w-full min-h-[44px] px-4 py-3 text-left hover:border-teal/50"
                      >
                        <span className="text-sm font-medium text-teal-hover">
                          [{i + 1}] Page {c.page} · segment {c.segment_index}
                        </span>
                        <span className="mt-1 block truncate text-sm text-ink/70">{c.snippet}</span>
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
                    aria-label={`Citation ${activeCitation + 1} snippet`}
                    className="card p-4"
                  >
                    <p className="text-xs font-semibold uppercase tracking-wide text-ink/60">
                      Citation {activeCitation + 1} — page {result.citations[activeCitation].page}, segment{" "}
                      {result.citations[activeCitation].segment_index}
                    </p>
                    <p className="mt-2 text-base leading-relaxed">
                      <mark className="rounded bg-warnsoft px-1 py-0.5 text-ink">
                        {result.citations[activeCitation].snippet}
                      </mark>
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-sm text-ink/60">No citations were returned for this answer.</p>
            )}
          </section>
        )}

        <footer className="mt-2 border-t border-ink/10 pt-4">
          <p className="text-xs text-ink/60">
            Answers are grounded in your uploaded document only. Files you upload also appear in{" "}
            <a href="/library" className="text-teal-hover underline">
              My Library
            </a>
            .
          </p>
        </footer>
      </div>
    </AppShell>
  );
}
