"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7b+d: kolom tengah. Header (breadcrumb, judul serif, menu ...), thread / empty state,
// composer dengan dropdown mode (Chat | Literature Search | Research Assistant | Research Advisor).
// Backend dipertahankan: askProject, searchPapers+savePaperToProject, /api/research/ask, evaluateAdvisor.
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { DeleteAction } from "@/components/m8/DeleteAction";
import { M as M8, tr as tr8 } from "@/components/m8/copy";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { ApiError } from "@/lib/api";
import { searchPapers } from "@/services/search";
import type { Paper } from "@/lib/types";
import {
  askProject, deleteProject, deleteSession, errorKind, evaluateAdvisor, getSessionDetail, getSessionSummaries, renameProject, savePaperToProject,
  type WsSessionSummary,
} from "@/lib/workspace";
import { askDocument } from "./api";
import { Bubble, MODE_HINT, MODE_LABEL, type Msg, type SaveState } from "./Bubble";
import { ThinkingIndicator } from "@/components/ThinkingIndicator";
import { MODES, eligibleDocs, needsDoc, needsText, type Mode } from "./logic";
import { useProject } from "./ProjectShell";
import { C, tr, type Pair } from "./copy";
import { S } from "./sourcesCopy";
import { SourcesDialog } from "./SourcesDialog";
import type { SourcesState } from "@/lib/sourcesAdapter";
import { askRelevance } from "@/lib/relevanceAdapter";
import type { useUploads } from "./useUploads";

// M8b R3 poin 21: chat "relevan kah: <judul/link>" -> pertanyaan relevansi.
// Pola: awalan "relevan kah"/"relevankah"/"is this relevant"/"relevant?" (ci las, ms).
const RELEVANCE_Q = /^\s*(relevan\s*kah|relevankah|adakah\s+ini\s+relevan|is\s+this\s+relevant|relevant\s*\?)\s*[:\-]?\s*/i;
export function parseRelevanceQuestion(q: string): string | null {
  const m = q.match(RELEVANCE_Q);
  if (!m) return null;
  const rest = q.slice(m[0].length).trim();
  return rest.length > 2 ? rest : null;
}

// M8b R3 B8: chat mengandung URL -> indikator "membaca halaman…" + blok ingest.
const URL_RE = /https?:\/\/\S+/i;
export function firstUrl(q: string): string | null {
  const m = q.match(URL_RE);
  return m ? m[0] : null;
}

let seq = 0;
const nid = () => ++seq;
const ICON_BTN = "flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-sm)] text-[var(--ink)] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]";
const FOCUS_BTN = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";
const MENU_ROW = "flex min-h-[44px] w-full items-center rounded-[var(--radius-sm)] px-3 text-left text-[16px] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]";

export interface Preset { mode: Mode; text: string; n: number; docId?: string }

/* Contoh prompt empty-state (klik-able → isi composer). */
const EXAMPLE_PROMPTS: { pair: Pair; mode: Mode }[] = [
  { pair: C.chip1, mode: "chat" },
  { pair: C.chip2, mode: "literature" },
  { pair: C.chip3, mode: "chat" },
];

