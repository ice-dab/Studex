"use client";
// M8: seksi Account di Settings: Log out (kembali ke landing) + Hapus akun (konfirmasi + password).
// DELETE /api/account butuh {password, confirm:true}; 403 = password salah; 404/405 = server belum punya.
import { useState } from "react";
import { useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { deleteAccount, deleteUnavailable } from "@/lib/workspace";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { ConfirmDialog } from "./ConfirmDialog";
import { M, tr } from "./copy";

// Kontrak backend DeleteAccountRequest = {password, confirm:true}; kata ini murni gerbang UI.
const WORD = "HAPUS";

export function AccountSection() {
  const { lang } = useLang();
  const [open, setOpen] = useState(false);
  const [pw, setPw] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const logout = () => { clearSession(); window.location.href = "/"; };

  const confirm = async () => {
    if (!pw) { setErr(tr(lang, M.pwRequired)); return; }
    setBusy(true);
    setErr(null);
    try {
      await deleteAccount(pw);
      clearSession();
      window.location.href = "/";
    } catch (e) {
      if (e instanceof ApiError && e.status === 403) setErr(tr(lang, M.pwWrong));
      else setErr(tr(lang, deleteUnavailable(e) ? M.delNA : M.delFail));
      setBusy(false);
    }
  };

  return (
    <section className="v2-card flex max-w-xl flex-col gap-4 p-5 min-[600px]:p-6" aria-labelledby="set-acct-h">
      <div>
        <h2 id="set-acct-h" className="v2-h3">{tr(lang, M.acct)}</h2>
        <p className="mt-1 text-[16px] text-[var(--ink-2)]">{tr(lang, M.acctSub)}</p>
      </div>
      <div className="flex flex-wrap gap-2">
        <button type="button" onClick={logout} className="v2-btn-secondary">
          <V2Icon name="logout" size={16} strokeWidth={1.6} />{tr(lang, M.logout)}
        </button>
        <button
          type="button" onClick={() => { setPw(""); setErr(null); setOpen(true); }}
          className="v2-btn-secondary !border-[var(--bad-fg)] !text-[var(--bad-fg)] hover:!bg-[var(--bad-bg)]"
        >
          <V2Icon name="trash" size={16} strokeWidth={1.6} />{tr(lang, M.delAcct)}
        </button>
      </div>
      <ConfirmDialog
        open={open} title={tr(lang, M.delAcctT)} body={tr(lang, M.delAcctB)} busy={busy} error={err}
        confirmLabel={busy ? tr(lang, M.deleting) : tr(lang, M.delAcct)} cancelLabel={tr(lang, M.cancel)}
        expected={WORD} typeLabel={tr(lang, M.typeToConfirm)} extraDisabled={!pw}
        onConfirm={() => void confirm()} onCancel={() => setOpen(false)}
      >
        <label className="v2-label">
          {tr(lang, M.password)}
          <input
            type="password" autoComplete="current-password" className="v2-input !min-h-11 !text-[16px]" value={pw} disabled={busy}
            onChange={(e) => setPw(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") void confirm(); }}
            aria-invalid={err ? true : undefined}
          />
        </label>
      </ConfirmDialog>
    </section>
  );
}
