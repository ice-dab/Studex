"use client";

import { useLang } from "@/i18n";
import { HERO_PREVIEW } from "./data";
import { Icon, TierBadge } from "./bits";
import { MagneticField } from "./motion/MagneticField";

function PreviewCard() {
  const { lang, t } = useLang();
  return (
    <MagneticField className="relative">
      {/* Tilted stamp — rotate on an inner span so the magnetic field can own the wrapper transform */}
      <span aria-hidden="true" data-magnetic="1.4" className="absolute -right-3 -top-4 z-10">
        <span className="block rotate-[7deg] rounded border-2 border-dashed border-tier-red bg-white px-3 py-1.5 font-mono text-[11px] font-bold uppercase tracking-[0.1em] text-tier-red shadow-sm">
          {t("l2.stamp")}
        </span>
      </span>
      <div data-magnetic="0.6" className="rounded-xl border border-line bg-white p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03),0_12px_32px_rgba(20,20,19,0.07)]">
        <div className="flex items-center justify-between font-mono text-xs uppercase tracking-[0.1em] text-inksoft">
          <span>Studex / Search</span>
          <span className="flex items-center gap-1.5 text-tier-green"><span className="h-1.5 w-1.5 rounded-full bg-tier-green" />3 / 3</span>
        </div>
        <div className="relative mt-3" data-magnetic="0.8">
          <span aria-hidden="true" className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-inksoft"><Icon name="search" size={15} /></span>
          <p className="flex h-11 items-center rounded-lg border border-line bg-white pl-10 pr-4 text-sm text-ink2">{t("l2.heroQuery")}</p>
        </div>
        <ul className="mt-3 flex flex-col gap-2.5">
          {HERO_PREVIEW.map((p) => {
            const retracted = p.tier === "retracted";
            return (
              <li key={p.id} data-magnetic={retracted ? "1.2" : "1"} className={`rounded-lg border p-3.5 ${retracted ? "border-tier-redline bg-tier-redbg" : "border-line bg-white"}`}>
                <div className="flex items-start justify-between gap-3">
                  <p className="line-clamp-2 font-serif text-[15px] leading-snug text-ink2">{p.title}</p>
                  <span className="shrink-0"><TierBadge tier={p.tier} score={p.score} solid={retracted} lang={lang === "ms" ? "bm" : "en"} /></span>
                </div>
                <p className="mt-1.5 font-mono text-xs text-inksoft">{p.year} · {p.venue}</p>
                {retracted && p.alert && (
                  <p className="mt-2 text-xs leading-relaxed text-tier-red">{p.alert[lang === "ms" ? "bm" : "en"]}</p>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </MagneticField>
  );
}

export function Hero() {
  const { t } = useLang();
  const metrics: [string, string][] = [
    ["4", t("l2.metric1")],
    ["0–100", t("l2.metric2")],
    ["<1s", t("l2.metric3")],
  ];
  return (
    <section id="top" className="paper-grain relative overflow-hidden pb-16 pt-28 sm:pt-32 lg:pb-24 lg:pt-36">
      <div className="mx-auto grid max-w-[1320px] items-start gap-12 px-4 sm:px-6 lg:grid-cols-2 lg:gap-16 lg:px-8">
        <div>
          <p className="mb-7 inline-flex items-center gap-2 rounded-lg border border-line2 bg-white px-3 py-1.5 font-mono text-xs uppercase tracking-[0.14em] text-inksoft">
            <span className="h-1.5 w-1.5 rounded-full bg-accent" />
            {t("l2.eyebrow")}
          </p>
          <h1 className="font-serif text-[44px] font-normal leading-[1.02] tracking-[-0.015em] text-ink2 sm:text-[64px] sm:tracking-[-0.02em] lg:text-[84px] lg:tracking-[-0.025em] xl:text-[92px] xl:leading-[1.0] xl:tracking-[-0.03em]">
            {t("l2.h1l1")}<br />{t("l2.h1l2")}<br /><em className="italic text-tier-green">{t("l2.h1l3")}</em>
          </h1>
          <p className="mt-6 max-w-[480px] text-base leading-relaxed text-inksoft">{t("l2.heroSub")}</p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <a href="/login" className="inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-accent px-5 text-sm font-semibold text-white transition-colors hover:bg-accent-hover">
              {t("l2.openStudex")} <Icon name="arrowUpRight" size={14} />
            </a>
            <a href="#demo" className="inline-flex h-11 items-center justify-center gap-2 rounded-lg border border-ink2 px-5 text-sm font-semibold text-ink2 transition-colors hover:bg-white">
              {t("l2.tryDemo")} <Icon name="arrowDown" size={14} />
            </a>
          </div>
          <dl className="mt-10 grid grid-cols-3 border-t border-line2 pt-5">
            {metrics.map(([v, label], i) => (
              <div key={label} className={i > 0 ? "pl-5" : ""}>
                <dt className="font-mono text-2xl font-semibold leading-8 text-ink2">{v}</dt>
                <dd className="mt-1 text-xs text-inksoft">{label}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="lg:pl-4">
          <PreviewCard />
        </div>
      </div>
    </section>
  );
}
