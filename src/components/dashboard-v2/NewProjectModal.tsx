// RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
"use client";
/* W20: modal "New project" (spec §2):
   - Dari DALAM workspace (props.workspaceId): create langsung di workspace itu,
     TANPA picker.
   - Dari global (dashboard/TopBar): dropdown workspace WAJIB (semua workspace
     nyata by name), preselect workspace terakhir DIBUKA (last_opened_at).
   - Header fixed, body scroll, footer fixed (Cancel/Create kanan bawah) — pola
     sama NewWorkspaceModal. Validasi inline, spinner, gagal tetap terbuka. */

import { useEffect, useId, useRef, useState } from "react";
import { COPY, pick, type Lang } from "./i18n";
import { V2Icon } from "./icons";
import { createProject, type WsProject, type WsWorkspace } from "@/lib/workspace";
import { ApiError } from "@/lib/api";

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

const P = {
  eyebrow: ["NEW PROJECT", "PROJEK BAHARU"],
  title: ["Start a project.", "Mulakan projek."],
  sub: [
    "A project is one topic inside a workspace — a chapter, an assignment, or an entry.",
    "Projek ialah satu topik dalam ruang kerja — satu bab, satu tugasan, atau satu entri.",
  ],
  close: ["Close", "Tutup"],
  cancel: ["Cancel", "Batal"],
  create: ["Create project", "Cipta projek"],
  creating: ["Creating…", "Mencipta…"],
  nameLabel: ["Project name", "Nama projek"],
  namePlaceholder: ["e.g. Chapter 1 — Introduction", "cth. Bab 1 — Pengenalan"],
  wsLabel: ["Workspace", "Ruang kerja"],
  errName: ["Give your project a name.", "Beri nama projek anda."],
  errWs: ["Choose a workspace.", "Pilih satu ruang kerja."],
  errDup: ["This workspace already has a project with this name.", "Ruang kerja ini sudah ada projek dengan nama ini."],
  errOffline: ["You appear to be offline. Check your connection and try again.", "Nampaknya anda di luar talian. Semak sambungan dan cuba lagi."],
  errServer: ["We couldn't create this project. Please try again.", "Kami tidak dapat mencipta projek ini. Sila cuba lagi."],
  emptyWs: ["No workspace yet. Create a workspace first.", "Belum ada ruang kerja. Cipta ruang kerja dahulu."],
  dirtyTitle: ["Discard this project?", "Buang projek ini?"],
  dirtyBody: [
    "You have unsaved details. Closing the form will discard them.",
    "Anda ada butiran belum disimpan. Menutup borang akan membuangnya.",
  ],
  discard: ["Discard", "Buang"],
  keep: ["Keep editing", "Teruskan mengedit"],
} as const;

export interface NewProjectModalProps {
  open: boolean;
  onClose: () => void;
  /** dipanggil setelah POST sukses — parent navigasi ke project. */
  onCreated: (p: WsProject, wid: string) => void;
  lang: Lang;
  /** mode "dari dalam workspace": tanpa picker. */
  workspace?: { id: string; name: string };
  /** mode global: daftar workspace nyata (caller fetch / sort last_opened_at desc). */
  workspaces?: WsWorkspace[];
}

