"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, postLogin, postSignup } from "@/lib/api";
import { saveSession } from "@/lib/auth";

export type AuthMode = "sign-in" | "sign-up";

/* Password strength (design.md §9): 1pt each — len≥8, len≥12, mixed case+digit, symbol. */
function strengthScore(pw: string): number {
  let s = 0;
  if (pw.length >= 8) s++;
  if (pw.length >= 12) s++;
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw) && /\d/.test(pw)) s++;
  if (/[^A-Za-z0-9]/.test(pw)) s++;
  return s;
}
const STRENGTH_KEYS = ["auth.strengthWeak", "auth.strengthFair", "auth.strengthGood", "auth.strengthStrong"];

function IconEye({ off = false }: { off?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z" />
      <circle cx="12" cy="12" r="3" />
      {off && <path d="m4 4 16 16" />}
    </svg>
  );
}

interface AuthPanelProps {
  initialMode: AuthMode;
}

export function AuthPanel({ initialMode }: AuthPanelProps) {
  const { t, lang, setLang } = useLang();
  const router = useRouter();
  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Component state (section 9): eye toggles, blur errors, confirm gating, terms.
  const [showPw, setShowPw] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [terms, setTerms] = useState(false);
  const [emailError, setEmailError] = useState<string | null>(null);
  const [pwError, setPwError] = useState<string | null>(null);
  const [confirmError, setConfirmError] = useState<string | null>(null);
  const [termsError, setTermsError] = useState<string | null>(null);

  // Keep local state in sync if the route changes elsewhere (e.g. Header link).
  useEffect(() => setMode(initialMode), [initialMode]);

  // §10.4 settle: focus the new form's headline after a mode switch.
  useEffect(() => {
    if (mode === "sign-up") {
      document.getElementById("ax-signup-name")?.focus();
    } else {
      document.getElementById("ax-login-id")?.focus();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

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
      setError(t("auth.mismatch"));
      return;
    }
    if (mode === "sign-up" && !terms) {
      setTermsError(t("auth.termsRequired"));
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
  const strength = strengthScore(password);
  const confirmDisabled = password.length === 0;

  const clearField = (field: "email" | "password" | "confirm" | "terms") => {
    if (field === "email") setEmailError(null);
    if (field === "password") setPwError(null);
    if (field === "confirm") setConfirmError(null);
    if (field === "terms") setTermsError(null);
  };

  const signInForm = (
    <form className="ax-form" onSubmit={submit} noValidate={false} key="signin">
      <p className="ax-eyebrow">{t("auth.eyebrowLogin")}</p>
      <h1 className="ax-headline">{t("auth.headlineLogin")}</h1>
      <p className="ax-sub">{t("auth.subLogin")}</p>

      <div className="ax-field-row">
        <label className="ax-label" htmlFor="ax-login-id">{t("auth.emailOrUsername")}</label>
        <div className={`ax-input-wrap ${emailError ? "ax-input-error" : ""}`}>
          <input
            id="ax-login-id"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            onBlur={() => { if (!email.trim()) setEmailError(t("err.required")); }}
            placeholder={t("auth.emailPlaceholder")}
            autoComplete="username"
            aria-invalid={emailError ? true : undefined}
            aria-describedby={emailError ? "ax-login-id-error" : undefined}
            className="ax-input"
          />
        </div>
        {emailError && (
          <p className="ax-helper-error" id="ax-login-id-error" aria-live="polite">{emailError}</p>
        )}
      </div>

      <div className="ax-field-row">
        <label className="ax-label" htmlFor="ax-login-pw">{t("auth.password")}</label>
        <div className={`ax-input-wrap ${pwError ? "ax-input-error" : ""}`}>
          <input
            id="ax-login-pw"
            type={showPw ? "text" : "password"}
            required
            value={password}
            onChange={(e) => { setPassword(e.target.value); clearField("password"); }}
            onBlur={() => { if (!password) setPwError(t("err.required")); }}
            placeholder={t("auth.password")}
            autoComplete="current-password"
            aria-invalid={pwError ? true : undefined}
            aria-describedby={pwError ? "ax-login-pw-error" : undefined}
            className="ax-input ax-has-toggle"
          />
          <button
            type="button"
            className="ax-eye"
            onClick={() => setShowPw((v) => !v)}
            aria-label={showPw ? t("auth.hidePassword") : t("auth.showPassword")}
            aria-pressed={showPw}
          >
            <IconEye off={showPw} />
          </button>
        </div>
        {pwError && (
          <p className="ax-helper-error" id="ax-login-pw-error" aria-live="polite">{pwError}</p>
        )}
      </div>

      {error && isSignIn && (
        <p role="alert" className="ax-error" aria-live="polite">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy} className="ax-submit ax-submit-ink">
        {busy ? t("auth.submitting") : t("auth.signInAction")}
      </button>
      <p className="ax-switch">
        {t("auth.needAccountQ")}{" "}
        <button type="button" className="ax-link" onClick={() => switchMode("sign-up")}>
          {t("nav.signup")}
        </button>
        {/* §8 locked copy: login link says "Sign up" */}
      </p>
    </form>
  );

  const signUpForm = (
    <form className="ax-form" onSubmit={submit} key="signup">
      <p className="ax-eyebrow">{t("auth.eyebrowSignup")}</p>
      <h1 className="ax-headline">{t("auth.headlineSignup")}</h1>
      <p className="ax-sub">{t("auth.subSignup")}</p>

      <div className="ax-field-row">
        <label className="ax-label" htmlFor="ax-signup-name">{t("auth.name")}</label>
        <div className="ax-input-wrap">
          <input
            id="ax-signup-name"
            type="text"
            required
            minLength={2}
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={t("auth.namePlaceholder")}
            autoComplete="name"
            className="ax-input"
          />
        </div>
      </div>

      <div className="ax-field-row">
        <label className="ax-label" htmlFor="ax-signup-email">{t("auth.email")}</label>
        <div className={`ax-input-wrap ${emailError ? "ax-input-error" : ""}`}>
          <input
            id="ax-signup-email"
            type="email"
            required
            value={email}
            onChange={(e) => { setEmail(e.target.value); clearField("email"); }}
            onBlur={() => { if (!email.trim()) setEmailError(t("err.required")); }}
            placeholder={t("auth.emailPlaceholder")}
            autoComplete="email"
            aria-invalid={emailError ? true : undefined}
            aria-describedby={emailError ? "ax-signup-email-error" : undefined}
            className="ax-input"
          />
        </div>
        {emailError && (
          <p className="ax-helper-error" id="ax-signup-email-error" aria-live="polite">{emailError}</p>
        )}
      </div>

      <div className="ax-field-row">
        <label className="ax-label" htmlFor="ax-signup-pw">{t("auth.password")}</label>
        <div className={`ax-input-wrap ${pwError ? "ax-input-error" : ""}`}>
          <input
            id="ax-signup-pw"
            type={showPw ? "text" : "password"}
            required
            minLength={8}
            value={password}
            onChange={(e) => { setPassword(e.target.value); clearField("password"); setConfirmError(null); }}
            onBlur={() => { if (!password) setPwError(t("err.required")); }}
            placeholder={t("auth.password")}
            autoComplete="new-password"
            aria-invalid={pwError ? true : undefined}
            aria-describedby={pwError ? "ax-signup-pw-error" : undefined}
            className="ax-input ax-has-toggle"
          />
          <button
            type="button"
            className="ax-eye"
            onClick={() => setShowPw((v) => !v)}
            aria-label={showPw ? t("auth.hidePassword") : t("auth.showPassword")}
            aria-pressed={showPw}
          >
            <IconEye off={showPw} />
          </button>
        </div>
        {pwError && (
          <p className="ax-helper-error" id="ax-signup-pw-error" aria-live="polite">{pwError}</p>
        )}
        {password && (
          <div className="ax-strength">
            <div className="ax-strength-track" aria-hidden="true">
              {[0, 1, 2, 3].map((i) => (
                <span key={i} className={`ax-strength-seg ${i < strength ? "ax-strength-on" : ""}`} />
              ))}
            </div>
            <p className="ax-strength-label">
              {t("auth.strength")} / {t(STRENGTH_KEYS[strength - 1] ?? "auth.strengthWeak")} · {t("auth.strengthHint")}
            </p>
          </div>
        )}
      </div>

      <div className="ax-field-row">
        <label className="ax-label" htmlFor="ax-signup-confirm">{t("auth.confirmLabel")}</label>
        <div className={`ax-input-wrap ${confirmError ? "ax-input-error" : ""}`}>
          <input
            id="ax-signup-confirm"
            type={showConfirm ? "text" : "password"}
            required
            minLength={8}
            disabled={confirmDisabled}
            value={confirm}
            onChange={(e) => { setConfirm(e.target.value); clearField("confirm"); }}
            onBlur={() => { if (confirm && confirm !== password) setConfirmError(t("auth.mismatch")); }}
            placeholder={t("auth.confirmPlaceholder")}
            autoComplete="new-password"
            aria-invalid={confirmError ? true : undefined}
            aria-describedby={confirmError ? "ax-signup-confirm-error" : undefined}
            className="ax-input ax-has-toggle"
          />
          <button
            type="button"
            className={`ax-eye ${confirmDisabled ? "ax-eye-disabled" : ""}`}
            disabled={confirmDisabled}
            onClick={() => setShowConfirm((v) => !v)}
            aria-label={showConfirm ? t("auth.hidePassword") : t("auth.showPassword")}
            aria-pressed={showConfirm}
            tabIndex={confirmDisabled ? -1 : 0}
          >
            <IconEye off={showConfirm} />
          </button>
        </div>
        {confirmError && (
          <p className="ax-helper-error" id="ax-signup-confirm-error" aria-live="polite">{confirmError}</p>
        )}
      </div>

      <div className={`ax-field-row ${termsError ? "ax-terms-error" : ""}`}>
        <label className="ax-terms">
          <input
            type="checkbox"
            checked={terms}
            onChange={(e) => { setTerms(e.target.checked); clearField("terms"); }}
            aria-invalid={termsError ? true : undefined}
            aria-describedby={termsError ? "ax-terms-error" : undefined}
          />
          <span>
            {t("auth.termsPrefix")} <a href="/terms" className="ax-link">{t("auth.termsName")}</a>
          </span>
        </label>
        {termsError && (
          <p className="ax-helper-error" id="ax-terms-error" aria-live="polite">{termsError}</p>
        )}
      </div>

      {error && !isSignIn && (
        <p role="alert" className="ax-error" aria-live="polite">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy} className="ax-submit ax-submit-green">
        {busy ? t("auth.signupSubmitting") : t("auth.createAccount")}
      </button>
      <p className="ax-switch">
        {t("auth.haveAccountQ")}{" "}
        <button type="button" className="ax-link" onClick={() => switchMode("sign-in")}>
          {t("auth.signInAction")}
        </button>
      </p>
    </form>
  );

  return (
    <div className="ax-panel">
      <div className="ax-lang" role="group" aria-label={t("auth.langToggle")}>
        <button
          type="button"
          className={`ax-lang-btn ${lang === "en" ? "ax-lang-on" : ""}`}
          aria-pressed={lang === "en"}
          onClick={() => setLang("en")}
        >
          EN
        </button>
        <button
          type="button"
          className={`ax-lang-btn ${lang === "ms" ? "ax-lang-on" : ""}`}
          aria-pressed={lang === "ms"}
          onClick={() => setLang("ms")}
        >
          BM
        </button>
      </div>
      {isSignIn ? signInForm : signUpForm}
    </div>
  );
}
