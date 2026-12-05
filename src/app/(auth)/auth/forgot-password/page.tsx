"use client";

import Link from "next/link";
import { useState } from "react";
import { useLang } from "@/i18n";

const USE_NEON_AUTH = process.env.NEXT_PUBLIC_AUTH_PROVIDER === "neon";

// Forgot-password minimal: kirim request reset via Neon Auth; tanpa email provider lokal = pesan generik.
export default function ForgotPasswordPage() {
  const { t } = useLang();
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!USE_NEON_AUTH) {
      setError(t("auth.genericError"));
      return;
    }
    setBusy(true);
    try {
      const { authClient } = await import("@/lib/auth/client");
      // SDK @neon/auth: forgetPassword adalah namespace, endpoint OTP: forgetPassword.emailOtp({ email })
      const { error: neonError } = await authClient.forgetPassword.emailOtp({ email });
      if (neonError) {
        setError(t("auth.genericError"));
        return;
      }
      setSent(true);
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
        <h1 className="ax-headline">{t("authpw.forgotTitle")}</h1>
        <p className="ax-sub">{t("authpw.forgotSub")}</p>

        {sent ? (
          <p role="status" className="ax-switch" aria-live="polite">
            {t("authpw.sent")}
          </p>
        ) : (
          <>
            <div className="ax-field-row">
              <label className="ax-label" htmlFor="ax-forgot-email">{t("auth.email")}</label>
              <div className={`ax-input-wrap ${error ? "ax-input-error" : ""}`}>
                <input
                  id="ax-forgot-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder={t("auth.emailPlaceholder")}
                  autoComplete="email"
                  className="ax-input"
                />
              </div>
            </div>
            {error && (
              <p role="alert" className="ax-error" aria-live="polite">{error}</p>
            )}
            <button type="submit" disabled={busy} className="ax-submit ax-submit-ink">
              {busy ? t("common.loading") : t("authpw.send")}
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