export function NewProjectModal({ open, onClose, onCreated, lang, workspace, workspaces }: NewProjectModalProps) {
  const t = (pair: readonly [string, string]) => pick(lang, pair);
  const uid = useId();
  const picker = !workspace;

  const [name, setName] = useState("");
  const [wid, setWid] = useState<string>("");
  const [submitting, setSubmitting] = useState(false);
  const [errName, setErrName] = useState("");
  const [errWs, setErrWs] = useState("");
  const [submitErr, setSubmitErr] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [wsMenuOpen, setWsMenuOpen] = useState(false);

  const dialogRef = useRef<HTMLDivElement | null>(null);
  const nameRef = useRef<HTMLInputElement | null>(null);
  const confirmDialogRef = useRef<HTMLDivElement | null>(null);
  const wsMenuRef = useRef<HTMLDivElement | null>(null);

  // urut preselect: last_opened_at desc (nulls last), fallback urutan caller
  const sorted = (workspaces ?? []).slice().sort((a, b) => {
    const av = a.last_opened_at ?? "";
    const bv = b.last_opened_at ?? "";
    if (av === bv) return 0;
    if (!av) return 1;
    if (!bv) return -1;
    return av < bv ? 1 : -1;
  });

  // reset saat open; preselect workspace terakhir dibuka (mode global)
  useEffect(() => {
    if (!open) return;
    setName("");
    setWid(sorted[0]?.id ?? "");
    setSubmitting(false);
    setErrName("");
    setErrWs("");
    setSubmitErr("");
    setConfirmOpen(false);
    setWsMenuOpen(false);
    const id = window.setTimeout(() => nameRef.current?.focus(), 30);
    return () => window.clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, workspace?.id, workspaces]);

  const dirty = name.trim() !== "" || (picker && wid !== "" && wid !== sorted[0]?.id);

  // esc / focus trap / scroll lock — pola NewWorkspaceModal
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (confirmOpen) { setConfirmOpen(false); return; }
      if (wsMenuOpen) { setWsMenuOpen(false); return; }
      requestClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, confirmOpen, wsMenuOpen, dirty, submitting]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Tab") return;
      const active = confirmOpen ? confirmDialogRef.current : dialogRef.current;
      if (!active) return;
      const els = Array.from(active.querySelectorAll<HTMLElement>(FOCUSABLE)).filter((el) => el.offsetParent !== null);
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

  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = prev; };
  }, [open]);

  // klik luar menu workspace → tutup
  useEffect(() => {
    if (!wsMenuOpen) return;
    const onDoc = (e: MouseEvent) => {
      if (wsMenuRef.current && !wsMenuRef.current.contains(e.target as Node)) setWsMenuOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, [wsMenuOpen]);

  function requestClose() {
    if (submitting) return;
    if (dirty) setConfirmOpen(true);
    else onClose();
  }

  const chosen = picker ? sorted.find((w) => w.id === wid) ?? null : workspace ?? null;
  const valid = name.trim() !== "" && chosen !== null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submitting || !chosen) return;
    const eN = name.trim() === "" ? t(P.errName) : "";
    const eW = picker && !chosen ? t(P.errWs) : "";
    setErrName(eN);
    setErrWs(eW);
    setSubmitErr("");
    if (eN || eW) { if (eN) nameRef.current?.focus(); return; }
    setSubmitting(true);
    try {
      const p = await createProject(chosen.id, name.trim());
      onClose();
      onCreated(p, chosen.id);
    } catch (err) {
      setSubmitting(false);
      if (err instanceof ApiError) {
        if (err.status === 0) setSubmitErr(t(P.errOffline));
        else if (err.status === 409) { setErrName(t(P.errDup)); nameRef.current?.focus(); }
        else setSubmitErr(t(P.errServer));
      } else setSubmitErr(t(P.errServer));
    }
  }

  const [mounted, setMounted] = useState(false);
  useEffect(() => { setMounted(true); }, []);
  if (!open || !mounted) return null;

  return (
    <div className="w11-overlay fixed inset-0 z-[60] flex min-[900px]:items-center min-[900px]:justify-center">
      <div className="w11-backdrop absolute inset-0 bg-[#1A1A18]/30" onClick={() => requestClose()} aria-hidden="true" />
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={`${uid}-title`}
        aria-describedby={`${uid}-sub`}
        className="w11-modal absolute inset-x-0 bottom-0 flex max-h-[92dvh] flex-col bg-[#F6F5F0] outline-none min-[900px]:relative min-[900px]:bottom-auto min-[900px]:max-h-[88vh] min-[900px]:w-[560px] min-[900px]:rounded-[12px] min-[900px]:border min-[900px]:border-[#DCDAD0]"
      >
        <form onSubmit={handleSubmit} noValidate className="flex min-h-0 flex-1 flex-col">
          {/* Header fixed */}
          <div className="flex shrink-0 items-start justify-between gap-4 border-b border-[#E6E4DA] px-6 pb-5 pt-6 min-[900px]:px-8">
            <div>
              <p className="w9-eyebrow">{t(P.eyebrow)}</p>
              <h2 id={`${uid}-title`} style={{ fontFamily: "var(--font-newsreader), Georgia, serif" }} className="mt-2 text-[28px] leading-[1.15] tracking-[-0.01em] text-[#1A1A18]">
                {t(P.title)}
              </h2>
              <p id={`${uid}-sub`} className="mt-1.5 max-w-[420px] text-[14px] leading-[1.45] text-[#3F3E38]">{t(P.sub)}</p>
            </div>
            <button
              type="button"
              onClick={requestClose}
              aria-label={t(P.close)}
              className="focus-visible:w9-focus -mr-2 -mt-1 flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-[8px] text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4]"
            >
              <V2Icon name="x" size={18} strokeWidth={1.8} />
            </button>
          </div>

          {/* Body scrollable */}
          <div className="flex min-h-0 flex-1 flex-col gap-6 overflow-y-auto px-6 py-6 min-[900px]:px-8">
            {/* Workspace: picker global WAJIB / fixed saat dari dalam workspace */}
            {picker ? (
              sorted.length === 0 ? (
                <p className="rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 py-3 text-[13.5px] leading-[1.45] text-[#3F3E38]">
                  {t(P.emptyWs)}
                </p>
              ) : (
                <div ref={wsMenuRef} className="relative">
                  <span id={`${uid}-ws-label`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                    {t(P.wsLabel)}
                  </span>
                  <button
                    type="button"
                    role="combobox"
                    aria-haspopup="listbox"
                    aria-expanded={wsMenuOpen}
                    aria-labelledby={`${uid}-ws-label`}
                    aria-invalid={errWs ? "true" : undefined}
                    disabled={submitting}
                    onClick={() => setWsMenuOpen((o) => !o)}
                    className={`flex h-11 w-full cursor-pointer items-center justify-between gap-2 rounded-[8px] border bg-[#FFFFFF] px-3 text-left text-[14px] text-[#1A1A18] transition-colors duration-[120ms] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60 ${
                      errWs ? "border-[#A3291F]" : "border-[#DCDAD0]"
                    }`}
                  >
                    <span className="truncate">{chosen ? chosen.name : t(P.wsLabel)}</span>
                    <span aria-hidden="true" className="shrink-0 text-[#5C5B53]">
                      <V2Icon name="chevron" size={12} strokeWidth={1.8} />
                    </span>
                  </button>
                  {errWs && (
                    <p role="alert" className="mt-1.5 text-[13px] leading-[1.4] text-[#A3291F]">{errWs}</p>
                  )}
                  {wsMenuOpen && (
                    <ul
                      role="listbox"
                      aria-labelledby={`${uid}-ws-label`}
                      className="absolute left-0 top-[64px] z-20 max-h-[240px] w-full overflow-y-auto rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] py-1 shadow-[0_6px_18px_rgba(26,26,24,0.10)]"
                    >
                      {sorted.map((w) => (
                        <li
                          key={w.id}
                          role="option"
                          aria-selected={w.id === wid}
                          tabIndex={-1}
                          onClick={() => { setWid(w.id); setWsMenuOpen(false); setErrWs(""); }}
                          onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setWid(w.id); setWsMenuOpen(false); setErrWs(""); } }}
                          className="flex min-h-[44px] cursor-pointer items-center justify-between gap-2 px-3 text-[14px] text-[#1A1A18] hover:bg-[#ECEBE4] focus:w9-focus focus:bg-[#ECEBE4] focus:outline-none"
                        >
                          <span className="truncate">{w.name}</span>
                          {w.id === wid && <span aria-hidden="true" className="font-mono text-[11px] text-[#0E6F59]">✓</span>}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )
            ) : (
              <div>
                <span id={`${uid}-ws-fixed`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                  {t(P.wsLabel)}
                </span>
                <p aria-labelledby={`${uid}-ws-fixed`} className="flex h-11 w-full items-center rounded-[8px] border border-[#DCDAD0] bg-[#ECEBE4] px-3 text-[14px] text-[#1A1A18]">
                  <span className="truncate">{workspace.name}</span>
                </p>
              </div>
            )}

            {/* Nama project */}
            <div>
              <label htmlFor={`${uid}-name`} className="mb-1.5 block text-[13.5px] font-medium text-[#1A1A18]">
                {t(P.nameLabel)}
              </label>
              <input
                ref={nameRef}
                id={`${uid}-name`}
                type="text"
                value={name}
                maxLength={200}
                placeholder={t(P.namePlaceholder)}
                aria-invalid={errName ? "true" : undefined}
                aria-describedby={errName ? `${uid}-name-err` : undefined}
                disabled={submitting}
                onChange={(e) => { setName(e.target.value); if (errName) setErrName(""); }}
                className={`h-11 w-full cursor-text rounded-[8px] border bg-[#FFFFFF] px-3 text-[14px] text-[#1A1A18] transition-colors duration-[120ms] placeholder:text-[#5C5B53] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60 ${
                  errName ? "border-[#A3291F]" : "border-[#DCDAD0]"
                }`}
              />
              {errName && (
                <p id={`${uid}-name-err`} role="alert" className="mt-1.5 text-[13px] leading-[1.4] text-[#A3291F]">
                  {errName}
                </p>
              )}
            </div>

            {submitErr && (
              <p role="alert" className="rounded-[8px] border border-[#A3291F] bg-[#FBECEA] px-3.5 py-2.5 text-[13.5px] leading-[1.4] text-[#A3291F]">
                {submitErr}
              </p>
            )}
          </div>

          {/* Footer fixed */}
          <div className="flex shrink-0 items-center justify-end gap-3 border-t border-[#E6E4DA] px-6 py-4 min-[900px]:px-8">
            <button
              type="button"
              onClick={requestClose}
              disabled={submitting}
              className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 text-[13.5px] font-medium text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {t(P.cancel)}
            </button>
            <button
              type="submit"
              disabled={!valid || submitting}
              className="focus-visible:w9-focus flex h-11 min-w-[168px] cursor-pointer items-center justify-center gap-2 rounded-[8px] border border-[#0E6F59] bg-[#0E6F59] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:border-[#0B594A] hover:bg-[#0B594A] disabled:cursor-not-allowed disabled:border-[#DCDAD0] disabled:bg-[#E6E4DA] disabled:text-[#5C5B53]"
            >
              {submitting ? (
                <>
                  <span aria-hidden="true" className="w11-spinner" />
                  <span className="sr-only" aria-live="polite">{t(P.creating)}</span>
                  {t(P.creating)}
                </>
              ) : (
                t(P.create)
              )}
            </button>
          </div>
        </form>
      </div>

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
            <h3 id={`${uid}-dirty-title`} className="font-serif text-[20px] leading-[1.2] text-[#1A1A18]">{t(P.dirtyTitle)}</h3>
            <p className="mt-1.5 text-[14px] leading-[1.45] text-[#3F3E38]">{t(P.dirtyBody)}</p>
            <div className="mt-5 flex justify-end gap-3">
              <button
                type="button"
                autoFocus
                onClick={() => setConfirmOpen(false)}
                className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3.5 text-[13.5px] font-medium text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4]"
              >
                {t(P.keep)}
              </button>
              <button
                type="button"
                onClick={() => { setConfirmOpen(false); onClose(); }}
                className="focus-visible:w9-focus flex h-11 cursor-pointer items-center rounded-[8px] border border-[#A3291F] bg-[#A3291F] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:bg-[#8A1F16]"
              >
                {t(P.discard)}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
