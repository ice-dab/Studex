"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, getProfile, postProfile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import type { ProfileInput } from "@/lib/types";
import { ProfileSection } from "@/components/profile/ProfileSection";
import { AccountSection } from "@/components/m8/AccountSection";

export default function SettingsPage() {
  const { lang, setLang, t } = useLang();
  const router = useRouter();
  const [form, setForm] = useState<ProfileInput | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    setLoading(true);
    setError(null);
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
  }, [nonce]);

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
    <PageShell>
      <PageHead eyebrow={t("v2.eyebrow.settings")} title={t("set.title")} />

      <ProfileSection />

      {loading && (
        /* w16 bug 6: skeleton dimensi sama dengan form final — 6 field (label
           11px + input 44px + gap 16px), h2 + tombol; bukan 4 baris yang lebih
           pendek (halaman melompat saat data masuk). */
        <form className="v2-card flex max-w-xl flex-col gap-4 p-5 min-[600px]:p-6" aria-hidden="true">
          <h2 className="v2-h3">{t("set.profile")}</h2>
          {Array.from({ length: 6 }, (_, i) => (
            <span key={i} className="flex flex-col gap-2">
              <span className="v2-skeleton block h-[11px] w-[120px]" />
              <span className="v2-skeleton block h-[44px] w-full" />
            </span>
          ))}
          <span className="v2-skeleton block h-[44px] w-[104px]" />
          <span className="sr-only" role="status">{t("common.loading")}</span>
        </form>
      )}

      {error && !loading && (
        <ErrorBlock message={error} onRetry={() => setNonce((n) => n + 1)} retryLabel={t("v2.retry")} />
      )}

      {form && (
        <form onSubmit={save} className="v2-card flex max-w-xl flex-col gap-4 p-5 min-[600px]:p-6">
          <h2 className="v2-h3">{t("set.profile")}</h2>
          <label className="v2-label">
            {t("onb.field")}
            <input className="v2-input" value={form.field} onChange={(e) => set("field", e.target.value)} />
          </label>
          <label className="v2-label">
            {t("onb.department")}
            <input className="v2-input" value={form.department} onChange={(e) => set("department", e.target.value)} />
          </label>
          <label className="v2-label">
            {t("set.researchTopic")}
            <textarea
              className="v2-input min-h-[88px]"
              value={form.research_topic}
              onChange={(e) => set("research_topic", e.target.value)}
            />
          </label>
          <label className="v2-label">
            {t("onb.level")}
            <input className="v2-input" value={form.level} onChange={(e) => set("level", e.target.value)} />
          </label>
          <label className="v2-label">
            {t("onb.studyYear")}
            <input className="v2-input" value={form.study_year} onChange={(e) => set("study_year", e.target.value)} />
          </label>
          <label className="v2-label">
            {t("onb.langSources")}
            <select
              className="v2-input"
              value={form.preferred_language}
              onChange={(e) => set("preferred_language", e.target.value)}
            >
              <option value="en">{t("onb.langEn")}</option>
              <option value="ms">{t("onb.langMs")}</option>
            </select>
          </label>
          {saved && (
            <p role="status" className="v2-ok px-3 py-2 text-[14px]">
              {t("set.saved")}
            </p>
          )}
          <button type="submit" className="v2-btn w-fit" disabled={busy}>
            {busy ? t("set.saving") : t("set.save")}
          </button>
        </form>
      )}

      <section
        className="v2-card flex max-w-xl flex-wrap items-center justify-between gap-4 p-5 min-[600px]:p-6"
        aria-labelledby="set-lang-h"
      >
        <h2 id="set-lang-h" className="v2-h3">
          {t("set.language")}
        </h2>
        <div role="group" aria-label={t("set.language")} className="flex overflow-hidden rounded-[8px] border border-[#8F8C7E]">
          {(["en", "ms"] as const).map((l) => (
            <button
              key={l}
              type="button"
              onClick={() => setLang(l)}
              aria-pressed={lang === l}
              className={`v2-focus flex h-11 min-w-[56px] cursor-pointer items-center justify-center px-3 font-mono text-[12px] uppercase leading-none transition-colors duration-[120ms] ${
                lang === l ? "bg-[#1A1A18] text-white" : "bg-[#FFFFFF] text-[#1A1A18] hover:bg-[#ECEBE4]"
              }`}
            >
              {l === "ms" ? "BM" : "EN"}
            </button>
          ))}
        </div>
      </section>
      <AccountSection />
    </PageShell>
  );
}
