"use client";

import { useState } from "react";
import { useLang } from "@/i18n";
import { Eyebrow, Icon } from "./bits";
import { Reveal } from "./Reveal";

const ITEMS = [
  { q: "l2.faq1Q", a: "l2.faq1A" },
  { q: "l2.faq2Q", a: "l2.faq2A" },
  { q: "l2.faq3Q", a: "l2.faq3A" },
  { q: "l2.faq4Q", a: "l2.faq4A" },
  { q: "l2.faq5Q", a: "l2.faq5A" },
];

export function FaqSection() {
  const { t } = useLang();
  const [open, setOpen] = useState<number>(0);

  return (
    <section id="faq" className="border-b border-line py-20 sm:py-28">
      <div className="mx-auto grid max-w-[1320px] gap-10 px-4 sm:px-6 lg:grid-cols-[380px_1fr] lg:gap-20 lg:px-8">
        <Reveal>
          <Eyebrow>06 —— {t("l2.eyebrow5")}</Eyebrow>
          <h2 className="mt-4 max-w-xl font-serif text-[36px] font-normal leading-[1.1] text-ink2 sm:text-[44px] lg:text-[52px]">{t("l2.faqH2")}</h2>
        </Reveal>
        <Reveal delay={100}>
          <div className="flex flex-col">
            {ITEMS.map((it, i) => {
              const isOpen = open === i;
              return (
                <div key={it.q} className="border-b border-line2">
                  <h3>
                    <button
                      type="button"
                      aria-expanded={isOpen}
                      aria-controls={`faq-panel-${i}`}
                      onClick={() => setOpen(isOpen ? -1 : i)}
                      className="flex w-full items-center justify-between gap-4 py-5 text-left"
                    >
                      <span className="flex items-baseline gap-4">
                        <span className="font-mono text-xs text-inksoft">{String(i + 1).padStart(2, "0")}</span>
                        <span className="text-base font-medium text-ink2">{t(it.q)}</span>
                      </span>
                      <span className={`shrink-0 text-inksoft transition-transform duration-200 ${isOpen ? "rotate-180" : ""}`}>
                        <Icon name={isOpen ? "up" : "chevron"} size={16} />
                      </span>
                    </button>
                  </h3>
                  <div
                    id={`faq-panel-${i}`}
                    className={`grid overflow-hidden transition-[grid-template-rows] duration-200 ease-out motion-reduce:transition-none ${
                      isOpen ? "grid-rows-[1fr]" : "grid-rows-[0fr]"
                    }`}
                  >
                    <div className="min-h-0 overflow-hidden">
                      <p className="pb-5 pl-8 pr-6 text-sm leading-relaxed text-inksoft">{t(it.a)}</p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </Reveal>
      </div>
    </section>
  );
}
