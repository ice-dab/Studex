// RUN_ID=e01a9337-c756-4ecb-8559-67193795949d
"use client";
/* "New workspace" modal per docs/MODAL-NEW-WORKSPACE-SPEC.md — persis spec:
   header mono eyebrow + judul serif + sub 1 baris + X; title input (max 80,
   counter >60); 4 kartu type grid 2x2 (radio + arrow-key); textarea 3 baris
   (max 400, counter selalu); disclosure "More options" (output language
   segmented + citation style select); footer ghost Cancel + primary hijau.
   Desktop centered, 390px bottom sheet (slide-up). Motion CSS murni
   (w11-modal-* di globals.css), prefers-reduced-motion → opacity saja.
   Dialog pattern a11y mengikuti MobileDrawer Sidebar.tsx (role=dialog). */

import { useEffect, useId, useMemo, useRef, useState } from "react";
import { COPY, pick, type Lang } from "./i18n";
import {
  CITATION_STYLES,
  MODAL_COPY,
  WORKSPACE_TYPES,
  type CitationStyle,
  type WorkspaceType,
} from "./modal-i18n";
import { V2Icon } from "./icons";

/** Kontrak API locked (POST /api/workspaces) — dipakai mock handler di komponen. */
export interface ApiWorkspace {
  id: string;
  name: string;
  type: "research_paper" | "assignment" | "journal" | "essay" | string;
  project_count: number;
  description: string | null;
  output_language: string | null;
  citation_style: string | null;
  created_at: string;
  updated_at: string;
}

/** Data shape siap (spec §CONTEXT FOR LATER) — map dari respons API. */
export interface WorkspaceShape {
  id: string;
  title: string;
  type: WorkspaceType;
  description: string;
  outputLanguage: "en" | "ms";
  citationStyle: CitationStyle;
  createdAt: string;
  projects: never[];
}

export function mapApiWorkspace(r: ApiWorkspace): WorkspaceShape {
  return {
    id: r.id,
    title: r.name, // kontrak: API pakai "name", UI "title"
    type: (WORKSPACE_TYPES as string[]).includes(r.type) ? (r.type as WorkspaceType) : "research_paper",
    description: r.description ?? "",
    outputLanguage: r.output_language === "ms" ? "ms" : "en",
    citationStyle: (CITATION_STYLES as readonly string[]).includes(r.citation_style ?? "")
      ? (r.citation_style as CitationStyle)
      : "APA 7",
    createdAt: r.created_at,
    projects: [],
  };
}

export interface NewWorkspaceModalProps {
  open: boolean;
  onClose: () => void;
  /** dipanggil saat mock submit sukses — modal sudah tertutup, parent navigasi */
  onCreated: (ws: WorkspaceShape) => void;
  lang: Lang;
  /** daftar title existing untuk cek duplicate (mock) */
  existingTitles: string[];
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

function TypeIcon({ type }: { type: WorkspaceType }) {
  // ikon garis kecil (stroke 1.4), 24 viewBox — search/doc/clock/fileText sudah ada
  const name = type === "research_paper" ? "search" : type === "assignment" ? "doc" : type === "journal" ? "clock" : "fileText";
  return <V2Icon name={name} size={16} strokeWidth={1.4} />;
}

export function NewWorkspaceModal({ open, onClose, onCreated, lang, existingTitles }: NewWorkspaceModalProps) {
  const t = (pair: readonly [string, string]) => pick(lang, pair);
  const uid = useId();

  // ---- state form ----
  const [title, setTitle] = useState("");
  const [type, setType] = useState<WorkspaceType | null>(null);
  const [description, setDescription] = useState("");
  const [outputLang, setOutputLang] = useState<"en" | "ms">(lang === "en" ? "en" : "ms");
  const [citationStyle, setCitationStyle] = useState<CitationStyle>("APA 7");
  const [moreOpen, setMoreOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errTitle, setErrTitle] = useState("");
  const [errType, setErrType] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);

  const dialogRef = useRef<HTMLDivElement | null>(null);
  const titleRef = useRef<HTMLInputElement | null>(null);
  const confirmDialogRef = useRef<HTMLDivElement | null>(null);

  const dirty = title.trim() !== "" || type !== null || description.trim() !== "" || moreOpen;

