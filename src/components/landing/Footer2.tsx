"use client";

import { useLang } from "@/i18n";
import { Icon, LangToggle2, LogoMark } from "./bits";
import { ScrollRevealText } from "./motion/ScrollRevealText";

export function Footer2() {
  const { t } = useLang();
  return (
    <footer className="relative overflow-hidden bg-ink2 text-white">
      {/* CTA band */}
      <div className="mx-auto grid max-w-[1320px] gap-8 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:items-center lg:py-24 lg:px-8">
        <ScrollRevealText as="h2" className="font-serif text-[36px] font-normal leading-[1.05] text-white sm:text-[48px] lg:text-[60px] lg:leading-none">{t("l2.footerH2")}</ScrollRevealText>
        <div className="flex flex-col items-start gap-5 lg:items-end lg:text-right">
          <p className="max-w-md text-base leading-relaxed text-white/70">{t("l2.footerSub")}</p>
          <a href="/login" className="inline-flex h-12 items-center gap-2 rounded-lg bg-white px-6 text-sm font-semibold text-ink2 transition-colors hover:bg-white/90">
            {t("l2.openStudex")} <Icon name="arrowUpRight" size={14} />
          </a>
        </div>
      </div>

      {/* Watermark */}
      <div aria-hidden="true" className="pointer-events-none select-none overflow-hidden px-4 pb-4 pt-6 sm:px-6 lg:px-8">
        <ScrollRevealText className="-mb-[0.18em] font-serif text-[26vw] font-medium italic leading-[0.78] text-watermark lg:text-[22vw]">Studex</ScrollRevealText>
      </div>

      {/* Meta bar */}
      <div className="border-t border-white/10">
        <div className="mx-auto flex max-w-[1320px] flex-col gap-4 px-4 py-7 sm:px-6 lg:flex-row lg:items-center lg:justify-between lg:px-8">
          <div className="flex items-center gap-3">
            <LogoMark size={28} />
            <p className="max-w-[280px] text-xs leading-relaxed text-white/60">{t("l2.footerTagline")}</p>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <LangToggle2 dark />
            <p className="max-w-[260px] text-xs leading-relaxed text-white/60">{t("l2.footerCopy")}</p>
          </div>
        </div>
      </div>
    </footer>
  );
}
