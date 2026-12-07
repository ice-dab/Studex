"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// RUN_ID=s1-20261206-owl Wave 3: dropdown 4 mode DIHAPUS TOTAL — satu input,
// backend router memutuskan intent (kontrak /ask Wave 2: intent, router,
// papers, clarify_options, sources_link). FE tidak punya heuristik mode.
// Jalur lama tetap dipakai DI BELAKANG router: askProject (chat/ingest URL),
// relevance (M8b R3 p21). Render lit/adv/clarify via Bubble.
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { DeleteAction } from "@/components/m8/DeleteAction";
import { M as M8, tr as tr8 } from "@/components/m8/copy";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { ApiError } from "@/lib/api";
import { classifySaveError, looksLikeSearchQuery } from "@/lib/saveResult";
import { useAutoDismiss } from "@/lib/notice";
import {
  askProject, askWorkspace, deleteProject, deleteSession, errorKind, evaluateAdvisor, getSessionDetail, getSessionSummaries, renameProject, savePaperToProject,
  type WsSessionSummary,
} from "@/lib/workspace";
import { Bubble, type Msg, type SaveState } from "./Bubble";
import { ThinkingIndicator } from "@/components/ThinkingIndicator";
import { intentLabel, routeAskView, toRouterPapers } from "./logic";
import type { RouterPaper } from "./logic";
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

/** Pertanyaan user terakhir sebelum bubble id (untuk kirim ulang pilihan clarify). */
export function lastUserQuestion(msgs: { id: number; kind: string; text?: string }[], beforeId: number): string {
  const users = msgs.filter((m) => m.id < beforeId && m.kind === "user" && m.text);
  return users[users.length - 1]?.text ?? "";
}

let seq = 0;
const nid = () => ++seq;
const ICON_BTN = "flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-sm)] text-[var(--ink)] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]";
const FOCUS_BTN = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";
const MENU_ROW = "flex min-h-[44px] w-full items-center rounded-[var(--radius-sm)] px-3 text-left text-[16px] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)]";

export interface Preset { text: string; n: number; docId?: string }

/* Contoh prompt empty-state (klik-able → isi composer) — tanpa mode. */
const EXAMPLE_PROMPTS: { pair: Pair }[] = [
  { pair: C.chip1 },
  { pair: C.chip2 },
  { pair: C.chip3 },
];

