"use client";
// M8: tombol hapus + dialog konfirmasi + state busy/galat/endpoint-belum-ada, satu komponen.
// Dipakai workspace, project, sesi, item library. run() melempar bila gagal.
import { useState } from "react";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { ApiError } from "@/lib/api";
import { deleteUnavailable } from "@/lib/workspace";
import { ConfirmDialog } from "./ConfirmDialog";
import { M, tr, type L, type Pair } from "./copy";

export function DeleteAction({
  lang, label, title, body, run, onDone, onAuthError, withText, expected,
}: {
  lang: L; label: string; title: Pair; body: Pair;
  run: () => Promise<unknown>; onDone: () => void; onAuthError?: (e: unknown) => boolean; withText?: boolean; expected?: string;
}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const confirm = async () => {
    setBusy(true);
    setErr(null);
    try {
      await run();
      setOpen(false);
      onDone();
    } catch (e) {
      if (onAuthError?.(e)) return;
      setErr(tr(lang, deleteUnavailable(e) ? M.delNA : M.delFail));
      if (e instanceof ApiError && e.status === 404 && !deleteUnavailable(e)) { setOpen(false); onDone(); } // sudah hilang di server
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <button
        type="button" aria-label={label} title={label} onClick={() => { setErr(null); setOpen(true); }}
        className={`flex h-11 shrink-0 items-center justify-center gap-2 rounded-[var(--radius-sm)] text-[16px] text-[var(--bad-fg)] hover:bg-[var(--bad-bg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--accent)] ${withText ? "px-3" : "w-11"}`}
      >
        <V2Icon name="trash" size={18} strokeWidth={1.6} />
        {withText && <span>{label}</span>}
      </button>
      <ConfirmDialog
        open={open} title={tr(lang, title)} body={tr(lang, body)} busy={busy} error={err}
        confirmLabel={busy ? tr(lang, M.deleting) : tr(lang, M.delete)} cancelLabel={tr(lang, M.cancel)}
        expected={expected} typeLabel={expected === undefined ? undefined : tr(lang, M.typeToConfirm)}
        onConfirm={() => void confirm()} onCancel={() => setOpen(false)}
      />
    </>
  );
}
