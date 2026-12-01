"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, postSignup } from "@/lib/api";
import { saveSession } from "@/lib/auth";

export default function SignupPage() {
  const { t } = useLang();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await postSignup(email, password, name || undefined);
      saveSession(res.token);
      router.push("/onboarding");
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) setError(t("auth.emailTaken"));
      else if (err instanceof ApiError && err.status === 422) setError(t("auth.genericError"));
      else setError(t("auth.genericError"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="mx-auto flex w-full max-w-sm flex-col gap-4 py-16" onSubmit={submit}>
      <h1 className="font-serif text-2xl font-bold">{t("auth.signupTitle")}</h1>
      <label className="field-label">
        {t("auth.name")}
        <input
          type="text"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="field-input"
          autoComplete="name"
          minLength={2}
        />
      </label>
      <label className="field-label">
        {t("auth.email")}
        <input
          type="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="field-input"
          autoComplete="email"
        />
      </label>
      <label className="field-label">
        {t("auth.password")}
        <input
          type="password"
          required
          minLength={8}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="field-input"
          autoComplete="new-password"
        />
      </label>
      {error && (
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-3 py-2 text-bad">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy} className="btn-primary">
        {busy ? t("auth.signupSubmitting") : t("auth.submit")}
      </button>
      <Link href="/login" className="flex min-h-[44px] items-center justify-center text-sm text-teal-hover hover:underline">
        {t("auth.haveAccount")}
      </Link>
    </form>
  );
}
