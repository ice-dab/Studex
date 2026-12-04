"use client";
// M8: dialog konfirmasi hapus. <dialog> native (showModal): fokus terkunci + Escape gratis.
// children = isi tambahan (mis. input password akun). busy/error dikendalikan pemanggil.
import { useEffect, useId, useRef } from "react";
import type { ReactNode } from "react";

export function ConfirmDialog({
  open, title, body, confirmLabel, cancelLabel, busy, error, onConfirm, onCancel, children,
}: {
  open: boolean; title: string; body: string; confirmLabel: string; cancelLabel: string;
  busy?: boolean; error?: string | null; onConfirm: () => void; onCancel: () => void; children?: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref} role="alertdialog" aria-labelledby={`${id}-t`} aria-describedby={`${id}-b`}
      onCancel={(e) => { e.preventDefault(); if (!busy) onCancel(); }}
      onClick={(e) => { if (e.target === ref.current && !busy) onCancel(); }}
      className="m-auto w-[min(440px,calc(100vw-32px))] rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-0 text-[var(--ink)] backdrop:bg-[#1A1A18]/40"
    >
      {open && (
        <div className="flex flex-col gap-4 p-5">
          <h2 id={`${id}-t`} className="font-[family-name:var(--font-serif-v2)] text-[22px] font-normal leading-tight">{title}</h2>
          <p id={`${id}-b`} className="text-[16px] text-[var(--ink-2)]">{body}</p>
          {children}
          {error && <p role="alert" className="v2-error px-3 py-2 text-[16px]">{error}</p>}
          <div className="flex flex-wrap justify-end gap-2">
            <button type="button" autoFocus onClick={onCancel} disabled={busy} className="v2-btn-secondary">{cancelLabel}</button>
            <button type="button" onClick={onConfirm} disabled={busy} className="v2-btn !border-[var(--bad-fg)] !bg-[var(--bad-fg)] hover:!bg-[#8A2119]">{confirmLabel}</button>
          </div>
        </div>
      )}
    </dialog>
  );
}