export function ChatPane({
  onAttach, attachBusy, preset, onOpenSources, sources,
}: {
  onAttach: (files: FileList | null) => void; attachBusy: boolean; preset: Preset | null;
  onOpenSources: () => void;
  sources: SourcesState;
}) {
  const { lang, wid, pid, scope, workspace, project, documents, error, reload, setProject, onAuthError, reloadProjects, openMenu: openSidebar } = useProject();
  const openSources = onOpenSources;
  const t = (p: Pair) => tr(lang, p);
  const router = useRouter();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [mode, setMode] = useState<Mode>("chat");
  const [modeOpen, setModeOpen] = useState(false);
  const [text, setText] = useState("");
  const [docId, setDocId] = useState("");
  const [busy, setBusy] = useState(false);
  const [fieldErr, setFieldErr] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [sessions, setSessions] = useState<WsSessionSummary[] | null>(null);
  const [renaming, setRenaming] = useState(false);
  const [renameVal, setRenameVal] = useState("");
  const [renameErr, setRenameErr] = useState<string | null>(null);
  const [saved, setSaved] = useState<Record<string, SaveState>>({});
  const endRef = useRef<HTMLDivElement>(null);
  const taRef = useRef<HTMLTextAreaElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const modeBtnRef = useRef<HTMLButtonElement>(null);
  const uid = useId();

  const eligible = eligibleDocs(documents ?? [], mode);
  const docMissing = needsDoc(mode) && !eligible.some((d) => d.id === docId);

  useEffect(() => { setMsgs([]); setSessionId(null); setText(""); setFieldErr(null); setSaved({}); }, [pid]);
  useEffect(() => {
    if (!preset) return;
    setMode(preset.mode);
    setText(preset.text);
    if (preset.docId) setDocId(preset.docId);
    setFieldErr(null);
    taRef.current?.focus();
  }, [preset]);
  useEffect(() => {
    if (needsDoc(mode) && !eligible.some((d) => d.id === docId)) setDocId(eligible[0]?.id ?? "");
  }, [mode, documents]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    endRef.current?.scrollIntoView({ block: "end", behavior: calm ? "auto" : "smooth" });
  }, [msgs, busy]);
  useEffect(() => {
    const el = taRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [text, mode]);

  const failMsg = useCallback((e: unknown): string => {
    if (e instanceof ApiError && (e.status === 403 || e.status === 404)) return tr(lang, C.errDoc);
    if (e instanceof ApiError && e.status === 400) return tr(lang, mode === "chat" || mode === "literature" ? C.errInput : C.errDoc);
    const k = errorKind(e);
    if (k === "validation") return tr(lang, C.errInput);
    if (k === "timeout") return tr(lang, C.errTimeout);
    if (k === "offline") return tr(lang, C.errOffline);
    return tr(lang, C.errServer);
  }, [lang, mode]);

  const submit = async () => {
    if (busy) return;
    const q = text.trim();
    if (needsText(mode) && !q) { setFieldErr(t(C.questionRequired)); taRef.current?.focus(); return; }
    if (needsDoc(mode) && docMissing) { setFieldErr(t(C.noEligible)); return; }
    setFieldErr(null);
    setBusy(true);
    const docName = documents?.find((d) => d.id === docId)?.name ?? "";
    setMsgs((m) => [...m, { id: nid(), kind: "user", text: needsText(mode) ? q : `${t(C.runCheck)}: ${docName}`, mode }]);
    if (needsText(mode)) setText("");
    try {
      // M8b R3 poin 21: "relevan kah: <judul/link>" -> tanya relevansi (bukan askProject).
      const relRef = mode === "chat" ? parseRelevanceQuestion(q) : null;
      if (mode === "chat" && relRef) {
        const relTopic = [
          scope === "project" ? project?.name : workspace?.name,
          (documents ?? []).slice(0, 2).map((d) => d.name).join(", "),
        ].filter(Boolean).join(" · ") || relRef;
        try {
          const r = await askRelevance({ reference: relRef, topic: relTopic }, onAuthError);
          setMsgs((m) => [...m, { id: nid(), kind: "relevance", res: r, reference: relRef }]);
        } catch (e) {
          if (!onAuthError(e)) setMsgs((m) => [...m, { id: nid(), kind: "error", text: failMsg(e) }]);
        }
        return;
      }
      // M8b R3 B8: chat mengandung URL -> indikator "membaca halaman…".
      const url = mode === "chat" ? firstUrl(q) : null;
      if (url) setMsgs((m) => [...m, { id: nid(), kind: "chatreading" }]);
      if (mode === "chat") {
        const r = await askProject(wid, pid, q, sessionId ?? undefined);
        setSessionId(r.session_id);
        const ingest = r.web_ingest ? { url: r.web_ingest.url, title: r.web_ingest.title, quote: r.web_ingest.quote } : undefined;
        setMsgs((m) => [...m.filter((x) => x.kind !== "chatreading"), { id: nid(), kind: "chat", res: r, ingest }]);
      } else if (mode === "literature") {
        const r = await searchPapers(q);
        setMsgs((m) => [...m, { id: nid(), kind: "lit", query: q, papers: r.results, source_errors: r.source_errors }]);
      } else if (mode === "assistant") {
        const r = await askDocument(docId, q);
        setMsgs((m) => [...m, { id: nid(), kind: "assist", res: r, doc: docName }]);
      } else {
        const r = await evaluateAdvisor(docId);
        setMsgs((m) => [...m, { id: nid(), kind: "adv", res: r, doc: docName }]);
      }
    } catch (e) {
      if (!onAuthError(e)) setMsgs((m) => [...m, { id: nid(), kind: "error", text: failMsg(e) }]);
    } finally {
      setBusy(false);
    }
  };

  const savePaper = async (p: Paper) => {
    setSaved((s) => ({ ...s, [p.id]: "saving" }));
    try {
      const lines = [
        `Title: ${p.title}`,
        p.authors.length ? `Authors: ${p.authors.join(", ")}` : null,
        p.year ? `Year: ${p.year}` : null,
        p.doi ? `DOI: ${p.doi}` : null,
        p.source_url ? `URL: ${p.source_url}` : null,
      ].filter(Boolean);
      await savePaperToProject(pid, {
        title: p.title, text: lines.join("\n"), authors: p.authors, year: p.year ?? undefined,
        url: p.source_url ?? (p.doi ? `https://doi.org/${p.doi}` : undefined),
      });
      setSaved((s) => ({ ...s, [p.id]: "saved" }));
      void reload();
    } catch (e) {
      if (!onAuthError(e)) setSaved((s) => ({ ...s, [p.id]: "error" }));
    }
  };

  const newSession = () => { setMsgs([]); setSessionId(null); setText(""); setFieldErr(null); setMenuOpen(false); };
  const toggleMenu = () => {
    const next = !menuOpen;
    setMenuOpen(next);
    if (next) {
      setSessions(null);
      getSessionSummaries(wid, pid).then((r) => setSessions(r.sessions)).catch((e) => { if (!onAuthError(e)) setSessions([]); });
    }
  };
  const openSession = async (sid: string) => {
    setMenuOpen(false);
    try {
      const d = await getSessionDetail(sid);
      setSessionId(d.id);
      setMsgs(d.results.map((r): Msg => ({ id: nid(), kind: "history", q: r.question, a: r.answer })));
    } catch (e) {
      if (!onAuthError(e)) setMsgs([{ id: nid(), kind: "error", text: t(C.errServer) }]);
    }
  };
  const submitRename = async () => {
    const name = renameVal.trim();
    if (!name) { setRenameErr(t(C.nameRequired)); return; }
    try {
      const p = await renameProject(wid, pid, name);
      setProject(p);
      reloadProjects();
      setRenaming(false);
      setRenameErr(null);
    } catch (e) {
      if (!onAuthError(e)) setRenameErr(t(C.renameFail));
    }
  };

  const title = project?.name ?? "";
  const placeholder = mode === "literature" ? t(C.phLit) : mode === "assistant" ? t(C.phAsst) : t(C.ph);

  return (
    <section aria-label={title || t(C.loading)} className="flex min-h-0 min-w-0 flex-1 flex-col">
      {/* QA-027: header responsif — di <768 tombol Sources tampil ikon-saja
          (label sr-only) supaya blok judul dapat lebar penuh; tombol aksi
          tetap >=44px. Judul truncate di batas kata (min-w-0 + truncate). */}
      <header className="flex items-start gap-2 border-b border-[var(--line)] px-4 py-4 sm:px-6">
        <button type="button" onClick={openSidebar} aria-label={t(C.menu)} className={`${ICON_BTN} md:hidden`}>
          <V2Icon name="menu" size={20} strokeWidth={1.8} />
        </button>
        <div className="min-w-0 flex-1">
          <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-1.5 text-[14px] text-[var(--muted)]">
            <Link href="/library" className="inline-flex min-h-[44px] items-center hover:text-[var(--ink)] hover:underline">{t(C.library)}</Link>
            <span aria-hidden="true">›</span>
            <Link href={`/workspace/${wid}`} className="inline-flex min-h-[44px] max-w-[60vw] items-center truncate hover:text-[var(--ink)] hover:underline">{workspace?.name ?? "…"}</Link>
          </nav>
          {renaming ? (
            <div className="mt-2 flex flex-col gap-2 sm:flex-row sm:items-center">
              <label htmlFor={`${uid}-rn`} className="sr-only">{t(C.nameLabel)}</label>
              <input
                id={`${uid}-rn`} className="v2-input flex-1 !text-[16px]" value={renameVal} maxLength={200} autoFocus
                aria-invalid={renameErr ? true : undefined} aria-describedby={renameErr ? `${uid}-rne` : undefined}
                onChange={(e) => setRenameVal(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") void submitRename(); if (e.key === "Escape") setRenaming(false); }}
              />
              <button type="button" className="v2-btn" onClick={() => void submitRename()}>{t(C.save)}</button>
              <button type="button" className="v2-btn-secondary" onClick={() => { setRenaming(false); setRenameErr(null); }}>{t(C.cancel)}</button>
            </div>
          ) : scope === "workspace" ? (
            /* M8b-FE: scope workspace = General chat. `project` TIDAK PERNAH di-set
               oleh ProjectShell (payload General mock/backend tidak berbentuk project),
               jadi skeleton judul lama tergantung selamanya = tampak "sedang loading".
               Empty-state selesai: h1 langsung pakai nama workspace, tanpa skeleton. */
            <>
              <h1 className="mt-1 font-[family-name:var(--font-serif-v2)] text-[28px] font-normal leading-tight tracking-[-0.01em] text-[var(--ink)] [overflow-wrap:anywhere] sm:text-[36px]">{workspace?.name ?? "…"}</h1>
              <p className="mt-1 text-[16px] text-[var(--ink-2)]">{t(C.subtitleGeneral)}</p>
            </>
          ) : (
            <>
              {project ? (
                /* QA-027: truncate dgn ellipsis di batas kata (bukan pecah tengah
                   kata via overflow-wrap:anywhere). min-w-0 wajib agar flex shrink. */
                <h1 className="mt-1 min-w-0 truncate font-[family-name:var(--font-serif-v2)] text-[28px] font-normal leading-tight tracking-[-0.01em] text-[var(--ink)] sm:text-[36px]" title={title}>{title}</h1>
              ) : (
                <span className="v2-skeleton mt-2 block h-9 w-56" />
              )}
              <p className="mt-1 truncate text-[16px] text-[var(--ink-2)]">{t(C.subtitle)}</p>
            </>
          )}
          {renameErr && <p id={`${uid}-rne`} role="alert" className="v2-error mt-2 px-3 py-2 text-[16px]">{renameErr}</p>}
        </div>
        <div className="relative flex shrink-0 items-center gap-1">
          <button type="button" onClick={toggleMenu} aria-haspopup="menu" aria-expanded={menuOpen} aria-label={t(C.more)} className={ICON_BTN}>
            <span aria-hidden="true" className="text-[22px] leading-none">⋯</span>
          </button>
          {/* M8b poin 17: tombol "Sources (n)" menggantikan kolom Resources permanen.
              QA-027: di <768 label jadi sr-only (ikon + angka) supaya judul
              tidak terdesak ke ~113px di 390px. */}
          <button
            type="button" onClick={openSources} aria-haspopup="dialog" data-testid="chat-sources-btn"
            aria-label={`${t(S.sourcesBtn)}${documents ? ` (${documents.length})` : ""}`}
            className={`flex min-h-[44px] shrink-0 items-center gap-2 rounded-[var(--radius-sm)] border border-[var(--line)] bg-[var(--surface)] px-3 text-[16px] font-medium text-[var(--ink)] hover:border-[var(--ink)] ${FOCUS_BTN}`}
          >
            <V2Icon name="book" size={18} strokeWidth={1.6} className="text-[var(--accent)]" />
            <span aria-hidden="true" className="hidden sm:inline">{t(S.sourcesBtn)}{documents ? ` (${documents.length})` : ""}</span>
            <span aria-hidden="true" className="sm:hidden">{documents ? documents.length : "0"}</span>
          </button>
          {menuOpen && (
            <div role="menu" aria-label={t(C.more)} className="absolute right-0 top-12 z-30 w-[300px] max-w-[85vw] rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-2" onKeyDown={(e) => { if (e.key === "Escape") setMenuOpen(false); }}>
              <button role="menuitem" type="button" className={MENU_ROW} onClick={() => { setRenameVal(project?.name ?? ""); setRenaming(true); setMenuOpen(false); }}>{t(C.rename)}</button>
              <button role="menuitem" type="button" className={MENU_ROW} onClick={newSession}>{t(C.newSession)}</button>
              <div className="flex" role="none">
                <DeleteAction
                  lang={lang} withText label={tr8(lang, M8.projDel)} title={M8.delProjT} body={M8.delProjB}
                  run={() => deleteProject(wid, pid)} onAuthError={onAuthError}
                  onDone={() => { reloadProjects(); router.replace(`/workspace/${wid}`); }}
                />
              </div>
              <p className="mt-1 border-t border-[var(--line-soft)] px-3 pb-1 pt-3 text-[14px] text-[var(--muted)]">{t(C.sessions)}</p>
              {sessions === null && <p role="status" className="px-3 py-2 text-[14px] text-[var(--muted)]">{t(C.loading)}</p>}
              {sessions?.length === 0 && <p className="px-3 py-2 text-[14px] text-[var(--muted)]">{t(C.sessionsEmpty)}</p>}
              <ul className="max-h-[220px] overflow-y-auto">
                {sessions?.map((s) => (
                  <li key={s.id} className="flex items-center gap-1">
                    <button role="menuitem" type="button" onClick={() => void openSession(s.id)} className={`${MENU_ROW} min-w-0 flex-1`}><span className="truncate">{s.position ?? "·"}. {s.title}</span></button>
                    <DeleteAction
                      lang={lang} label={`${tr8(lang, M8.sessDel)}: ${s.title}`} title={M8.delSessT} body={M8.delSessB}
                      run={() => deleteSession(s.id)} onAuthError={onAuthError}
                      onDone={() => { if (sessionId === s.id) newSession(); setSessions((cur) => cur?.filter((x) => x.id !== s.id) ?? cur); }}
                    />
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-6 sm:px-6">
        <div className="mx-auto flex w-full max-w-[760px] flex-col gap-5" aria-live="polite">
          {error && (
            <div role="alert" className="v2-error flex flex-col gap-3 px-4 py-4 text-[16px]">
              {t(error === "notFound" ? C.notFound : C.loadErr)}
              <button type="button" className="v2-btn-secondary w-fit" onClick={() => void reload()}>{t(C.retry)}</button>
            </div>
          )}
          {!error && msgs.length === 0 && (
            <div className="flex flex-col items-center gap-4 px-2 py-8 text-center">
              <span aria-hidden="true" className="flex h-14 w-14 items-center justify-center rounded-full bg-[var(--ok-bg)] text-[var(--accent)]"><V2Icon name="doc" size={26} strokeWidth={1.5} /></span>
              {/* FIXER: wrap (bukan truncate) — "Welcome to <judul>" panjang tidak terpotong. */}
              <h2 className="max-w-[560px] font-[family-name:var(--font-serif-v2)] text-[26px] font-normal leading-tight text-[var(--ink)] [overflow-wrap:anywhere]">
                {scope === "workspace" ? `${t(C.welcome)} ${workspace?.name ?? "…"}` : `${t(C.welcome)} ${title || "…"}`}
              </h2>
              <p className="max-w-[460px] text-[16px] text-[var(--ink-2)]">{t(C.welcomeSubGeneral)}</p>
              <p className="mt-2 text-[14px] text-[var(--muted)]">{t(C.tryAsking)}</p>
              <ul className="flex w-full max-w-[520px] flex-col gap-2">
                {EXAMPLE_PROMPTS.map(({ pair, mode: m }) => (
                  <li key={pair[0]}>
                    <button type="button" onClick={() => { setMode(m); setText(t(pair)); setFieldErr(null); taRef.current?.focus(); }} className="flex min-h-[44px] w-full items-center rounded-[var(--radius-sm)] border border-[var(--line)] bg-[var(--surface)] px-4 py-2 text-left text-[16px] text-[var(--ink)] transition-colors hover:border-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]">{t(pair)}</button>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {msgs.map((m) => <Bubble key={m.id} m={m} lang={lang} saved={saved} onSave={savePaper} onOpenSources={openSources} />)}
          {/* M8b-4: skeleton -> ThinkingIndicator (label bertahap, a11y). */}
          {busy && (
            <ThinkingIndicator
              lang={lang}
              stage={mode === "literature" ? "stSearchSources" : mode === "assistant" ? "stSearching" : undefined}
              dotsLabel={t(C.sending)}
            />
          )}
          <div ref={endRef} />
        </div>
      </div>

      <div className="border-t border-[var(--line)] bg-[var(--bg)] px-4 pb-4 pt-3 sm:px-6">
        <div className="mx-auto w-full max-w-[760px]">
          {needsDoc(mode) && (
            <div className="mb-2 flex flex-col gap-1">
              <label htmlFor={`${uid}-doc`} className="text-[14px] text-[var(--muted)]">{t(C.docLabel)}</label>
              {eligible.length === 0 ? (
                <p className="v2-empty px-3 py-2 text-[16px] text-[var(--ink-2)]">{t(C.noEligible)}</p>
              ) : (
                <select id={`${uid}-doc`} value={docId} onChange={(e) => setDocId(e.target.value)} className="min-h-[44px] w-full rounded-[var(--radius-sm)] border border-[var(--field-line)] bg-[var(--surface)] px-3 text-[16px] text-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]">
                  {eligible.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              )}
            </div>
          )}
          {mode === "advisor" && <p className="mb-2 text-[14px] text-[var(--muted)]">{t(C.advNote)}</p>}
          <div className="flex items-end gap-2 rounded-[var(--radius-md)] border border-[var(--field-line)] bg-[var(--surface)] p-2 focus-within:border-[var(--accent)]">
            <div className="relative shrink-0">
              <button
                ref={modeBtnRef} type="button" aria-haspopup="listbox" aria-expanded={modeOpen}
                aria-label={`${t(C.mode)}: ${t(MODE_LABEL[mode])}`} onClick={() => setModeOpen((o) => !o)}
                onKeyDown={(e) => { if (e.key === "Escape") setModeOpen(false); }}
                className="flex min-h-[44px] items-center gap-2 rounded-[var(--radius-sm)] border border-[var(--line)] bg-[var(--bg)] px-3 text-[16px] text-[var(--ink)] hover:border-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]"
              >
                <span className="max-w-[8rem] truncate">{t(MODE_LABEL[mode])}</span>
                <V2Icon name="chevron" size={14} />
              </button>
              {modeOpen && (
                <ul role="listbox" aria-label={t(C.mode)} className="absolute bottom-[52px] left-0 z-30 w-[290px] max-w-[80vw] rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-1.5">
                  {MODES.map((k) => (
                    <li key={k} role="option" aria-selected={k === mode}>
                      <button
                        type="button" autoFocus={k === mode}
                        onClick={() => { setMode(k); setModeOpen(false); setFieldErr(null); modeBtnRef.current?.focus(); }}
                        onKeyDown={(e) => { if (e.key === "Escape") { setModeOpen(false); modeBtnRef.current?.focus(); } }}
                        className={`flex min-h-[44px] w-full flex-col items-start justify-center rounded-[var(--radius-sm)] px-3 py-1.5 text-left hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)] ${k === mode ? "bg-[var(--ok-bg)]" : ""}`}
                      >
                        <span className="text-[16px] font-medium text-[var(--ink)]">{t(MODE_LABEL[k])}</span>
                        <span className="text-[14px] text-[var(--muted)]">{t(MODE_HINT[k])}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {needsText(mode) ? (
              <>
                <label htmlFor={`${uid}-q`} className="sr-only">{placeholder}</label>
                <textarea
                  ref={taRef} id={`${uid}-q`} rows={1} value={text} maxLength={500} disabled={busy} placeholder={placeholder}
                  aria-invalid={fieldErr ? true : undefined} aria-describedby={fieldErr ? `${uid}-fe` : undefined}
                  onChange={(e) => setText(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void submit(); } }}
                  className="min-h-[44px] min-w-0 flex-1 resize-none bg-transparent px-2 py-[10px] text-[16px] leading-snug text-[var(--ink)] placeholder:text-[var(--muted)] focus:outline-none disabled:opacity-60"
                />
              </>
            ) : (
              <p className="min-h-[44px] min-w-0 flex-1 px-2 py-[10px] text-[16px] text-[var(--ink-2)]">{t(MODE_HINT.advisor)}</p>
            )}
            <input ref={fileRef} type="file" multiple className="sr-only" tabIndex={-1} aria-hidden="true" onChange={(e) => { onAttach(e.target.files); e.target.value = ""; }} />
            <button type="button" onClick={() => fileRef.current?.click()} disabled={attachBusy} aria-label={t(C.attach)} className={`${ICON_BTN} text-[var(--ink-2)] disabled:opacity-50`}>
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l9.2-9.2a4 4 0 0 1 5.7 5.7l-9.2 9.2a2 2 0 0 1-2.8-2.8l8.5-8.5" /></svg>
            </button>
            <button type="button" onClick={() => void submit()} disabled={busy || (needsDoc(mode) && docMissing)} aria-label={mode === "advisor" ? t(C.runCheck) : t(C.send)} className="v2-btn shrink-0 !min-w-[44px] !px-3">
              {busy ? <span className="text-[16px]">{t(C.sending)}</span> : <V2Icon name="arrowUpRight" size={18} strokeWidth={2} />}
            </button>
          </div>
          {fieldErr && <p id={`${uid}-fe`} role="alert" className="mt-2 text-[16px] text-[var(--bad-fg)]">{fieldErr}</p>}
          <p className="mt-2 text-center text-[14px] text-[var(--muted)]">{t(C.grounded)}</p>
        </div>
      </div>
    </section>
  );
}
