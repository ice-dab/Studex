"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, postProfile } from "@/lib/api";
import { getWorkspaces } from "@/lib/workspace";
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
      <p role="status" className="py-16 text-center text-[14px] text-[#5C5B53]">
        {t("common.loading")}
      </p>
    );
  }

  const set = <K extends keyof ProfileInput>(k: K, v: ProfileInput[K]) =>
    setForm((f) => ({ ...f, [k]: v }));

  const steps = 3;
  const canNext =
    (step === 0 && form.field.trim() !== "") || step === 1 || step === 2;

  const finish = async () => {
    setBusy(true);
    setError(null);
    try {
      await postProfile({ ...form, extra_answers: null });
      // Wave 7: ensure default workspace exists (auto-create is idempotent server-side).
      try {
        await getWorkspaces();
      } catch {
        /* non-blocking — /workspace retries the call */
      }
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

  const radio =
    "flex min-h-[44px] cursor-pointer items-center gap-3 rounded-[8px] border px-4 py-2 text-[14px] text-[#1A1A18] transition-colors duration-[120ms]";

  return (
    <section className="mx-auto flex w-full max-w-md flex-col gap-7 px-5 py-10 min-[600px]:py-16">
      <header>
        <p className="v2-eyebrow">{t("v2.eyebrow.onboarding")}</p>
        <h1 className="v2-h1 mt-2.5 mb-2 text-[32px] min-[900px]:text-[48px]">{t("onb.title")}</h1>
        <p className="v2-lead">{t("onb.intro")}</p>
      </header>

      {/* stepper hairline */}
      <div aria-hidden="true" className="flex gap-2">
        {Array.from({ length: steps }, (_, i) => (
          <div key={i} className={`h-[3px] flex-1 rounded-full ${i <= step ? "bg-[#0E6F59]" : "bg-[#E6E4DA]"}`} />
        ))}
      </div>
      <p className="v2-meta">{fmt(t("onb.step"), { n: step + 1 })}</p>

      {step === 0 && (
        <fieldset className="flex flex-col gap-4">
          <label className="v2-label">
            {t("onb.field")}
            <input
              className="v2-input"
              value={form.field}
              onChange={(e) => set("field", e.target.value)}
              placeholder={t("onb.fieldPlaceholder")}
              autoFocus
            />
          </label>
          <label className="v2-label">
            {t("onb.department")}
            <input
              className="v2-input"
              value={form.department}
              onChange={(e) => set("department", e.target.value)}
              placeholder={t("onb.departmentPlaceholder")}
            />
          </label>
        </fieldset>
      )}

      {step === 1 && (
        <fieldset className="flex flex-col gap-4">
          <legend className="v2-label mb-1">{t("onb.level")}</legend>
          <div role="radiogroup" aria-label={t("onb.level")} className="flex flex-col gap-2">
            {LEVELS.map((lv) => (
              <label
                key={lv}
                className={`${radio} ${
                  form.level === lv ? "border-[#0E6F59] bg-[#EAF4F0]" : "border-[#8F8C7E] bg-[#FFFFFF] hover:bg-[#ECEBE4]"
                }`}
              >
                <input
                  type="radio"
                  name="level"
                  value={lv}
                  checked={form.level === lv}
                  onChange={() => set("level", lv)}
                  className="accent-[#0E6F59]"
                />
                {lv === "undergraduate"
                  ? t("onb.levelUndergrad")
                  : lv === "masters"
                    ? t("onb.levelMaster")
                    : t("onb.levelPhd")}
              </label>
            ))}
          </div>
          <label className="v2-label">
            {t("onb.studyYear")}
            <input
              className="v2-input"
              value={form.study_year}
              onChange={(e) => set("study_year", e.target.value)}
              placeholder={t("onb.studyYearPlaceholder")}
            />
          </label>
        </fieldset>
      )}

      {step === 2 && (
        <fieldset className="flex flex-col gap-4">
          <legend className="v2-label mb-1">{t("onb.langSources")}</legend>
          <div role="radiogroup" aria-label={t("onb.langSources")} className="flex flex-col gap-2">
            {LANGS.map((l) => (
              <label
                key={l}
                className={`${radio} ${
                  form.preferred_language === l
                    ? "border-[#0E6F59] bg-[#EAF4F0]"
                    : "border-[#8F8C7E] bg-[#FFFFFF] hover:bg-[#ECEBE4]"
                }`}
              >
                <input
                  type="radio"
                  name="preflang"
                  value={l}
                  checked={form.preferred_language === l}
                  onChange={() => set("preferred_language", l)}
                  className="accent-[#0E6F59]"
                />
                {l === "en" ? t("onb.langEn") : t("onb.langMs")}
              </label>
            ))}
          </div>
        </fieldset>
      )}

      {error && (
        <p role="alert" className="v2-error px-4 py-3 text-[14px]">
          {error}
        </p>
      )}

      <div className="flex justify-between">
        {step > 0 ? (
          <button type="button" className="v2-btn-secondary" onClick={() => setStep((s) => s - 1)}>
            {t("onb.back")}
          </button>
        ) : (
          <span />
        )}
        {step < steps - 1 ? (
          <button type="button" className="v2-btn" disabled={!canNext} onClick={() => setStep((s) => s + 1)}>
            {t("onb.next")}
          </button>
        ) : (
          <button type="button" className="v2-btn" disabled={busy} onClick={finish}>
            {busy ? t("onb.saving") : t("onb.finish")}
          </button>
        )}
      </div>
    </section>
  );
}
