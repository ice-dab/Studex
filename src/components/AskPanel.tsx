"use client";

// RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
// Wave 7 shared chat panel: question box + answer + citations + session sidebar.
// Citation UI adapted from src/app/tools/research/page.tsx (project_name added).
import { useCallback, useEffect, useRef, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { DeleteAction } from "@/components/m8/DeleteAction";
import { M } from "@/components/m8/copy";
import { useT } from "@/i18n/w12b";
import { splitAnswer } from "@/lib/citationParse";
import { ParsedCitations } from "@/components/project/Bubble";
import { C, tr } from "@/components/project/copy";
import {
  ApiError,
  askProject,
  askWorkspace,
  deleteSession,
  errorKind,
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
  const { t, lang } = useLang();
  const { t: x } = useT();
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
      // M8: chat workspace mulai di sesi "General" (backend membuat otomatis) bila belum memilih sesi lain.
      if (mode.kind === "workspace") {
        const g = r.sessions.find((s) => s.title === "General");
        if (g) setSessionId((cur) => cur ?? g.id);
      }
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
      if (onAuthError(e)) {
        // handled by parent (redirect login)
      } else {
        // M2: kind spesifik -> teks unik per kind (422 validation, 408/504/Abort
        // timeout, fetch gagal offline; selain itu server).
        // RUN_ID=s2ui2-20261207-owl: 400 "no readable input for this project" —
        // project kosong → copy errNoInput, bukan errValidation.
        if (e instanceof ApiError && e.status === 400 && e.detailMessage() === "no readable input for this project") {
          setError(tr(lang, C.errNoInput));
          return;
        }
        const kind = errorKind(e);
        const key =
          kind === "validation" ? "workspace.errValidation"
          : kind === "timeout" ? "workspace.errTimeout"
          : kind === "offline" ? "workspace.errOffline"
          : "workspace.errServer";
        setError(t(key));
      }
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
    setSessionId(null); // sesi baru: pertanyaan berikut membuat sesi baru (bukan General)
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
      <h2 id={ariaTitleId} className="v2-h3">
        {mode.kind === "workspace" ? t("workspace.askTitle") : t("workspace.projectMode")}
      </h2>
      <p className="v2-body">{t("workspace.askHint")}</p>

      <div className="flex flex-col gap-2 sm:flex-row">
        <label htmlFor="ws-ask-question" className="sr-only">
          {t("workspace.askTitle")}
        </label>
        <input
          id="ws-ask-question"
          className="v2-input flex-1"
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
        <button className="v2-btn sm:w-fit shrink-0" disabled={busy} onClick={() => void onAsk()}>
          {busy ? t("workspace.asking") : t("workspace.ask")}
        </button>
      </div>
      {error && (
        <p id="ws-ask-err" role="alert" className="v2-error px-4 py-3">
          {error}
        </p>
      )}

      {result && (
        <div className="v2-card flex flex-col gap-3 p-4">
          {/* M8b-4: buang fence json/Note bocor dari jawaban -> panel citation. */}
          {(() => {
            const parsed = splitAnswer(result.answer);
            return (
              <>
          <div className="flex flex-wrap items-center gap-2">
            <p className="inline-flex w-fit items-center rounded bg-[var(--ok-bg)] px-2 py-0.5 text-xs font-medium text-[var(--accent)]">
              {modeLabel} · {result.mode}
            </p>
            {/* M2: badge jawaban tidak berpadas-kan dokumen user (mode general) */}
            {result.mode === "general" && result.grounded === false && (
              <span className="v2-badge v2-badge-warn inline-flex w-fit items-center rounded border px-2 py-0.5 text-xs font-medium">
                {t("workspace.badgeNotGrounded")}
              </span>
            )}
            {/* M2: mode indicator — jawaban umum / fallback saat degraded */}
            {result.mode === "general" && (
              <span className="v2-meta">
                {result.degraded_reason ? t("workspace.modeFallback") : t("workspace.modeGeneral")}
              </span>
            )}
          </div>
          <p className="whitespace-pre-line text-[16px] text-[var(--ink)]">{parsed.text}</p>
          {/* M8b-4: citation hasil parse blok mentah (fence json/Note bocor). */}
          <ParsedCitations cites={parsed.citations} lang={lang} t={(p) => tr(lang, p)} />
          {/* M2: mode general tanpa degraded = belum ada dokumen (label, bukan error) */}
          {result.mode === "general" && !result.degraded_reason && (
            <p className="v2-error px-4 py-3" role="status">
              {t("workspace.noDocuments")}
            </p>
          )}
          {/* M2: fallback degraded ditandai jelas */}
          {result.mode === "general" && result.degraded_reason === "llm_unavailable" && (
            <p className="v2-error px-4 py-3" role="status">
              {t("workspace.errLlmUnavailable")}
            </p>
          )}
          {/* M2: sumber literature search ringkas — bukan dokumen user */}
          {result.search_results && result.search_results.length > 0 && (
            <div className="flex flex-col gap-2 border-t border-[var(--line-soft)] pt-3">
              <h3 className="v2-eyebrow">{t("workspace.searchSources")}</h3>
              <p className="v2-meta">{t("workspace.searchSourcesHint")}</p>
              <ul className="flex flex-col gap-1">
                {result.search_results.map((s, i) => (
                  <li key={i} className="v2-meta">
                    [{i + 1}] {s.title ?? "—"}
                    {s.doi ? ` · DOI ${s.doi}` : ""}
                    {s.url ? (
                      <>
                        {" · "}
                        <a className="v2-link break-all" href={s.url} target="_blank" rel="noreferrer">
                          {s.url}
                        </a>
                      </>
                    ) : ""}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {result.citations.length > 0 && (
            <div className="flex flex-col gap-2 border-t border-[var(--line-soft)] pt-3">
              <h3 className="v2-eyebrow">{t("workspace.citations")}</h3>
              <ul className="flex flex-col gap-2">
                {result.citations.map((c, i) => (
                  <li key={`${c.file_id}-${c.page}-${c.segment_index}-${i}`}>
                    <button
                      onClick={() => onCitationClick(i)}
                      aria-expanded={activeCitation === i}
                      aria-controls="ws-active-citation"
                      className="v2-card w-full min-h-[44px] px-4 py-3 text-left hover:border-[var(--ink)]"
                    >
                      <span className="text-sm font-medium text-[var(--accent)]">
                        [{i + 1}] {c.project_name ?? "—"} · {c.file_name ?? "—"}
                        {c.page !== null ? ` · ${t("topic.year")} ${c.page}` : ""}
                      </span>
                      <span className="mt-1 block truncate v2-body">{c.snippet}</span>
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
                  aria-label={`${x("ask.cite")} ${activeCitation + 1}`}
                  className="v2-card p-4"
                >
                  <p className="v2-eyebrow">
                    {result.citations[activeCitation].project_name} —{" "}
                    {result.citations[activeCitation].file_name}
                  </p>
                  <p className="mt-2 text-base leading-relaxed">
                    <mark className="v2-mark">
                      {result.citations[activeCitation].snippet}
                    </mark>
                  </p>
                </div>
              )}
            </div>
          )}
              </>
            );
          })()}
        </div>
      )}

      {/* Session history — visible at every breakpoint (inline, below the ask box) */}
      <div className="flex flex-col gap-2 border-t border-[var(--line-soft)] pt-4">
        <SessionList
          sessions={sessions}
          loadSessions={loadSessions}
          openSessionDetail={openSessionDetail}
          sessionBusy={sessionBusy}
          openSession={openSession}
          onDeleted={(sid) => {
            if (sessionId === sid) { setSessionId(null); setOpenSession(null); setResult(null); }
            void loadSessions();
          }}
          onAuthError={onAuthError}
        />
      </div>

      <button className="v2-btn-secondary w-fit" onClick={newSession}>
        {t("workspace.newSession")}
      </button>

      {openSession && (
        <div className="v2-card flex flex-col gap-3 p-4" aria-live="polite">
          <p className="v2-eyebrow">{openSession.title}</p>
          {openSession.results.map((r, i) => (
            <div key={i} className="flex flex-col gap-1 border-b border-[var(--line-soft)] pb-3 last:border-b-0 last:pb-0">
              <p className="text-[16px] font-medium text-[var(--ink)]">{r.question}</p>
              <p className="whitespace-pre-line text-[16px] text-[var(--ink-2)]">{splitAnswer(r.answer).text}</p>
              {r.citations.length > 0 && (
                <ul className="flex flex-col gap-1">
                  {r.citations.map((c, j) => (
                    <li key={j} className="v2-meta">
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
  onDeleted,
  onAuthError,
}: {
  onDeleted: (sid: string) => void;
  onAuthError: (e: unknown) => boolean;
  sessions: WsSessionSummary[] | null;
  loadSessions: () => void;
  openSessionDetail: (sid: string) => void;
  sessionBusy: boolean;
  openSession: WsSessionDetail | null;
}) {
  const { t, lang } = useLang();
  const { t: x } = useT();
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <h3 className="v2-eyebrow">{t("workspace.history")}</h3>
        <button className="v2-hit-sm text-sm text-[var(--accent)] hover:underline" onClick={loadSessions} aria-label={x("ask.refresh")}>
          ↻
        </button>
      </div>
      {sessions === null && <p className="v2-meta">{t("common.loading")}</p>}
      {sessions !== null && sessions.length === 0 && (
        <p className="v2-meta">{t("workspace.historyEmpty")}</p>
      )}
      {sessions !== null && sessions.length > 0 && (
        <ul className="flex flex-col gap-1">
          {sessions.map((s, idx) => (
            <li key={s.id} className="flex items-center gap-1">
              <button
                onClick={() => openSessionDetail(s.id)}
                aria-current={openSession?.id === s.id ? "true" : undefined}
                className={`flex min-h-[44px] min-w-0 flex-1 flex-col items-start rounded px-3 py-2 text-left hover:bg-[var(--hover)] ${
                  openSession?.id === s.id ? "bg-[var(--ok-bg)]" : ""
                }`}
              >
                <span className="max-w-full truncate text-[16px] font-medium text-[var(--ink)]">{s.position ?? idx + 1}. {s.title}</span>
                <span className="v2-meta">{fmt(t("workspace.resultCount"), { n: s.result_count })}</span>
              </button>
              {s.title !== "General" && (
                <DeleteAction
                  lang={lang} label={`${lang === "en" ? M.sessDel[0] : M.sessDel[1]}: ${s.title}`} title={M.delSessT} body={M.delSessB}
                  run={() => deleteSession(s.id)} onDone={() => onDeleted(s.id)} onAuthError={onAuthError}
                />
              )}
            </li>
          ))}
        </ul>
      )}
      {sessionBusy && (
        <p role="status" className="v2-meta">
          {t("common.loading")}
        </p>
      )}
    </div>
  );
}
