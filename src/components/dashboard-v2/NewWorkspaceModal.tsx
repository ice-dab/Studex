// RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
"use client";
/* "New workspace" modal — W20 (docs/.lead/w20/spec.md §2,§4,§5):
   - SATU-SATUNYA pintu create workspace: POST /api/workspaces nyata
     (createWorkspace di src/lib/workspace.ts). createWorkspaceMock DIHAPUS.
   - Layout: header fixed, body scrollable, footer fixed — Cancel/Create selalu
     kanan bawah; "More options" accordion di body tidak mendorong footer.
   - Kartu type 5 (Others terakhir, wajib "Describe your work").
   - More options: language combobox (cari+ketik bebas, quick pick EN/BM),
     citation style (portal), level, field of study.
   - Validasi inline, disabled+spinner saat submit, gagal: modal tetap terbuka.
   - Desktop centered 640px, 390px bottom sheet. Motion CSS murni (globals.css),
     reduced-motion → opacity saja. Dialog a11y seperti sebelumnya (W11). */

import { useEffect, useId, useRef, useState } from "react";
import { COPY, pick, type Lang } from "./i18n";
import {
  CITATION_STYLES,
  MODAL_COPY,
  WORKSPACE_TYPES,
  WS_LEVELS,
  levelValue,
  type CitationStyle,
  type WorkspaceType,
  type WsLevel,
} from "./modal-i18n";
import { V2Icon } from "./icons";
import { LanguageCombobox } from "./LanguageCombobox";
import { CitationSelect } from "./CitationSelect";
import { createWorkspace, type WsWorkspace } from "@/lib/workspace";
import { ApiError } from "@/lib/api";

export interface NewWorkspaceModalProps {
  open: boolean;
  onClose: () => void;
  /** dipanggil setelah POST sukses + modal tertutup — parent navigasi ke detail. */
  onCreated: (ws: WsWorkspace) => void;
  lang: Lang;
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

function TypeIcon({ type }: { type: WorkspaceType }) {
  const name = type === "research_paper" ? "search" : type === "assignment" ? "doc" : type === "journal" ? "clock" : "fileText";
  return <V2Icon name={name} size={16} strokeWidth={1.4} />;
}

export function NewWorkspaceModal({ open, onClose, onCreated, lang }: NewWorkspaceModalProps) {
  const t = (pair: readonly [string, string]) => pick(lang, pair);
  const uid = useId();

  // ---- state form ----
  const [title, setTitle] = useState("");
  const [type, setType] = useState<WorkspaceType | null>(null);
  const [description, setDescription] = useState("");
  const [outputLang, setOutputLang] = useState("English");
  const [citationStyle, setCitationStyle] = useState<CitationStyle>("apa7");
  const [level, setLevel] = useState<WsLevel | "">("");
  const [fieldOfStudy, setFieldOfStudy] = useState("");
  const [moreOpen, setMoreOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errTitle, setErrTitle] = useState("");
  const [errType, setErrType] = useState("");
  const [errDesc, setErrDesc] = useState("");
  const [submitErr, setSubmitErr] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);

  const dialogRef = useRef<HTMLDivElement | null>(null);
  const titleRef = useRef<HTMLInputElement | null>(null);
  const confirmDialogRef = useRef<HTMLDivElement | null>(null);

  const dirty = title.trim() !== "" || type !== null || description.trim() !== "" || fieldOfStudy.trim() !== "" || level !== "" || moreOpen;

