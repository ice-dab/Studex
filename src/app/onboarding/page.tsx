"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, postProfile } from "@/lib/api";
import { clearSession, useAuth } from "@/lib/auth";
import type { ProfileInput } from "@/lib/types";

const LEVELS = ["undergraduate", "masters", "phd"] as const;
const LANGS = ["en", "ms"] as const;

export default function OnboardingPage() {
  const { t } = useLang();
  const { token, ready } = useAuth();
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState<ProfileInput>({
    field: "",
    department: "",
    research_topic: "",
    level: "",
    study_year: "",
    preferred_language: "en",
  });

  useEffect(() => {
    if (ready && !token) router.replace("/login");
  }, [ready, token, router]);

  if (!ready || !token) {
    return (
      <p role="status" className="py-16 text-center">
        {t("common.loading")}
      </p>
    );
  }

  const set = <K extends keyof ProfileInput>(k: K, v: ProfileInput[K]) =>
    setForm((f) => ({ ...f, [k]: v }));

  const steps = 4;
  const canNext =
    (step === 0 && form.field.trim() !== "") ||
    (step === 1 && form.research_topic.trim() !== "") ||
    step === 2 ||
    step === 3;

  const finish = async () => {
    setBusy(true);
    setError(null);
    try {
      await postProfile({ ...form, extra_answers: null });
      router.push("/dashboard");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearSession();
        router.push("/login");
        return;
      }
      setError(t("err.generic"));
      setBusy(false);
    }
  };

  return (
    <section className="mx-auto flex w-full max-w-md flex-col gap-6 py-8">
      <div>
        <h1 className="font-serif text-2xl font-bold">{t("onb.title")}</h1>
        <p className="mt-1 text-sm text-ink/70">{t("onb.intro")}</p>
      </div>
      <div aria-hidden="true" className="flex gap-2">
        {Array.from({ length: steps }, (_, i) => (
          <div key={i} className={`h-1 flex-1 rounded ${i <= step ? "bg-teal" : "bg-ink/10"}`} />
        ))}
      </div>
      <p className="text-sm font-medium text-ink/70">{fmt(t("onb.step"), { n: step + 1 })}</p>

      {step === 0 && (
        <fieldset className="flex flex-col gap-4">
          <label className="field-label">
            {t("onb.field")}
            <input
              className="field-input"
              value={form.field}
              onChange={(e) => set("field", e.target.value)}
              placeholder={t("onb.fieldPlaceholder")}
              autoFocus
            />
          </label>
          <label className="field-label">
            {t("onb.department")}
            <input
              className="field-input"
              value={form.department}
              onChange={(e) => set("department", e.target.value)}
              placeholder={t("onb.departmentPlaceholder")}
            />
          </label>
        </fieldset>
      )}

      {step === 1 && (
        <label className="field-label">
          {t("onb.topic")}
          <textarea
            className="field-input min-h-[88px]"
            value={form.research_topic}
            onChange={(e) => set("research_topic", e.target.value)}
            placeholder={t("onb.topicPlaceholder")}
            autoFocus
          />
        </label>
      )}

      {step === 2 && (
        <fieldset className="flex flex-col gap-4">
          <legend className="mb-1 text-sm font-medium">{t("onb.level")}</legend>
          <div role="radiogroup" aria-label={t("onb.level")} className="flex flex-col gap-2">
            {LEVELS.map((lv) => (
              <label
                key={lv}
                className={`flex min-h-[44px] cursor-pointer items-center gap-3 rounded border px-4 py-2 ${
                  form.level === lv ? "border-teal bg-teal-soft" : "border-ink/30 bg-white"
                }`}
              >
                <input
                  type="radio"
                  name="level"
                  value={lv}
                  checked={form.level === lv}
                  onChange={() => set("level", lv)}
                />
                {lv === "undergraduate"
                  ? t("onb.levelUndergrad")
                  : lv === "masters"
                    ? t("onb.levelMaster")
                    : t("onb.levelPhd")}
              </label>
            ))}
          </div>
          <label className="field-label">
            {t("onb.studyYear")}
            <input
              className="field-input"
              value={form.study_year}
              onChange={(e) => set("study_year", e.target.value)}
              placeholder={t("onb.studyYearPlaceholder")}
            />
          </label>
        </fieldset>
      )}

      {step === 3 && (
        <fieldset className="flex flex-col gap-4">
          <legend className="mb-1 text-sm font-medium">{t("onb.langSources")}</legend>
          <div role="radiogroup" aria-label={t("onb.langSources")} className="flex flex-col gap-2">
            {LANGS.map((l) => (
              <label
                key={l}
                className={`flex min-h-[44px] cursor-pointer items-center gap-3 rounded border px-4 py-2 ${
                  form.preferred_language === l ? "border-teal bg-teal-soft" : "border-ink/30 bg-white"
                }`}
              >
                <input
                  type="radio"
                  name="preflang"
                  value={l}
                  checked={form.preferred_language === l}
                  onChange={() => set("preferred_language", l)}
                />
                {l === "en" ? t("onb.langEn") : t("onb.langMs")}
              </label>
            ))}
          </div>
        </fieldset>
      )}

      {error && (
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-3 py-2 text-bad">
          {error}
        </p>
      )}

      <div className="flex justify-between">
        {step > 0 ? (
          <button type="button" className="btn-secondary" onClick={() => setStep((s) => s - 1)}>
            {t("onb.back")}
          </button>
        ) : (
          <span />
        )}
        {step < steps - 1 ? (
          <button type="button" className="btn-primary" disabled={!canNext} onClick={() => setStep((s) => s + 1)}>
            {t("onb.next")}
          </button>
        ) : (
          <button type="button" className="btn-primary" disabled={busy} onClick={finish}>
            {busy ? t("onb.saving") : t("onb.finish")}
          </button>
        )}
      </div>
    </section>
  );
}
