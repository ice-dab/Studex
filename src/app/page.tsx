"use client";

import Link from "next/link";
import { useLang } from "@/i18n";
import { DemoCard } from "@/components/DemoCard";
import { LandingHeader } from "@/components/LandingHeader";

const STEPS = [
  { icon: <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" />, titleKey: "landing.step1Title", bodyKey: "landing.step1Body", num: 1 },
  { icon: <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />, titleKey: "landing.step2Title", bodyKey: "landing.step2Body", num: 2 },
  { icon: <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />, titleKey: "landing.step3Title", bodyKey: "landing.step3Body", num: 3 },
];

const RUBRIC = [
  { tier: "credible", titleKey: "landing.badgeCredible", bodyKey: "landing.rubricCredible" },
  { tier: "check", titleKey: "landing.badgeCheck", bodyKey: "landing.rubricCheck" },
  { tier: "retracted", titleKey: "landing.badgeRetracted", bodyKey: "landing.rubricRetracted" },
] as const;

const TIER_SWATCH = {
  credible: "border-badge-credible-border bg-badge-credible-bg text-badge-credible-text",
  check: "border-badge-check-border bg-badge-check-bg text-badge-check-text",
  retracted: "border-badge-retracted-border bg-badge-retracted-bg text-badge-retracted-text",
} as const;

const FAQ = [
  { q: "landing.faq1Q", a: "landing.faq1A" },
  { q: "landing.faq2Q", a: "landing.faq2A" },
  { q: "landing.faq3Q", a: "landing.faq3A" },
];

export default function Page() {
  const { t } = useLang();

  return (
    <div className="flex min-h-screen flex-col bg-paper text-ink">
      <LandingHeader ctaLabel={t("landing.cta")} />

      <main id="content" className="mx-auto w-full max-w-6xl flex-1 px-4 sm:px-6 lg:px-8">
        <section className="pb-16 pt-16 sm:pt-[72px]">
          <p className="text-[11px] font-semibold uppercase tracking-[0.08em] text-teal">{t("landing.eyebrow")}</p>
          <h1 className="mt-4 max-w-[560px] font-serif text-[36px] font-normal leading-[1.12] text-ink sm:text-[46px]">
            {t("landing.h1a")} <em className="italic text-teal">{t("landing.h1em")}</em>
          </h1>
          <p className="mt-4 max-w-[540px] text-[16px] leading-relaxed text-body">{t("landing.sub")}</p>
          <div className="mt-8">
            <DemoCard />
          </div>
        </section>

        <section id="how-it-works" className="scroll-mt-20 border-t border-hairline py-14">
          <h2 className="font-serif text-2xl font-normal text-ink">{t("landing.howTitle")}</h2>
          <p className="mt-2 max-w-[540px] text-sm leading-relaxed text-body">{t("landing.howSub")}</p>
          <div className="mt-8 flex flex-col gap-9 sm:grid sm:grid-cols-3">
            {STEPS.map((s) => (
              <div key={s.num} className="flex flex-col gap-3">
                <div className="flex items-center gap-3">
                  <span aria-hidden="true" className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-soft-landing">
                    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#0F6E5D" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                      {s.icon}
                    </svg>
                  </span>
                  <span className="text-xs font-semibold uppercase tracking-[0.06em] text-muted">
                    {t("landing.step")} {s.num}
                  </span>
                </div>
                <h3 className="text-[15px] font-semibold text-ink">{t(s.titleKey)}</h3>
                <p className="text-sm leading-relaxed text-body">{t(s.bodyKey)}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="credibility-rubric" className="scroll-mt-20 border-t border-hairline py-14">
          <h2 className="font-serif text-2xl font-normal text-ink">{t("landing.rubricTitle")}</h2>
          <p className="mt-2 max-w-[540px] text-sm leading-relaxed text-body">{t("landing.rubricSub")}</p>
          <dl className="mt-8 flex max-w-[720px] flex-col gap-3">
            {RUBRIC.map((r) => (
              <div key={r.tier} className="flex items-center gap-4 rounded-lg border border-card-border bg-white p-4">
                <span className={`shrink-0 rounded-full border px-2.5 py-1 text-xs font-medium ${TIER_SWATCH[r.tier]}`}>
                  {t(r.titleKey)}
                </span>
                <dd className="max-w-prose text-sm leading-relaxed text-body">{t(r.bodyKey)}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section id="faq" className="scroll-mt-20 border-t border-hairline py-14">
          <h2 className="font-serif text-2xl font-normal text-ink">{t("landing.faqTitle")}</h2>
          <dl className="mt-6 flex max-w-[720px] flex-col">
            {FAQ.map((f) => (
              <div key={f.q} className="border-t border-hairline-soft py-5 last:border-b">
                <dt className="text-[15px] font-semibold text-ink">{t(f.q)}</dt>
                <dd className="mt-1.5 max-w-[640px] text-sm leading-relaxed text-body">{t(f.a)}</dd>
              </div>
            ))}
          </dl>
        </section>
      </main>

      <footer className="border-t border-hairline bg-white">
        <div className="mx-auto flex w-full max-w-6xl flex-col items-center gap-4 px-4 py-8 text-center sm:flex-row sm:justify-between sm:px-6 sm:text-left lg:px-8">
          <p className="text-sm text-muted">{t("landing.footer")}</p>
          <Link
            href="/login"
            className="inline-flex min-h-[44px] items-center rounded-full bg-teal px-5 text-sm font-medium text-white transition-colors hover:bg-teal-hover"
          >
            {t("landing.cta")}
          </Link>
        </div>
      </footer>
    </div>
  );
}
