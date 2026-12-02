"use client";

// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7 shared chat panel: question box + answer + citations + session sidebar.
// Citation UI adapted from src/app/tools/research/page.tsx (project_name added).
import { useCallback, useEffect, useRef, useState } from "react";
import { fmt, useLang } from "@/i18n";
import {
  askProject,
  askWorkspace,
  getSessionDetail,
  getSessionSummaries,
  type WsAskResponse,
  type WsSessionDetail,
  type WsSessionSummary,
} from "@/lib/workspace";

export type AskMode = { kind: "workspace"; wid: string } | { kind: "project"; wid: string; pid: string };

export function AskPanel({
  mode,
  onAuthError,
  ariaTitleId,
}: {
  mode: AskMode;
  onAuthError: (e: unknown) => boolean;
  ariaTitleId: string;
}) {
  const { t } = useLang();
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<WsAskResponse | null>(null);
  const [activeCitation, setActiveCitation] = useState<number | null>(null);
  const [sessions, setSessions] = useState<WsSessionSummary[] | null>(null);
  const [openSession, setOpenSession] = useState<WsSessionDetail | null>(null);
  const [sessionBusy, setSessionBusy] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const citationRef = useRef<HTMLDivElement | null>(null);

  const loadSessions = useCallback(async () => {
    try {
      const r = await getSessionSummaries(mode.wid, mode.kind === "project" ? mode.pid : undefined);
      setSessions(r.sessions);
    } catch (e) {
      if (!onAuthError(e)) setSessions([]);
    }
  }, [mode, onAuthError]);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  const onAsk = async () => {
    const q = question.trim();
    if (!q || busy) {
      if (!q) setError(t("workspace.questionRequired"));
      return;
    }
    setBusy(true);
    setError(null);
    setResult(null);
    setActiveCitation(null);
    try {
      const r =
        mode.kind === "workspace"
          ? await askWorkspace(mode.wid, q, sessionId ?? undefined)
          : await askProject(mode.wid, mode.pid, q, sessionId ?? undefined);
      setResult(r);
      setSessionId(r.session_id);
      setQuestion("");
      void loadSessions();
    } catch (e) {
      if (!onAuthError(e)) setError(t("workspace.errAsk"));
    } finally {
      setBusy(false);
    }
  };

  const openSessionDetail = async (sid: string) => {
    setSessionBusy(true);
    try {
      const d = await getSessionDetail(sid);
      setOpenSession(d);
      setSessionId(d.id);
      setResult(null);
    } catch (e) {
      if (!onAuthError(e)) setError(t("workspace.errLoad"));
    } finally {
      setSessionBusy(false);
    }
  };

  const newSession = () => {
    setOpenSession(null);
    setSessionId(null);
    setResult(null);
    setError(null);
    setQuestion("");
  };

  const onCitationClick = (i: number) => {
    setActiveCitation((cur) => (cur === i ? null : i));
    requestAnimationFrame(() => citationRef.current?.focus());
  };

  const modeLabel =
    mode.kind === "workspace" ? t("workspace.modeWorkspaceLabel") : t("workspace.modeProjectLabel");

  return (
    <section aria-labelledby={ariaTitleId} className="flex flex-col gap-4">
      <h2 id={ariaTitleId} className="font-semibold">
        {mode.kind === "workspace" ? t("workspace.askTitle") : t("workspace.projectMode")}
      </h2>
      <p className="text-sm text-ink/70">{t("workspace.askHint")}</p>

      <div className="flex flex-col gap-2 sm:flex-row">
        <label htmlFor="ws-ask-question" className="sr-only">
          {t("workspace.askTitle")}
        </label>
        <input
          id="ws-ask-question"
          className="field-input flex-1"
          type="text"
          value={question}
          maxLength={500}
          placeholder={t("workspace.askPlaceholder")}
          disabled={busy}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              void onAsk();
            }
          }}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? "ws-ask-err" : undefined}
        />
        <button className="btn-primary sm:w-fit shrink-0" disabled={busy} onClick={() => void onAsk()}>
          {busy ? t("workspace.asking") : t("workspace.ask")}
        </button>
      </div>
      {error && (
        <p id="ws-ask-err" role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
          {error}
        </p>
      )}

      {result && (
        <div className="card flex flex-col gap-3 p-4">
          <p className="inline-flex w-fit items-center rounded bg-teal-soft px-2 py-0.5 text-xs font-medium text-teal-hover">
            {modeLabel} · {result.mode}
          </p>
          <p className="whitespace-pre-line text-base text-ink">{result.answer}</p>
          {result.citations.length > 0 && (
            <div className="flex flex-col gap-2 border-t border-ink/10 pt-3">
              <h3 className="text-sm font-semibold text-ink/80">{t("workspace.citations")}</h3>
              <ul className="flex flex-col gap-2">
                {result.citations.map((c, i) => (
                  <li key={`${c.file_id}-${c.page}-${c.segment_index}-${i}`}>
                    <button
                      onClick={() => onCitationClick(i)}
                      aria-expanded={activeCitation === i}
                      aria-controls="ws-active-citation"
                      className="card w-full min-h-[44px] px-4 py-3 text-left hover:border-teal/50"
                    >
                      <span className="text-sm font-medium text-teal-hover">
                        [{i + 1}] {c.project_name ?? "—"} · {c.file_name ?? "—"}
                        {c.page !== null ? ` · ${t("topic.year")} ${c.page}` : ""}
                      </span>
                      <span className="mt-1 block truncate text-sm text-ink/70">{c.snippet}</span>
                    </button>
                  </li>
                ))}
              </ul>
              {activeCitation !== null && result.citations[activeCitation] && (
                <div
                  id="ws-active-citation"
                  ref={citationRef}
                  tabIndex={-1}
                  role="region"
                  aria-live="polite"
                  aria-label={`Citation ${activeCitation + 1}`}
                  className="card p-4"
                >
                  <p className="text-xs font-semibold uppercase tracking-wide text-ink/60">
                    {result.citations[activeCitation].project_name} —{" "}
                    {result.citations[activeCitation].file_name}
                  </p>
                  <p className="mt-2 text-base leading-relaxed">
                    <mark className="rounded bg-warnsoft px-1 py-0.5 text-ink">
                      {result.citations[activeCitation].snippet}
                    </mark>
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Session history — visible at every breakpoint (inline, below the ask box) */}
      <div className="flex flex-col gap-2 border-t border-ink/10 pt-4">
        <SessionList
          sessions={sessions}
          loadSessions={loadSessions}
          openSessionDetail={openSessionDetail}
          sessionBusy={sessionBusy}
          openSession={openSession}
        />
      </div>

      <button className="btn-secondary w-fit" onClick={newSession}>
        {t("workspace.newSession")}
      </button>

      {openSession && (
        <div className="card flex flex-col gap-3 p-4" aria-live="polite">
          <p className="text-xs font-semibold uppercase tracking-wide text-ink/60">{openSession.title}</p>
          {openSession.results.map((r, i) => (
            <div key={i} className="flex flex-col gap-1 border-b border-ink/10 pb-3 last:border-b-0 last:pb-0">
              <p className="text-sm font-medium text-ink">{r.question}</p>
              <p className="whitespace-pre-line text-sm text-ink/80">{r.answer}</p>
              {r.citations.length > 0 && (
                <ul className="flex flex-col gap-1">
                  {r.citations.map((c, j) => (
                    <li key={j} className="text-xs text-ink/70">
                      [{j + 1}] {c.project_name ?? "—"} · {c.file_name ?? "—"}
                      {c.page !== null ? ` · page ${c.page}` : ""}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function SessionList({
  sessions,
  loadSessions,
  openSessionDetail,
  sessionBusy,
  openSession,
}: {
  sessions: WsSessionSummary[] | null;
  loadSessions: () => void;
  openSessionDetail: (sid: string) => void;
  sessionBusy: boolean;
  openSession: WsSessionDetail | null;
}) {
  const { t } = useLang();
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-ink/80">{t("workspace.history")}</h3>
        <button className="text-sm text-teal-hover hover:underline" onClick={loadSessions}>
          ↻
        </button>
      </div>
      {sessions === null && <p className="text-sm text-ink/60">{t("common.loading")}</p>}
      {sessions !== null && sessions.length === 0 && (
        <p className="text-sm text-ink/60">{t("workspace.historyEmpty")}</p>
      )}
      {sessions !== null && sessions.length > 0 && (
        <ul className="flex flex-col gap-1">
          {sessions.map((s) => (
            <li key={s.id}>
              <button
                onClick={() => openSessionDetail(s.id)}
                aria-current={openSession?.id === s.id ? "true" : undefined}
                className={`flex min-h-[44px] w-full flex-col items-start rounded px-3 py-2 text-left hover:bg-teal-soft ${
                  openSession?.id === s.id ? "bg-teal-soft" : ""
                }`}
              >
                <span className="truncate text-sm font-medium text-ink">{s.title}</span>
                <span className="text-xs text-ink/60">{fmt(t("workspace.resultCount"), { n: s.result_count })}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {sessionBusy && (
        <p role="status" className="text-sm text-ink/60">
          {t("common.loading")}
        </p>
      )}
    </div>
  );
}
