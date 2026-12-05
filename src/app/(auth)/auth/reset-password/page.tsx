"use client";

import Link from "next/link";
import { useState } from "react";
import { useLang } from "@/i18n";

const USE_NEON_AUTH = process.env.NEXT_PUBLIC_AUTH_PROVIDER === "neon";

// Reset-password minimal: token dari query ?token=; set password baru via Neon Auth.
export default function ResetPasswordPage() {
  const { t } = useLang();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password !== confirm) {
      setError(t("auth.mismatch"));
      return;
    }
    const token = new URLSearchParams(window.location.search).get("token");
    if (!USE_NEON_AUTH || !token) {
      setError(t("authpw.invalidLink"));
      return;
    }
    setBusy(true);
    try {
      const { authClient } = await import("@/lib/auth/client");
      const { error: neonError } = await authClient.resetPassword({ newPassword: password, token });
      if (neonError) {
        setError(t("authpw.invalidLink"));
        return;
      }
      setDone(true);
    } catch {
      setError(t("auth.genericError"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="ax-panel">
      <form className="ax-form" onSubmit={submit} noValidate={false}>
        <p className="ax-eyebrow">{t("auth.eyebrowLogin")}</p>
        <h1 className="ax-headline">{t("authpw.resetTitle")}</h1>
        <p className="ax-sub">{t("authpw.resetSub")}</p>

        {done ? (
          <p role="status" className="ax-switch" aria-live="polite">
            {t("authpw.resetDone")}
          </p>
        ) : (
          <>
            <div className="ax-field-row">
              <label className="ax-label" htmlFor="ax-reset-pw">{t("auth.password")}</label>
              <div className={`ax-input-wrap ${error ? "ax-input-error" : ""}`}>
                <input
                  id="ax-reset-pw"
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t("auth.password")}
                  autoComplete="new-password"
                  className="ax-input"
                />
              </div>
            </div>
            <div className="ax-field-row">
              <label className="ax-label" htmlFor="ax-reset-confirm">{t("auth.confirmLabel")}</label>
              <div className={`ax-input-wrap ${error ? "ax-input-error" : ""}`}>
                <input
                  id="ax-reset-confirm"
                  type="password"
                  required
                  minLength={8}
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                  placeholder={t("auth.confirmPlaceholder")}
                  autoComplete="new-password"
                  className="ax-input"
                />
              </div>
            </div>
            {error && (
              <p role="alert" className="ax-error" aria-live="polite">{error}</p>
            )}
            <button type="submit" disabled={busy} className="ax-submit ax-submit-ink">
              {busy ? t("common.loading") : t("authpw.save")}
            </button>
          </>
        )}
        <p className="ax-switch">
          <Link href="/login" className="ax-link">{t("auth.signInAction")}</Link>
        </p>
      </form>
    </div>
  );
}