  // reset saat open; initial focus ke title input
  useEffect(() => {
    if (!open) return;
    setTitle("");
    setType(null);
    setDescription("");
    setOutputLang(lang === "bm" ? "Bahasa Melayu" : "English");
    setCitationStyle("apa7");
    setLevel("");
    setFieldOfStudy("");
    setMoreOpen(false);
    setSubmitting(false);
    setErrTitle("");
    setErrType("");
    setErrDesc("");
    setSubmitErr("");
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
        (el) => el.offsetParent !== null || el.closest("[role='combobox']") !== null,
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

  const valid = title.trim() !== "" && type !== null && (type !== "others" || description.trim() !== "");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submitting) return;
    // error inline (aria-live polite di bawah field masing-masing)
    const eT = title.trim() === "" ? t(MODAL_COPY.errors.title) : "";
    const eTy = type === null ? t(MODAL_COPY.errors.type) : "";
    const eD = type === "others" && description.trim() === "" ? t(MODAL_COPY.errors.descOthers) : "";
    setErrTitle(eT);
    setErrType(eTy);
    setErrDesc(eD);
    setSubmitErr("");
    if (eT || eTy || eD) {
      if (eT) titleRef.current?.focus();
      return;
    }

    setSubmitting(true);
    try {
      // POST nyata — kontrak backend: output_language en|ms, sitaan apa7|…
      const ws = await createWorkspace({
        name: title.trim(),
        type: type!,
        description: description.trim() || undefined,
        output_language: normLang(outputLang),
        citation_style: citationStyle,
        level: level ? levelValue(level) : undefined,
        field_of_study: fieldOfStudy.trim() || undefined,
      });
      onClose();
      onCreated(ws);
    } catch (err) {
      // gagal: modal TETAP terbuka + pesan spesifik
      setSubmitting(false);
      if (err instanceof ApiError) {
        if (err.status === 0) setSubmitErr(t(MODAL_COPY.errors.offline));
        else if (err.status === 409) { setErrTitle(t(MODAL_COPY.errors.duplicate)); titleRef.current?.focus(); }
        else setSubmitErr(t(MODAL_COPY.errors.server));
      } else {
        setSubmitErr(t(MODAL_COPY.errors.server));
      }
    }
  }

