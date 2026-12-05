"use client";

import { useEffect, useState } from "react";
import { ApiError, chatPdf, translatePdf } from "@/lib/api";
import type { ChatPdfResponse, Citation } from "@/lib/api";
import { clearSession } from "@/lib/auth";

interface Props {
  fileId: string | null;
  onGoToPage: (page: number) => void;
}

export function AiPanel({ fileId, onGoToPage }: Props) {
  const [question, setQuestion] = useState("");
  const [chat, setChat] = useState<ChatPdfResponse | null>(null);
  const [chatBusy, setChatBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [direction, setDirection] = useState<"en_id" | "id_en">("en_id");
  const [page, setPage] = useState("1");
  const [translation, setTranslation] = useState<string | null>(null);
  const [transBusy, setTransBusy] = useState(false);
  const [snippet, setSnippet] = useState<Citation | null>(null);

  useEffect(() => {
    setChat(null);
    setTranslation(null);
    setSnippet(null);
    setError(null);
  }, [fileId]);

  const handleErr = (e: unknown) => {
    if (e instanceof ApiError && e.status === 401) {
      clearSession();
      window.location.href = "/login";
      return true;
    }
    setError(e instanceof Error ? e.message : "Request failed. Please try again.");
    return false;
  };

  const ask = async (opts?: { action?: "eli5" }) => {
    if (!fileId) return;
    setChatBusy(true);
    setError(null);
    try {
      const body = opts?.action
        ? { question: "ELI5", action: "eli5" as const, page: Number(page) || 1 }
        : { question };
      const r = await chatPdf(fileId, body);
      setChat(r);
      setSnippet(r.citations[0] ?? null);
    } catch (e) {
      handleErr(e);
    } finally {
      setChatBusy(false);
    }
  };

  const doTranslate = async () => {
    if (!fileId) return;
    setTransBusy(true);
    setError(null);
    try {
      const r = await translatePdf(fileId, direction, Number(page) || undefined);
      setTranslation(r.translation);
    } catch (e) {
      handleErr(e);
    } finally {
      setTransBusy(false);
    }
  };

  if (!fileId) {
    return (
      <section aria-labelledby="ai-heading" className="card p-4">
        <h2 id="ai-heading" className="font-semibold">
          AI Panel
        </h2>
        <p className="mt-2 text-sm text-ink/70">Select or upload a PDF to chat, translate, or simplify.</p>
      </section>
    );
  }

  return (
    <section aria-labelledby="ai-heading" className="card flex flex-col gap-4 p-4">
      <h2 id="ai-heading" className="font-semibold">
        AI Panel
      </h2>

      <form
        className="flex flex-col gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (question.trim()) void ask();
        }}
      >
        <label htmlFor="chat-question" className="text-sm font-medium">
          Ask this PDF
        </label>
        <textarea
          id="chat-question"
          className="field-input"
          rows={2}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="What does this paper conclude?"
        />
        <div className="flex flex-wrap gap-2">
          <button type="submit" className="btn-primary" disabled={chatBusy}>
            Ask
          </button>
          <button type="button" className="btn-secondary" disabled={chatBusy} onClick={() => void ask({ action: "eli5" })}>
            ELI5 page {page}
          </button>
        </div>
      </form>

      {chatBusy && (
        <p role="status" aria-busy="true" className="text-sm text-ink/70">
          Thinking…
        </p>
      )}
      {chat && (
        <div className="flex flex-col gap-2 border-t border-ink/10 pt-3">
          <h3 className="text-sm font-semibold">Answer</h3>
          <p className="text-sm leading-relaxed">{chat.answer}</p>
          <div className="flex flex-wrap gap-2">
            {chat.citations.map((c, i) => (
              <button
                key={i}
                className="rounded-full bg-teal-soft px-3 py-1 text-xs font-medium text-teal-hover hover:underline"
                onClick={() => {
                  setSnippet(c);
                  onGoToPage(c.page);
                }}
                title={c.text.slice(0, 120)}
              >
                Page {c.page}
              </button>
            ))}
          </div>
          {snippet && (
            <div className="rounded border border-ink/10 bg-ink/5 p-3">
              <p className="text-xs font-semibold text-ink/70">Page {snippet.page} snippet</p>
              <p className="mt-1 text-sm leading-relaxed">{snippet.text}</p>
            </div>
          )}
        </div>
      )}

      <div className="flex flex-col gap-2 border-t border-ink/10 pt-3">
        <div className="flex flex-wrap items-end gap-3">
          <label className="field-label">
            Direction
            <select
              className="field-input"
              value={direction}
              onChange={(e) => setDirection(e.target.value as typeof direction)}
              aria-label="Translation direction"
            >
              <option value="en_id">English → Indonesian</option>
              <option value="id_en">Indonesian → English</option>
            </select>
          </label>
          <label className="field-label">
            Page
            <input
              className="field-input w-20"
              value={page}
              onChange={(e) => setPage(e.target.value)}
              aria-label="Page number"
              inputMode="numeric"
            />
          </label>
          <button className="btn-secondary" disabled={transBusy} onClick={() => void doTranslate()}>
            Translate
          </button>
        </div>
        {transBusy && (
          <p role="status" aria-busy="true" className="text-sm text-ink/70">
            Translating…
          </p>
        )}
        {translation && (
          <div className="rounded border border-ink/10 bg-ink/5 p-3">
            <h3 className="text-sm font-semibold">Translation (page {page})</h3>
            <p className="mt-1 whitespace-pre-wrap text-sm leading-relaxed">{translation}</p>
          </div>
        )}
      </div>

      {error && (
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-3 py-2 text-sm text-bad">
          {error}
        </p>
      )}
    </section>
  );
}