export function ChatPane({
  onAttach, attachBusy, preset, onResearchSaved,
}: {
  onAttach: (files: FileList | null) => void; attachBusy: boolean; preset: Preset | null;
  /** RUN_ID=s2ui-20261207-owl FIX stale-state PRISMA: savePaper wajib juga
   *  me-notify/reload hook research (halaman Research) — dipanggil tiap save
   *  sukses, tanpa mengubah endpoint/shape respons BE. */
  onResearchSaved?: () => void;
}) {
  const { lang, wid, pid, scope, workspace, project, documents, error, reload, setProject, onAuthError, reloadProjects, openMenu: openSidebar, openSources } = useProject();
  const t = (p: Pair) => tr(lang, p);
  const router = useRouter();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  // S1 W4 FIX-1: label status saat busy diputuskan dari query terakhir —
  // tampil SEBELUM respons router datang (buzzer gate item 1).
  const [busyStage, setBusyStage] = useState<"stTranslatingSearch" | "stComposing">("stComposing");
  const [fieldErr, setFieldErr] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [sessions, setSessions] = useState<WsSessionSummary[] | null>(null);
  const [renaming, setRenaming] = useState(false);
  const [renameVal, setRenameVal] = useState("");
  const [renameErr, setRenameErr] = useState<string | null>(null);
  const [saved, setSaved] = useState<Record<string, SaveState>>({});
  // S1 B3-UI: banner save sukses auto-dismiss 4 dtk.
  const saveNotice = useAutoDismiss(4000);
  const endRef = useRef<HTMLDivElement>(null);
  const taRef = useRef<HTMLTextAreaElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const uid = useId();

  useEffect(() => { setMsgs([]); setSessionId(null); setText(""); setFieldErr(null); setSaved({}); }, [pid]);
  useEffect(() => {
    if (!preset) return;
    setText(preset.text);
    setFieldErr(null);
    taRef.current?.focus();
  }, [preset]);
  useEffect(() => {
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    endRef.current?.scrollIntoView({ block: "end", behavior: calm ? "auto" : "smooth" });
  }, [msgs, busy]);
  useEffect(() => {
    const el = taRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [text]);

  const failMsg = useCallback((e: unknown): string => {
    if (e instanceof ApiError && (e.status === 403 || e.status === 404)) return tr(lang, C.errDoc);
    // RUN_ID=s2ui2-20261207-owl: 400 "no readable input for this project" —
    // project kosong (belum ada dokumen/sumber/draft), bukan dokumen rusak → errNoInput.
    if (e instanceof ApiError && e.status === 400 && e.detailMessage() === "no readable input for this project") {
      return tr(lang, C.errNoInput);
    }
    if (e instanceof ApiError && e.status === 400) return tr(lang, C.errInput);
    const k = errorKind(e);
    if (k === "validation") return tr(lang, C.errInput);
    if (k === "timeout") return tr(lang, C.errTimeout);
    if (k === "offline") return tr(lang, C.errOffline);
    return tr(lang, C.errServer);
  }, [lang]);

  // Router Wave 3: satu ask ke /ask; BE memutuskan intent; FE render.
  // (pertanyaan balik clarify -> kirim ulang question asli + suffix [intent]
  //  — BE AskScopedRequest belum punya field force_intent; suffix keyword
  //  router BE menangkap hint. Tercatat di evidence.)
  const ask = useCallback(async (q: string, opts?: { clarifyChoice?: string }) => {
    setBusyStage(looksLikeSearchQuery(q) ? "stTranslatingSearch" : "stComposing");
    setBusy(true);
    let question = q;
    if (opts?.clarifyChoice) question = `${q} [${opts.clarifyChoice}]`;
    setMsgs((m) => [...m, { id: nid(), kind: "user", text: q }]);
    try {
      // M8b R3 poin 21: "relevan kah: <judul/link>" -> tanya relevansi (bukan askProject).
      const relRef = parseRelevanceQuestion(q);
      if (relRef) {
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
      const url = firstUrl(q);
      if (url) setMsgs((m) => [...m, { id: nid(), kind: "chatreading" }]);
      // RUN_ID=s2uifix-general-20261207-owl FIX 404 chat General: scope
      // workspace (pid='general' dari AppChrome) -> endpoint lama
      // /projects/general/ask tidak ada (404). Panggil askWorkspace ->
      // POST /api/workspaces/{wid}/ask (BE 200). Shape respons sama.
      const r = scope === "workspace"
        ? await askWorkspace(wid, question, sessionId ?? undefined)
        : await askProject(wid, pid, question, sessionId ?? undefined);
      setSessionId(r.session_id);
      const d = routeAskView(r);
      if (d.intent === "literature") {
        // lit bubble Wave 1: render semua paper + save per paper.
        const papers = toRouterPapers(d.papers);
        // S1 F2: simpan paper ke localStorage supaya /search/[id] bisa dibuka.
        papers.forEach((p) => window.localStorage.setItem(`studex-paper-${p.id}`, JSON.stringify(p)));
        setMsgs((m) => [...m.filter((x) => x.kind !== "chatreading"), { id: nid(), kind: "lit", query: q, papers, sourcesLink: d.sourcesLink }]);
      } else if (d.intent === "clarify") {
        // bubble chat bertanya balik + tombol pilihan (kirim ulang question).
        setMsgs((m) => [...m.filter((x) => x.kind !== "chatreading"), { id: nid(), kind: "clarify", res: r, clarifyOptions: d.clarify ?? [] }]);
      } else if (d.intent === "advisor" && documents && documents.length > 0) {
        // advisor: BE hanya jalankan evaluasi bila dokumen ada; FE panggil
        // evaluateAdvisor pada dokumen eligible pertama untuk hasil lengkap.
        const doc = documents.find((d2) => ["pdf", "docx", "txt", "md", "pptx"].includes(d2.kind));
        if (doc) {
          try {
            const res = await evaluateAdvisor(doc.id);
            setMsgs((m) => [...m.filter((x) => x.kind !== "chatreading"), { id: nid(), kind: "adv", res, doc: doc.name }]);
          } catch (e) {
            if (!onAuthError(e)) setMsgs((m) => [...m.filter((x) => x.kind !== "chatreading"), { id: nid(), kind: "chat", res: r, ingest: undefined }]);
          }
        } else {
          setMsgs((m) => [...m.filter((x) => x.kind !== "chatreading"), { id: nid(), kind: "chat", res: r, ingest: undefined }]);
        }
      } else {
        // assistant / chat / respons lama: render jawaban ask (bubble chat biasa).
        const ingest = r.web_ingest ? { url: r.web_ingest.url, title: r.web_ingest.title, quote: r.web_ingest.quote } : undefined;
        setMsgs((m) => [...m.filter((x) => x.kind !== "chatreading"), { id: nid(), kind: "chat", res: r, ingest }]);
      }
    } catch (e) {
      if (!onAuthError(e)) setMsgs((m) => [...m, { id: nid(), kind: "error", text: failMsg(e) }]);
    } finally {
      setBusy(false);
    }
  }, [wid, pid, sessionId, scope, project, workspace, documents, onAuthError, failMsg]);

  const submit = async () => {
    if (busy) return;
    const q = text.trim();
    if (!q) { setFieldErr(t(C.questionRequired)); taRef.current?.focus(); return; }
    setFieldErr(null);
    setText("");
    await ask(q);
  };

  // Tombol pilihan clarify: kirim ulang question asli + suffix [pilihan].
  const pickClarify = (lastQuestion: string, choice: string) => {
    if (busy) return;
    void ask(lastQuestion, { clarifyChoice: choice });
  };

  const savePaper = async (p: { id: string; title: string; authors: string[]; year: number; doi: string | null; source_url: string | null }) => {
    setSaved((s) => ({ ...s, [p.id]: "saving" }));
    const lines = [
      `Title: ${p.title}`,
      p.authors.length ? `Authors: ${p.authors.join(", ")}` : null,
      p.year ? `Year: ${p.year}` : null,
      p.doi ? `DOI: ${p.doi}` : null,
      p.source_url ? `URL: ${p.source_url}` : null,
    ].filter(Boolean);
    try {
      await savePaperToProject(pid, {
        title: p.title, text: lines.join("\n"), authors: p.authors, year: p.year || undefined,
        url: p.source_url ?? (p.doi ? `https://doi.org/${p.doi}` : undefined),
      });
      setSaved((s) => ({ ...s, [p.id]: "saved" }));
      void reload();
      // RUN_ID=s2ui-20261207-owl: FIX stale-state PRISMA — reload juga hook
      // research (panel PRISMA + paper list halaman Research langsung update).
      onResearchSaved?.();
      saveNotice.show(`${t(C.saved)}: ${p.title}`);
    } catch (e) {
      // S1 B3-UI: 409 = sudah tersimpan → jalur sukses (reload + badge saved), BUKAN error.
      const out = e instanceof ApiError ? classifySaveError(e.status) : "error";
      if (out === "saved") {
        setSaved((s) => ({ ...s, [p.id]: "saved" }));
        void reload();
        onResearchSaved?.();
        saveNotice.show(`${t(C.saved)}: ${p.title}`);
        return;
      }
      if (out === "auth") { onAuthError(e); return; }
      setSaved((s) => ({ ...s, [p.id]: "error" }));
    }
  };

  const newSession = () => { setMsgs([]); setSessionId(null); setText(""); setFieldErr(null); setMenuOpen(false); };
  const toggleMenu = () => {
    const next = !menuOpen;
    setMenuOpen(next);
    if (next) {
      setSessions(null);
      // RUN_ID=s2uifix-general2-20261207-owl FIX 404 dropdown history chat
      // General: scope workspace (pid='general' dari AppChrome) -> endpoint
      // lama /projects/general/ask/sessions tidak ada (404). Tanpa pid ->
      // GET /api/workspaces/{wid}/ask/sessions (BE 200). Jalur project
      // tetap pakai pid (JANGAN diubah).
      const pidForSessions = scope === "workspace" ? undefined : pid;
      getSessionSummaries(wid, pidForSessions).then((r) => setSessions(r.sessions)).catch((e) => { if (!onAuthError(e)) setSessions([]); });
    }
  };
  const openSession = async (sid: string) => {
    setMenuOpen(false);
    try {
      const d = await getSessionDetail(sid);
      setSessionId(d.id);
      // s2uifinalfe2 FIX root bug "hasil hilang": paper session (s2ui12 BE
      // kirim papers/search_results per result) dipetakan ke bubble history —
      // sebelumnya hanya q+a, papers dibuang. Persist localStorage
      // (pola line 172) supaya judul link /search/{id} jalan dari history.
      setMsgs(d.results.map((r): Msg => {
        const raw = (r as { papers?: RouterPaper[]; search_results?: RouterPaper[] });
        const papers = toRouterPapers(raw.papers ?? raw.search_results ?? []);
        papers.forEach((p) => window.localStorage.setItem(`studex-paper-${p.id}`, JSON.stringify(p)));
        return { id: nid(), kind: "history", q: r.question, a: r.answer, ...(papers.length > 0 ? { papers } : {}) };
      }));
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
  const placeholder = t(C.ph);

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
                {EXAMPLE_PROMPTS.map(({ pair }) => (
                  <li key={pair[0]}>
                    <button type="button" onClick={() => { setText(t(pair)); setFieldErr(null); taRef.current?.focus(); }} className="flex min-h-[44px] w-full items-center rounded-[var(--radius-sm)] border border-[var(--line)] bg-[var(--surface)] px-4 py-2 text-left text-[16px] text-[var(--ink)] transition-colors hover:border-[var(--ink)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]">{t(pair)}</button>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {msgs.map((m) => (
            <Bubble
              key={m.id} m={m} lang={lang} saved={saved} onSave={savePaper} onOpenSources={openSources}
              onClarify={m.kind === "clarify" ? (choice: string) => pickClarify(lastUserQuestion(msgs, m.id), choice) : undefined}
            />
          ))}
          {/* S1 B3-UI: banner save auto-dismiss 4 dtk. */}
          {saveNotice.notice && (
            <p role="status" data-testid="save-notice" className="v2-ok px-4 py-3 text-[16px]">
              {saveNotice.notice}
            </p>
          )}
          {/* M8b-4: skeleton -> ThinkingIndicator (label bertahap, a11y).
              S1 W4 FIX-1: heuristik query terakhir memilih stage — pola
              pencarian/non-EN -> "Menerjemahkan & mencari…" saat busy,
              sebelum respons router datang; selain itu "Menyusun jawaban…". */}
          {busy && (
            <ThinkingIndicator lang={lang} stage={busyStage} dotsLabel={t(C.sending)} />
          )}
          <div ref={endRef} />
        </div>
      </div>

      <div className="border-t border-[var(--line)] bg-[var(--bg)] px-4 pb-4 pt-3 sm:px-6">
        <div className="mx-auto w-full max-w-[760px]">
          {/* Wave 3: composer tunggal — tanpa dropdown mode, tanpa pemilih dokumen. */}
          <div className="flex items-end gap-2 rounded-[var(--radius-md)] border border-[var(--field-line)] bg-[var(--surface)] p-2 focus-within:border-[var(--accent)]">
            <label htmlFor={`${uid}-q`} className="sr-only">{placeholder}</label>
            <textarea
              ref={taRef} id={`${uid}-q`} rows={1} value={text} maxLength={2000} disabled={busy} placeholder={placeholder}
              aria-invalid={fieldErr ? true : undefined} aria-describedby={fieldErr ? `${uid}-fe` : undefined}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void submit(); } }}
              className="min-h-[44px] min-w-0 flex-1 resize-none bg-transparent px-2 py-[10px] text-[16px] leading-snug text-[var(--ink)] placeholder:text-[var(--muted)] focus:outline-none disabled:opacity-60"
            />
            <input ref={fileRef} type="file" multiple className="sr-only" tabIndex={-1} aria-hidden="true" onChange={(e) => { onAttach(e.target.files); e.target.value = ""; }} />
            <button type="button" onClick={() => fileRef.current?.click()} disabled={attachBusy} aria-label={t(C.attach)} className={`${ICON_BTN} text-[var(--ink-2)] disabled:opacity-50`}>
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l9.2-9.2a4 4 0 0 1 5.7 5.7l-9.2 9.2a2 2 0 0 1-2.8-2.8l8.5-8.5" /></svg>
            </button>
            <button type="button" onClick={() => void submit()} disabled={busy} aria-label={t(C.send)} className="v2-btn shrink-0 !min-w-[44px] !px-3">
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
