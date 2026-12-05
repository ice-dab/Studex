"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useLang } from "@/i18n";
import { API_BASE, ApiError, postLogin, postSignup } from "@/lib/api";
import { saveSession } from "@/lib/auth";

const USE_NEON_AUTH = process.env.NEXT_PUBLIC_AUTH_PROVIDER === "neon";

export type AuthMode = "sign-in" | "sign-up";
type SocialProvider = "google" | "microsoft";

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

// D2: ambil JWT Neon dari authClient lalu validasi ke backend dual-mode
// (resolve_token di deps.py/main.py current_user — semua endpoint /api/*).
// 200/404 = token diterima (user ada / belum ada profil); 401 = ditolak.
// Sukses -> saveSession(bearer) sehingga middleware QA-005 + authHeaders()
// melihat sesi. Gagal -> lempar supaya caller tampilkan error, jangan push.
export async function establishBackendSession(): Promise<void> {
  const { authClient } = await import("@/lib/auth/client");
  const { data } = await authClient.token();
  const jwt = data?.token;
  if (!jwt) throw new Error("neon auth: no JWT after sign-in");
  const res = await fetch(`${API_BASE}/api/profile`, {
    headers: { Authorization: `Bearer ${jwt}` },
  });
  // 404 = user valid tapi belum ada baris profil -> tetap sesi valid.
  if (res.status !== 200 && res.status !== 404) {
    throw new ApiError(res.status, `neon token exchange failed (${res.status})`);
  }
  saveSession(jwt);
}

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
  mode: AuthMode;
  locked: boolean; // transition running: ignore switch + language toggle
  onSwitch: (next: AuthMode) => void;
}

// AuthShell keys this component by mode, so field/error state resets on every switch.
export function AuthPanel({ mode, locked, onSwitch }: AuthPanelProps) {
  const { t, lang, setLang } = useLang();
  const router = useRouter();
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
  const [socialBusy, setSocialBusy] = useState<SocialProvider | null>(null);

  // D2: callback social (Google/Microsoft) — middleware QA-005 307 ke /login
  // setelah redirect provider karena cookie mirror belum ada. Saat AuthPanel
  // mount dengan sesi Neon valid di cookie SDK: establish backend session
  // (JWT -> dual-mode resolve) lalu push /dashboard. Sekali per mount.
  const socialCallbackDone = useRef(false);
  useEffect(() => {
    if (!USE_NEON_AUTH || socialCallbackDone.current) return;
    socialCallbackDone.current = true;
    if (localStorage.getItem("studex-token")) return; // legacy/neon session sudah ada
    establishBackendSession()
      .then(() => router.push("/dashboard"))
      .catch(() => { /* tidak ada sesi Neon valid -> form login normal */ });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const switchMode = (next: AuthMode) => {
    if (busy || locked) return;
    onSwitch(next); // shell pushes URL + runs the timeline; focus is set after it ends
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
      if (USE_NEON_AUTH) {
        const { authClient } = await import("@/lib/auth/client");
        const { data, error: neonError } =
          mode === "sign-up"
            ? await authClient.signUp.email({ email, password, name: name || email })
            : await authClient.signIn.email({ email, password });
        if (neonError) {
          if (neonError.code === "account_not_linked") setError(t("auth.accountNotLinked"));
          else if (neonError.code === "INVALID_EMAIL_OR_PASSWORD" || neonError.status === 401)
            setError(t("auth.invalid"));
          else if (neonError.code === "USER_ALREADY_EXISTS" || neonError.code === "USER_EXISTS" || neonError.status === 409)
            setError(t("auth.emailTaken"));
          else setError(t("auth.genericError"));
          return;
        }
        void data;
        // D2 (design-review 2026-12-05): amankan sesi FE. Ambil JWT Neon lalu
        // exchange ke backend dual-mode (resolve_token, 2b3581d): call ringan
        // GET /api/profile dengan JWT — 200 = dual-mode menerima token ->
        // saveSession(bearer). Tanpa ini: /dashboard -> 307 balik /login (loop).
        await establishBackendSession();
        router.push(mode === "sign-up" ? "/onboarding" : "/dashboard");
        return;
      }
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

  const signInSocial = async (provider: SocialProvider) => {
    if (busy || socialBusy || locked) return;
    setError(null);
    setSocialBusy(provider);
    try {
      const { authClient } = await import("@/lib/auth/client");
      const { data, error } = await authClient.signIn.social({
        provider,
        callbackURL: window.location.origin + "/dashboard",
      });
      if (error) {
        if (error.code === "account_not_linked") setError(t("auth.accountNotLinked"));
        else setError(t("auth.socialError"));
        setSocialBusy(null);
        return;
      }
      // berhasil: SDK navigasi ke redirect provider (data.redirect) atau callbackURL
      if (data?.url) window.location.href = data.url;
    } catch {
      setError(t("auth.socialError"));
      setSocialBusy(null);
    }
  };

  // Social sign-in (Neon only): Google + Microsoft, tanpa GitHub. Cukup di panel masuk.
  const socialButtons = USE_NEON_AUTH ? (
    <div className="ax-social">
      <button
        type="button"
        className="ax-social-btn"
        onClick={() => signInSocial("google")}
        disabled={socialBusy !== null}
        aria-label={t("auth.google")}
      >
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
          <path fill="#4285F4" d="M23.5 12.27c0-.85-.08-1.66-.22-2.45H12v4.64h6.45a5.5 5.5 0 0 1-2.4 3.62v3h3.87c2.27-2.09 3.58-5.17 3.58-8.8Z" />
          <path fill="#34A853" d="M12 24c3.24 0 5.96-1.08 7.95-2.9l-3.87-3a7.2 7.2 0 0 1-10.7-3.77H1.4v3.1A12 12 0 0 0 12 24Z" />
          <path fill="#FBBC05" d="M5.38 14.33a7.2 7.2 0 0 1 0-4.6V6.6H1.4a12 12 0 0 0 0 10.8l3.98-3.07Z" />
          <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.6 4.6 1.8l3.42-3.42A11.97 11.97 0 0 0 12 0 12 12 0 0 0 1.4 6.6l3.98 3.13A7.16 7.16 0 0 1 12 4.75Z" />
        </svg>
        <span>{socialBusy === "google" ? t("common.loading") : t("auth.google")}</span>
      </button>
      <button
        type="button"
        className="ax-social-btn"
        onClick={() => signInSocial("microsoft")}
        disabled={socialBusy !== null}
        aria-label={t("auth.microsoft")}
      >
        <svg viewBox="0 0 23 23" width="18" height="18" aria-hidden="true">
          <path fill="#F25022" d="M1 1h10.5v10.5H1z" />
          <path fill="#7FBA00" d="M12.5 1H23v10.5H12.5z" />
          <path fill="#00A4EF" d="M1 12.5h10.5V23H1z" />
          <path fill="#FFB900" d="M12.5 12.5H23V23H12.5z" />
        </svg>
        <span>{socialBusy === "microsoft" ? t("common.loading") : t("auth.microsoft")}</span>
      </button>
    </div>
  ) : null;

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
      {socialButtons}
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
      {socialButtons}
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
          onClick={() => !locked && setLang("en")}
        >
          EN
        </button>
        <button
          type="button"
          className={`ax-lang-btn ${lang === "ms" ? "ax-lang-on" : ""}`}
          aria-pressed={lang === "ms"}
          onClick={() => !locked && setLang("ms")}
        >
          BM
        </button>
      </div>
      {isSignIn ? signInForm : signUpForm}
    </div>
  );
}