  // reset saat open; initial focus ke title input
  useEffect(() => {
    if (!open) return;
    setTitle("");
    setType(null);
    setDescription("");
    setOutputLang(lang === "en" ? "en" : "ms");
    setCitationStyle("APA 7");
    setMoreOpen(false);
    setSubmitting(false);
    setErrTitle("");
    setErrType("");
    setConfirmOpen(false);
    const id = window.setTimeout(() => titleRef.current?.focus(), 30);
    return () => window.clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  // esc: tutup confirm dulu (kalau terbuka), lalu modal (confirm bila dirty)
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (confirmOpen) { setConfirmOpen(false); return; }
      requestClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, confirmOpen, dirty, submitting]);

  // focus trap modal (baik main maupun confirm)
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Tab") return;
      const active = confirmOpen ? confirmDialogRef.current : dialogRef.current;
      if (!active) return;
      const els = Array.from(active.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
        (el) => el.offsetParent !== null,
      );
      if (els.length === 0) return;
      const first = els[0]!;
      const last = els[els.length - 1]!;
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      else if (!active.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, confirmOpen]);

  // body scroll lock saat modal terbuka
  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = prev; };
  }, [open]);

  function requestClose() {
    if (submitting) return; // loading: jangan bisa ditutup
    if (dirty) setConfirmOpen(true);
    else onClose();
  }

  const valid = title.trim() !== "" && type !== null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submitting) return;
    // error inline (aria-live polite di bawah field masing-masing)
    const eT = title.trim() === "" ? t(MODAL_COPY.errors.title) : "";
    const eTy = type === null ? t(MODAL_COPY.errors.type) : "";
    setErrTitle(eT);
    setErrType(eTy);
    if (eT || eTy) { if (eT) titleRef.current?.focus(); return; }

    setSubmitting(true);
    try {
      const ws = await createWorkspaceMock({
        name: title.trim(),
        type: type!,
        description: description.trim() || undefined,
        output_language: outputLang,
        citation_style: citationStyle,
      }, existingTitles);
      onClose();
      // marker type utk empty state workspace page (Journal → Entries/Entry)
      try { window.localStorage.setItem(`w11-ws-type-${ws.id}`, ws.type); } catch { /* noop */ }
      onCreated(ws);
    } catch (err) {
      setSubmitting(false);
      if (err instanceof Error && err.message === "duplicate") setErrTitle(t(MODAL_COPY.errors.duplicate));
      else setErrTitle(t(COPY.misc.errorTitle));
      titleRef.current?.focus();
    }
  }

  // arrow-key navigasi kartu type (radio semantics)
  function onRadioKey(e: React.KeyboardEvent) {
    if (type === null) return;
    const idx = WORKSPACE_TYPES.indexOf(type);
    let next = -1;
    if (e.key === "ArrowDown" || e.key === "ArrowRight") next = (idx + 1) % WORKSPACE_TYPES.length;
    else if (e.key === "ArrowUp" || e.key === "ArrowLeft") next = (idx - 1 + WORKSPACE_TYPES.length) % WORKSPACE_TYPES.length;
    if (next >= 0) {
      e.preventDefault();
      const nextType = WORKSPACE_TYPES[next]!;
      setType(nextType);
      setErrType("");
      document.getElementById(`${uid}-type-${nextType}`)?.focus();
    }
  }

  const titleCount = title.length;
  const showTitleCounter = titleCount > 60;
  const journalAdapt = type === "journal";

  // hindari mismatch SSR: modal digambar server-side saat open=true (preview).
  // Render dialog hanya setelah mount client (layout/fixed position beda SSR).
  const [mounted, setMounted] = useState(false);
  useEffect(() => { setMounted(true); }, []);
  if (!open || !mounted) return null;

  return (
    <div className="w11-overlay fixed inset-0 z-[60] flex min-[900px]:items-center min-[900px]:justify-center">
      {/* backdrop fade 150ms */}
      <div
        className="w11-backdrop absolute inset-0 bg-[#1A1A18]/30"
        onClick={() => requestClose()}
        aria-hidden="true"
      />
      {/* desktop centered / mobile bottom sheet (slide-up) */}
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={`${uid}-title`}
        aria-describedby={`${uid}-sub`}
        className="w11-modal absolute inset-x-0 bottom-0 max-h-[92dvh] flex flex-col overflow-y-auto bg-[#F6F5F0] outline-none min-[900px]:relative min-[900px]:bottom-auto min-[900px]:max-h-[88vh] min-[900px]:w-[640px] min-[900px]:rounded-[10px] min-[900px]:border min-[900px]:border-[#DCDAD0]"
      >
        <form onSubmit={handleSubmit} noValidate className="flex min-h-0 flex-col">
          {/* ---- Header ---- */}
          <div className="flex items-start justify-between gap-4 border-b border-[#E6E4DA] px-6 pb-5 pt-6 min-[900px]:px-8">
            <div>
              <p className="w9-eyebrow">{t(MODAL_COPY.eyebrow)}</p>
              <h2 id={`${uid}-title`} style={{ fontFamily: "var(--font-newsreader), Georgia, serif" }} className="mt-2 text-[28px] leading-[1.15] tracking-[-0.01em] text-[#1A1A18]">
                {t(MODAL_COPY.title)}
              </h2>
              <p id={`${uid}-sub`} className="mt-1.5 max-w-[420px] text-[14px] leading-[1.45] text-[#3F3E38]">
                {t(MODAL_COPY.sub)}
              </p>
            </div>
            <button
              type="button"
              onClick={requestClose}
              aria-label={t(MODAL_COPY.close)}
              className="focus-visible:w9-focus -mr-2 -mt-1 flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-[6px] text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4]"
            >
              <V2Icon name="x" size={18} strokeWidth={1.8} />
            </button>
          </div>

          <div className="flex min-h-0 flex-col gap-6 px-6 py-6 min-[900px]:px-8">
            {/* ---- 1. Title ---- */}
            <div>
              <div className="mb-1.5 flex items-baseline justify-between gap-3">
                <label htmlFor={`${uid}-title-input`} className="text-[13.5px] font-medium text-[#1A1A18]">
                  {t(MODAL_COPY.fields.titleLabel)}
                </label>
                {showTitleCounter && (
                  <span aria-hidden="true" className="font-mono text-[11px] text-[#5C5B53]">
                    {titleCount} / 80
                  </span>
                )}
              </div>
              <input
                ref={titleRef}
                id={`${uid}-title-input`}
                type="text"
                value={title}
                maxLength={80}
                placeholder={t(MODAL_COPY.fields.titlePlaceholder)}
                aria-invalid={errTitle ? "true" : undefined}
                aria-describedby={errTitle ? `${uid}-title-err` : undefined}
                disabled={submitting}
                onChange={(e) => { setTitle(e.target.value); if (errTitle) setErrTitle(""); }}
                className={`h-11 w-full cursor-text rounded-[6px] border bg-[#FFFFFF] px-3 text-[14px] text-[#1A1A18] transition-colors duration-[120ms] placeholder:text-[#5C5B53] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60 ${
                  errTitle ? "border-[#A3291F]" : "border-[#DCDAD0]"
                }`}
              />
              {errTitle && (
                <p id={`${uid}-title-err`} role="alert" className="mt-1.5 text-[13px] leading-[1.4] text-[#A3291F]">
                  {errTitle}
                </p>
              )}
            </div>

            {/* ---- 2. Type: 4 kartu 2x2, radio semantics ---- */}
            <div
              role="radiogroup"
              aria-labelledby={`${uid}-type-label`}
              aria-describedby={errType ? `${uid}-type-err` : undefined}
              onKeyDown={onRadioKey}
            >
              <div className="mb-1.5 flex items-baseline justify-between gap-3">
                <span id={`${uid}-type-label`} className="text-[13.5px] font-medium text-[#1A1A18]">
                  {t(MODAL_COPY.fields.typeLabel)}
                </span>
                {/* counter live utk SR */}
                <span className="sr-only" aria-live="polite">
                  {type ? t(MODAL_COPY.types[type].title) : ""}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                {WORKSPACE_TYPES.map((ty) => {
                  const selected = type === ty;
                  return (
                    <button
                      key={ty}
                      type="button"
                      id={`${uid}-type-${ty}`}
                      role="radio"
                      aria-checked={selected}
                      aria-labelledby={`${uid}-type-${ty}-label`}
                      aria-describedby={`${uid}-type-${ty}-hint`}
                      tabIndex={selected ? 0 : -1}
                      disabled={submitting}
                      onClick={() => { setType(ty); setErrType(""); }}
                      className={`w11-card flex cursor-pointer items-start gap-2.5 rounded-[8px] border p-3.5 text-left transition-colors duration-[120ms] focus-visible:w9-focus disabled:cursor-not-allowed disabled:opacity-60 ${
                        selected
                          ? "border-[#0E6F59] bg-[#EAF4F0]"
                          : "border-[#DCDAD0] bg-[#FFFFFF] hover:border-[#1A1A18]"
                      }`}
                    >
                      <span aria-hidden="true" className={selected ? "text-[#0E6F59]" : "text-[#5C5B53]"}>
                        <TypeIcon type={ty} />
                      </span>
                      <span className="min-w-0">
                        <span id={`${uid}-type-${ty}-label`} className="block text-[13.5px] font-medium leading-[1.3] text-[#1A1A18]">
                          {t(MODAL_COPY.types[ty].title)}
                        </span>
                        <span id={`${uid}-type-${ty}-hint`} className="mt-0.5 block text-[12.5px] leading-[1.35] text-[#5C5B53]">
                          {t(MODAL_COPY.types[ty].hint)}
                        </span>
                      </span>
                      {selected && (
                        <span aria-hidden="true" className="ml-auto shrink-0 text-[#0E6F59]">
                          <V2Icon name="shieldCheck" size={14} strokeWidth={2} />
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
              {/* helper + error: aria-live polite */}
              <p className="sr-only" aria-live="polite">{errType}</p>
              {errType && (
                <p id={`${uid}-type-err`} role="alert" className="mt-1.5 text-[13px] leading-[1.4] text-[#A3291F]">
                  {errType}
                </p>
              )}
              {journalAdapt && !errType && (
                <p className="mt-1.5 text-[12.5px] leading-[1.4] text-[#5C5B53]">{t(MODAL_COPY.fields.typeHint)}</p>
              )}
            </div>

            {/* ---- 3. Description ---- */}
            <div>
              <div className="mb-1.5 flex items-baseline justify-between gap-3">
                <label htmlFor={`${uid}-desc`} className="text-[13.5px] font-medium text-[#1A1A18]">
                  {t(MODAL_COPY.fields.descLabel)}
                </label>
                <span aria-hidden="true" className="font-mono text-[11px] text-[#5C5B53]">
                  {description.length} / 400
                </span>
              </div>
              <textarea
                id={`${uid}-desc`}
                rows={3}
                value={description}
                maxLength={400}
                placeholder={t(MODAL_COPY.fields.descPlaceholder)}
                disabled={submitting}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full resize-none cursor-text rounded-[6px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 py-2.5 text-[14px] leading-[1.5] text-[#1A1A18] transition-colors duration-[120ms] placeholder:text-[#5C5B53] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60"
              />
            </div>

            {/* ---- 4. More options disclosure ---- */}
            <div className="border-t border-[#E6E4DA] pt-4">
              <button
                type="button"
                onClick={() => setMoreOpen((o) => !o)}
                aria-expanded={moreOpen}
                aria-controls={`${uid}-more`}
                disabled={submitting}
                className="focus-visible:w9-focus -ml-1 flex cursor-pointer items-center gap-1.5 rounded-[6px] px-1 py-1.5 text-[13.5px] font-medium text-[#3F3E38] transition-colors duration-[120ms] hover:text-[#1A1A18] disabled:cursor-not-allowed"
              >
                <span aria-hidden="true" className={`text-[#5C5B53] transition-transform duration-200 ease-out ${moreOpen ? "rotate-180" : ""}`}>
                  <V2Icon name="chevron" size={12} strokeWidth={1.8} />
                </span>
                {t(MODAL_COPY.fields.more)}
              </button>
              <div id={`${uid}-more`} hidden={!moreOpen} className="w11-disclosure overflow-hidden">
                <div className="flex flex-col gap-5 pl-0 pt-3 min-[900px]:pl-1">
                  <div>
                    <span id={`${uid}-outlang-label`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                      {t(MODAL_COPY.fields.outLangLabel)}
                    </span>
                    <div
                      role="radiogroup"
                      aria-labelledby={`${uid}-outlang-label`}
                      className="flex w-fit overflow-hidden rounded-[6px] border border-[#DCDAD0]"
                    >
                      {(["en", "ms"] as const).map((l) => (
                        <button
                          key={l}
                          type="button"
                          role="radio"
                          aria-checked={outputLang === l}
                          tabIndex={outputLang === l ? 0 : -1}
                          disabled={submitting}
                          onClick={() => setOutputLang(l)}
                          onKeyDown={(e) => {
                            if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
                              e.preventDefault();
                              setOutputLang(l === "en" ? "ms" : "en");
                            }
                          }}
                          className={`flex h-9 min-w-[120px] cursor-pointer items-center justify-center px-3 text-[13px] transition-colors duration-[120ms] focus-visible:w9-focus disabled:cursor-not-allowed ${
                            outputLang === l
                              ? "bg-[#1A1A18] font-medium text-white"
                              : "bg-[#FFFFFF] text-[#1A1A18] hover:bg-[#ECEBE4]"
                          }`}
                        >
                          {t(MODAL_COPY.langOpt[l])}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div>
                    <label htmlFor={`${uid}-cite`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                      {t(MODAL_COPY.fields.citeLabel)}
                    </label>
                    <select
                      id={`${uid}-cite`}
                      value={citationStyle}
                      disabled={submitting}
                      onChange={(e) => setCitationStyle(e.target.value as CitationStyle)}
                      className="h-11 w-full max-w-[280px] cursor-pointer rounded-[6px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 text-[14px] text-[#1A1A18] transition-colors duration-[120ms] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {CITATION_STYLES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                    <p className="mt-1.5 text-[12.5px] leading-[1.4] text-[#5C5B53]">{t(MODAL_COPY.fields.citeNote)}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* ---- Footer ---- */}
          <div className="flex items-center justify-end gap-3 border-t border-[#E6E4DA] px-6 py-4 min-[900px]:px-8">
            <button
              type="button"
              onClick={requestClose}
              disabled={submitting}
              className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[6px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 text-[13.5px] font-medium text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {t(MODAL_COPY.cancel)}
            </button>
            <button
              type="submit"
              disabled={!valid || submitting}
              className="focus-visible:w9-focus flex h-11 min-w-[168px] cursor-pointer items-center justify-center gap-2 rounded-[6px] border border-[#0E6F59] bg-[#0E6F59] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:border-[#0B594A] hover:bg-[#0B594A] disabled:cursor-not-allowed disabled:border-[#DCDAD0] disabled:bg-[#E6E4DA] disabled:text-[#5C5B53]"
            >
              {submitting ? (
                <>
                  <span aria-hidden="true" className="w11-spinner" />
                  <span className="sr-only" aria-live="polite">{t(MODAL_COPY.creating)}</span>
                  {t(MODAL_COPY.creating)}
                </>
              ) : (
                t(MODAL_COPY.create)
              )}
            </button>
          </div>
        </form>
      </div>

      {/* ---- confirm discard (dirty close) ---- */}
      {confirmOpen && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center">
          <div className="absolute inset-0 bg-[#1A1A18]/20" aria-hidden="true" onClick={() => setConfirmOpen(false)} />
          <div
            ref={confirmDialogRef}
            role="alertdialog"
            aria-modal="true"
            aria-labelledby={`${uid}-dirty-title`}
            className="w11-modal relative w-[min(400px,calc(100vw-48px))] rounded-[10px] border border-[#DCDAD0] bg-[#F6F5F0] p-6"
          >
            <h3 id={`${uid}-dirty-title`} className="font-serif text-[20px] leading-[1.2] text-[#1A1A18]">
              {t(MODAL_COPY.dirtyTitle)}
            </h3>
            <p className="mt-1.5 text-[14px] leading-[1.45] text-[#3F3E38]">{t(MODAL_COPY.dirtyBody)}</p>
            <div className="mt-5 flex justify-end gap-3">
              <button
                type="button"
                autoFocus
                onClick={() => setConfirmOpen(false)}
                className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[6px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 text-[13.5px] font-medium text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4]"
              >
                {t(MODAL_COPY.keep)}
              </button>
              <button
                type="button"
                onClick={() => { setConfirmOpen(false); onClose(); }}
                className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[6px] border border-[#A3291F] bg-[#A3291F] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:bg-[#8A1F16]"
              >
                {t(MODAL_COPY.discard)}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ---- MOCK HANDLER ----
// Duplicate cek terhadap daftar workspace termuat (case-insensitive trim).
// TODO sambung nyata: ganti body createWorkspaceMock dengan POST /api/workspaces
// (src/lib/workspace.ts sudah punya wrapper request) lalu mapApiWorkspace(res).
export interface CreateWorkspaceInput {
  name: string;
  type: WorkspaceType;
  description?: string;
  output_language: "en" | "ms";
  citation_style: CitationStyle;
}

async function createWorkspaceMock(
  input: CreateWorkspaceInput,
  existingTitles: string[],
): Promise<WorkspaceShape> {
  await new Promise((r) => setTimeout(r, 800)); // spinner ~800ms (spec)
  const exists = existingTitles.some((t2) => t2.trim().toLowerCase() === input.name.trim().toLowerCase());
  if (exists) throw new Error("duplicate");
  return {
    id: `ws-mock-${Date.now().toString(36)}`,
    title: input.name,
    type: input.type,
    description: input.description ?? "",
    outputLanguage: input.output_language,
    citationStyle: input.citation_style,
    createdAt: new Date().toISOString(),
    projects: [],
  };
}
