"use client";

import { useLang } from "@/i18n";
import { Icon, Eyebrow } from "./bits";
import { Reveal } from "./Reveal";

type Tier = { nameKey: string; subKey: string; price: string; perKey?: string; feats: string[]; ctaKey: string; ctaHref: string; featured?: boolean };

export function PricingSection() {
  const { t } = useLang();
  const tiers: Tier[] = [
    {
      nameKey: "l2.tStudent", subKey: "l2.tStudentSub", price: t("l2.free"), perKey: undefined,
      feats: ["l2.fBadges", "l2.fAlerts", "l2.fRubric", "l2.fMd"],
      ctaKey: "l2.startFree", ctaHref: "/signup",
    },
    {
      nameKey: "l2.tPro", subKey: "l2.tProSub", price: t("l2.pricePlaceholder"), perKey: "l2.perMonth",
      feats: ["l2.fEverything", "l2.fUnlimited", "l2.fExports", "l2.fLists", "l2.fLang"],
      ctaKey: "l2.choosePro", ctaHref: "/signup", featured: true,
    },
    {
      nameKey: "l2.tCampus", subKey: "l2.tCampusSub", price: t("l2.pricePlaceholder"), perKey: "l2.perMonth",
      feats: ["l2.fEverythingPro", "l2.fSeats", "l2.fShared", "l2.fSupport"],
      ctaKey: "l2.talkToUs", ctaHref: "mailto:hello@studex.app?subject=Studex%20Campus",
    },
  ];

  return (
    <section id="pricing" className="border-b border-line bg-p2 py-20 sm:py-28">
      <div className="mx-auto max-w-[1320px] px-4 sm:px-6 lg:px-8">
        <Reveal>
          <Eyebrow>04 —— {t("l2.eyebrow4")}</Eyebrow>
          <h2 className="mt-4 font-serif text-[36px] font-normal leading-[1.05] text-ink2 sm:text-[48px] lg:text-[60px] lg:leading-none">{t("l2.pricingH2")}</h2>
          <p className="mt-3 font-mono text-xs text-inksoft">* {t("l2.pricingNote")}</p>
        </Reveal>

        <Reveal delay={100}>
          <div className="mt-10 grid gap-4 md:grid-cols-3 lg:gap-5">
            {tiers.map((tr) => (
              <div
                key={tr.nameKey}
                className={`flex flex-col rounded-xl border p-6 ${tr.featured ? "border-accent bg-accent text-white shadow-[0_16px_40px_rgba(15,118,110,0.25)]" : "border-line bg-white"}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className={`font-serif text-xl ${tr.featured ? "text-white" : "text-ink2"}`}>{t(tr.nameKey)}</h3>
                    <p className={`mt-1 text-sm ${tr.featured ? "text-white/80" : "text-inksoft"}`}>{t(tr.subKey)}</p>
                  </div>
                  {tr.featured && (
                    <span className="whitespace-nowrap rounded-full border border-white/30 bg-white/10 px-2.5 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-white">
                      {t("l2.mostChosen")}
                    </span>
                  )}
                </div>
                <p className={`mt-6 font-serif text-[44px] leading-none ${tr.featured ? "text-white" : "text-ink2"}`}>
                  {tr.price}
                  {tr.perKey && <span className={`ml-2 font-sans text-sm font-normal ${tr.featured ? "text-white/80" : "text-inksoft"}`}>{t(tr.perKey)}</span>}
                </p>
                <ul className={`mt-6 flex flex-1 flex-col gap-3 border-t pt-6 text-sm ${tr.featured ? "border-white/20" : "border-line"}`}>
                  {tr.feats.map((f) => (
                    <li key={f} className="flex items-start gap-2.5">
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={`mt-0.5 shrink-0 ${tr.featured ? "text-white" : "text-inksoft"}`}>
                        <path d="M20 6 9 17l-5-5" />
                      </svg>
                      <span className={tr.featured ? "text-white" : "text-inksoft"}>{t(f)}</span>
                    </li>
                  ))}
                </ul>
                <a
                  href={tr.ctaHref}
                  className={`mt-8 inline-flex h-12 items-center justify-center gap-2 rounded-lg px-4 text-sm font-semibold transition-colors ${
                    tr.featured ? "bg-white text-accent hover:bg-white/90" : "border border-line bg-white text-ink2 hover:bg-p2"
                  }`}
                >
                  {t(tr.ctaKey)}
                  <Icon name="arrowUpRight" size={14} />
                </a>
              </div>
            ))}
          </div>
        </Reveal>
      </div>
    </section>
  );
}
