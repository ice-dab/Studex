"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, postLogin, postSignup } from "@/lib/api";
import { saveSession } from "@/lib/auth";

export type AuthMode = "sign-in" | "sign-up";

// Inline SVG icons (no CDN, no icon library).
function IconUser({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c0-4 3.6-6.5 8-6.5s8 2.5 8 6.5" />
    </svg>
  );
}

function IconMail({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <path d="m3 7 9 6 9-6" />
    </svg>
  );
}

function IconLock({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <rect x="4" y="10" width="16" height="10" rx="2" />
      <path d="M8 10V7a4 4 0 0 1 8 0v3" />
    </svg>
  );
}

interface AuthPanelProps {
  initialMode: AuthMode;
}

export function AuthPanel({ initialMode }: AuthPanelProps) {
  const { t } = useLang();
  const router = useRouter();
  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Keep local state in sync if the route changes elsewhere (e.g. Header link).
  useEffect(() => setMode(initialMode), [initialMode]);

  const switchMode = (next: AuthMode) => {
    if (busy) return;
    setError(null);
    setMode(next);
    router.replace(next === "sign-in" ? "/login" : "/signup", { scroll: false });
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (mode === "sign-up" && password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      const res =
        mode === "sign-up" ? await postSignup(email, password, name || undefined) : await postLogin(email, password);
      saveSession(res.token);
      router.push(mode === "sign-up" ? "/onboarding" : "/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 409) setError(t("auth.emailTaken"));
        else if (err.status === 401 || err.status === 422) setError(t("auth.invalid"));
        else setError(t("auth.genericError"));
      } else {
        setError(t("auth.genericError"));
      }
    } finally {
      setBusy(false);
    }
  };

  const isSignIn = mode === "sign-in";

  const signInForm = (
    <form className="auth-form" onSubmit={submit} noValidate={false} key="signin">
      <h2 className="auth-form-title">{t("auth.loginTitle")}</h2>
      <label className="auth-field">
        <span className="sr-only">{t("auth.email")}</span>
        <IconMail />
        <input
          type="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder={t("auth.email")}
          autoComplete="email"
        />
      </label>
      <label className="auth-field">
        <span className="sr-only">{t("auth.password")}</span>
        <IconLock />
        <input
          type="password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder={t("auth.password")}
          autoComplete="current-password"
        />
      </label>
      {error && isSignIn && (
        <p role="alert" className="auth-error">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy} className="auth-submit">
        {busy ? t("auth.submitting") : t("auth.loginTitle")}
      </button>
      <p className="auth-switch">
        {t("auth.needAccountQ")}{" "}
        <button type="button" onClick={() => switchMode("sign-up")}>
          {t("nav.signup")}
        </button>
      </p>
    </form>
  );

  const signUpForm = (
    <form className="auth-form" onSubmit={submit} key="signup">
      <h2 className="auth-form-title">{t("auth.signupTitle")}</h2>
      <label className="auth-field">
        <span className="sr-only">{t("auth.name")}</span>
        <IconUser />
        <input
          type="text"
          required
          minLength={2}
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder={t("auth.name")}
          autoComplete="name"
        />
      </label>
      <label className="auth-field">
        <span className="sr-only">{t("auth.email")}</span>
        <IconMail />
        <input
          type="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder={t("auth.email")}
          autoComplete="email"
        />
      </label>
      <label className="auth-field">
        <span className="sr-only">{t("auth.password")}</span>
        <IconLock />
        <input
          type="password"
          required
          minLength={8}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder={t("auth.password")}
          autoComplete="new-password"
        />
      </label>
      <label className="auth-field">
        <span className="sr-only">Confirm password</span>
        <IconLock />
        <input
          type="password"
          required
          minLength={8}
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
          placeholder="Confirm password"
          autoComplete="new-password"
        />
      </label>
      {error && !isSignIn && (
        <p role="alert" className="auth-error">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy} className="auth-submit">
        {busy ? t("auth.signupSubmitting") : t("nav.signup")}
      </button>
      <p className="auth-switch">
        {t("auth.haveAccountQ")}{" "}
        <button type="button" onClick={() => switchMode("sign-in")}>
          {t("nav.login")}
        </button>
      </p>
    </form>
  );

  return (
    <div className="auth-shell">
    <div className={`auth-container ${isSignIn ? "sign-in-mode" : "sign-up-mode"}`}>
      <div className="auth-forms">
        <div className="auth-form-col auth-signin-col">{signInForm}</div>
        <div className="auth-form-col auth-signup-col">{signUpForm}</div>
      </div>
      <div className="auth-overlay">
        <div className="auth-panel auth-panel-left">
          <h1 className="auth-welcome">Join with us</h1>
          <p className="auth-tagline">
            Create an account to start credible research with Studex.
          </p>
          <button type="button" className="auth-overlay-btn" onClick={() => switchMode("sign-in")}>
            {t("nav.login")}
          </button>
        </div>
        <div className="auth-panel auth-panel-right">
          <h1 className="auth-welcome">Welcome back</h1>
          <p className="auth-tagline">
            Enter your details to continue your research.
          </p>
          <button type="button" className="auth-overlay-btn" onClick={() => switchMode("sign-up")}>
            {t("nav.signup")}
          </button>
        </div>
      </div>
    </div>
    </div>
  );
}
