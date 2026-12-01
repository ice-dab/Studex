"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, getProfile, postProfile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import type { ProfileInput } from "@/lib/types";

export default function SettingsPage() {
  const { lang, setLang, t } = useLang();
  const router = useRouter();
  const [form, setForm] = useState<ProfileInput | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getProfile()
      .then((p) =>
        setForm({
          field: p.field,
          department: p.department,
          research_topic: p.research_topic,
          level: p.level,
          study_year: p.study_year,
          preferred_language: p.preferred_language,
          extra_answers: p.extra_answers,
        }),
      )
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
        } else if (e instanceof ApiError && e.status === 404) {
          setError(t("res.errProfile"));
        } else setError(t("err.generic"));
      })
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const set = <K extends keyof ProfileInput>(k: K, v: ProfileInput[K]) =>
    setForm((f) => (f ? { ...f, [k]: v } : f));

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form) return;
    setBusy(true);
    setSaved(false);
    setError(null);
    try {
      await postProfile(form);
      setSaved(true);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setError(t("err.generic"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <h1 className="font-serif text-2xl font-bold">{t("set.title")}</h1>

        {loading && (
          <p role="status" className="text-sm text-ink/70">
            {t("common.loading")}
          </p>
        )}

        {error && !loading && (
          <p role="alert" className="rounded border border-bad/40 bg-badsoft px-3 py-2 text-bad">
            {error}
          </p>
        )}

        {form && (
          <form onSubmit={save} className="card flex max-w-lg flex-col gap-4 p-6">
            <h2 className="font-semibold">{t("set.profile")}</h2>
            <label className="field-label">
              {t("onb.field")}
              <input className="field-input" value={form.field} onChange={(e) => set("field", e.target.value)} />
            </label>
            <label className="field-label">
              {t("onb.department")}
              <input
                className="field-input"
                value={form.department}
                onChange={(e) => set("department", e.target.value)}
              />
            </label>
            <label className="field-label">
              {t("set.researchTopic")}
              <textarea
                className="field-input min-h-[88px]"
                value={form.research_topic}
                onChange={(e) => set("research_topic", e.target.value)}
              />
            </label>
            <label className="field-label">
              {t("onb.level")}
              <input className="field-input" value={form.level} onChange={(e) => set("level", e.target.value)} />
            </label>
            <label className="field-label">
              {t("onb.studyYear")}
              <input
                className="field-input"
                value={form.study_year}
                onChange={(e) => set("study_year", e.target.value)}
              />
            </label>
            <label className="field-label">
              {t("onb.langSources")}
              <select
                className="field-input"
                value={form.preferred_language}
                onChange={(e) => set("preferred_language", e.target.value)}
              >
                <option value="en">{t("onb.langEn")}</option>
                <option value="ms">{t("onb.langMs")}</option>
              </select>
            </label>
            {saved && (
              <p role="status" className="rounded border border-good/40 bg-goodsoft px-3 py-2 text-sm text-good">
                {t("set.saved")}
              </p>
            )}
            <button type="submit" className="btn-primary w-fit" disabled={busy}>
              {busy ? t("set.saving") : t("set.save")}
            </button>
          </form>
        )}

        <section className="card flex max-w-lg items-center justify-between gap-4 p-6">
          <h2 className="font-semibold">{t("set.language")}</h2>
          <label className="flex items-center gap-2 text-sm">
            <span className="sr-only">{t("set.language")}</span>
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value as "en" | "ms")}
              className="min-h-[44px] rounded border border-ink/30 bg-white px-2"
            >
              <option value="en">English</option>
              <option value="ms">Bahasa Melayu</option>
            </select>
          </label>
        </section>
      </div>
    </AppShell>
  );
}