  /** Bahasa apa pun → kunci API bila EN/BM, else simpan label (bebas, global product). */
  function normLang(v: string): string {
    const s = v.trim().toLowerCase();
    if (s === "en" || s === "english") return "en";
    if (s === "ms" || s === "bm" || s === "bahasa melayu" || s === "malay") return "ms";
    return v.trim().slice(0, 8);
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
  const isOthers = type === "others";

  // hindari mismatch SSR: render dialog hanya setelah mount client.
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
      {/* desktop centered / mobile bottom sheet — W20: kolom flex; header+footer
          shrink-0, body flex-1 overflow-y-auto (footer TIDAK ikut scroll). */}
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={`${uid}-title`}
        aria-describedby={`${uid}-sub`}
        className="w11-modal absolute inset-x-0 bottom-0 flex max-h-[92dvh] flex-col bg-[#F6F5F0] outline-none min-[900px]:relative min-[900px]:bottom-auto min-[900px]:max-h-[88vh] min-[900px]:w-[640px] min-[900px]:rounded-[12px] min-[900px]:border min-[900px]:border-[#DCDAD0]"
      >
        <form onSubmit={handleSubmit} noValidate className="flex min-h-0 flex-1 flex-col">
          {/* ---- Header (fixed) ---- */}
          <div className="flex shrink-0 items-start justify-between gap-4 border-b border-[#E6E4DA] px-6 pb-5 pt-6 min-[900px]:px-8">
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
              className="focus-visible:w9-focus -mr-2 -mt-1 flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-[8px] text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4]"
            >
              <V2Icon name="x" size={18} strokeWidth={1.8} />
            </button>
          </div>

          {/* ---- Body (scrollable) ---- */}
          <div className="flex min-h-0 flex-1 flex-col gap-6 overflow-y-auto px-6 py-6 min-[900px]:px-8">
            {/* 1. Title */}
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
                className={`h-11 w-full cursor-text rounded-[8px] border bg-[#FFFFFF] px-3 text-[14px] text-[#1A1A18] transition-colors duration-[120ms] placeholder:text-[#5C5B53] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60 ${
                  errTitle ? "border-[#A3291F]" : "border-[#DCDAD0]"
                }`}
              />
              {errTitle && (
                <p id={`${uid}-title-err`} role="alert" className="mt-1.5 text-[13px] leading-[1.4] text-[#A3291F]">
                  {errTitle}
                </p>
              )}
            </div>

            {/* 2. Type: 5 kartu (Others terakhir) */}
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
                      onClick={() => { setType(ty); setErrType(""); setErrDesc(""); }}
                      className={`w11-card flex cursor-pointer items-start gap-2.5 rounded-[12px] border p-3.5 text-left transition-colors duration-[120ms] focus-visible:w9-focus disabled:cursor-not-allowed disabled:opacity-60 ${
                        selected
                          ? "border-[#0E6F59] bg-[#EAF4F0]"
                          : "border-[#DCDAD0] bg-[#FFFFFF] hover:border-[#1A1A18]"
                      } ${ty === "others" ? "col-span-2" : ""}`}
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
              <p className="sr-only" aria-live="polite">{errType}</p>
              {errType && (
                <p id={`${uid}-type-err`} role="alert" className="mt-1.5 text-[13px] leading-[1.4] text-[#A3291F]">
                  {errType}
                </p>
              )}
            </div>

            {/* 3. Description (WAJIB bila Others) */}
            <div>
              <div className="mb-1.5 flex items-baseline justify-between gap-3">
                <label htmlFor={`${uid}-desc`} className="text-[13.5px] font-medium text-[#1A1A18]">
                  {t(isOthers ? MODAL_COPY.fields.descLabelOthers : MODAL_COPY.fields.descLabel)}
                  {!isOthers && <span className="font-normal text-[#5C5B53]"> · {lang === "bm" ? "pilihan" : "optional"}</span>}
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
                placeholder={t(isOthers ? MODAL_COPY.fields.descPlaceholderOthers : MODAL_COPY.fields.descPlaceholder)}
                aria-invalid={errDesc ? "true" : undefined}
                aria-describedby={errDesc ? `${uid}-desc-err` : undefined}
                disabled={submitting}
                onChange={(e) => { setDescription(e.target.value); if (errDesc) setErrDesc(""); }}
                className={`w-full resize-none cursor-text rounded-[8px] border bg-[#FFFFFF] px-3 py-2.5 text-[14px] leading-[1.5] text-[#1A1A18] transition-colors duration-[120ms] placeholder:text-[#5C5B53] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60 ${
                  errDesc ? "border-[#A3291F]" : "border-[#DCDAD0]"
                }`}
              />
              {errDesc && (
                <p id={`${uid}-desc-err`} role="alert" className="mt-1.5 text-[13px] leading-[1.4] text-[#A3291F]">
                  {errDesc}
                </p>
              )}
            </div>

            {/* 4. More options disclosure (di body — membesar mendorong scroll, bukan footer) */}
            <div className="border-t border-[#E6E4DA] pt-4">
              <button
                type="button"
                onClick={() => setMoreOpen((o) => !o)}
                aria-expanded={moreOpen}
                aria-controls={`${uid}-more`}
                disabled={submitting}
                className="focus-visible:w9-focus -ml-1 flex cursor-pointer items-center gap-1.5 rounded-[8px] px-1 py-1.5 text-[13.5px] font-medium text-[#3F3E38] transition-colors duration-[120ms] hover:text-[#1A1A18] disabled:cursor-not-allowed"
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
                    <LanguageCombobox
                      lang={lang}
                      value={outputLang}
                      onChange={setOutputLang}
                      disabled={submitting}
                      placeholder={t(MODAL_COPY.fields.outLangPlaceholder)}
                      note={t(MODAL_COPY.fields.outLangNote)}
                      quickPickLabel={t(MODAL_COPY.fields.outLangLabel)}
                    />
                  </div>
                  <div>
                    <label id={`${uid}-cite-label`} htmlFor={`${uid}-cite`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                      {t(MODAL_COPY.fields.citeLabel)}
                    </label>
                    <CitationSelect
                      value={citationStyle}
                      onChange={setCitationStyle}
                      disabled={submitting}
                      label={t(MODAL_COPY.fields.citeLabel)}
                    />
                    <p className="mt-1.5 text-[12.5px] leading-[1.4] text-[#5C5B53]">{t(MODAL_COPY.fields.citeNote)}</p>
                  </div>
                  <div>
                    <span id={`${uid}-level-label`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                      {t(MODAL_COPY.fields.levelLabel)}
                    </span>
                    <div
                      role="radiogroup"
                      aria-labelledby={`${uid}-level-label`}
                      className="flex flex-wrap gap-2"
                    >
                      {WS_LEVELS.map((l) => {
                        const sel = level === l;
                        return (
                          <button
                            key={l}
                            type="button"
                            role="radio"
                            aria-checked={sel}
                            tabIndex={sel ? 0 : -1}
                            disabled={submitting}
                            onClick={() => setLevel(sel ? "" : l)}
                            onKeyDown={(e) => {
                              if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
                                e.preventDefault();
                                const i = WS_LEVELS.indexOf(level === "" ? l : (level as WsLevel));
                                const next = (i + (e.key === "ArrowRight" ? 1 : -1) + WS_LEVELS.length) % WS_LEVELS.length;
                                setLevel(WS_LEVELS[next]!);
                              }
                            }}
                            className={`flex h-11 min-w-[110px] cursor-pointer items-center justify-center rounded-[8px] border px-3 text-[13.5px] transition-colors duration-[120ms] focus-visible:w9-focus disabled:cursor-not-allowed ${
                              sel
                                ? "border-[#1A1A18] bg-[#1A1A18] font-medium text-white"
                                : "border-[#DCDAD0] bg-[#FFFFFF] text-[#1A1A18] hover:bg-[#ECEBE4]"
                            }`}
                          >
                            {t(MODAL_COPY.levels[l])}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                  <div>
                    <label htmlFor={`${uid}-field`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                      {t(MODAL_COPY.fields.fieldLabel)}
                    </label>
                    <input
                      id={`${uid}-field`}
                      type="text"
                      value={fieldOfStudy}
                      maxLength={80}
                      placeholder={t(MODAL_COPY.fields.fieldPlaceholder)}
                      disabled={submitting}
                      onChange={(e) => setFieldOfStudy(e.target.value)}
                      className="h-11 w-full max-w-[280px] cursor-text rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 text-[14px] text-[#1A1A18] transition-colors duration-[120ms] placeholder:text-[#5C5B53] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60"
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* error submit (offline/server) — aria-live, modal tetap terbuka */}
            {submitErr && (
              <p role="alert" className="rounded-[8px] border border-[#A3291F] bg-[#FBECEA] px-3.5 py-2.5 text-[13.5px] leading-[1.4] text-[#A3291F]">
                {submitErr}
              </p>
            )}
          </div>

          {/* ---- Footer (fixed) — Cancel/Create kanan bawah ---- */}
          <div className="flex shrink-0 items-center justify-end gap-3 border-t border-[#E6E4DA] px-6 py-4 min-[900px]:px-8">
            <button
              type="button"
              onClick={requestClose}
              disabled={submitting}
              className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 text-[13.5px] font-medium text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {t(MODAL_COPY.cancel)}
            </button>
            <button
              type="submit"
              disabled={!valid || submitting}
              className="focus-visible:w9-focus flex h-11 min-w-[168px] cursor-pointer items-center justify-center gap-2 rounded-[8px] border border-[#0E6F59] bg-[#0E6F59] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:border-[#0B594A] hover:bg-[#0B594A] disabled:cursor-not-allowed disabled:border-[#DCDAD0] disabled:bg-[#E6E4DA] disabled:text-[#5C5B53]"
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
            className="w11-modal relative w-[min(400px,calc(100vw-48px))] rounded-[12px] border border-[#DCDAD0] bg-[#F6F5F0] p-6"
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
                className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 text-[13.5px] font-medium text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4]"
              >
                {t(MODAL_COPY.keep)}
              </button>
              <button
                type="button"
                onClick={() => { setConfirmOpen(false); onClose(); }}
                className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[8px] border border-[#A3291F] bg-[#A3291F] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:bg-[#8A1F16]"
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
