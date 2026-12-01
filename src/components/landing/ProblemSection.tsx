"use client";

import { useLang } from "@/i18n";
import { Icon } from "./bits";
import { Reveal } from "./Reveal";

// Section D (problem/solution) + G (how-it-works) — marketing prose, no
// product claims beyond the published rubric idea. Reuse bits + section
// rhythm of the other landing components.

const PROBLEMS: { q: string; a: string }[] = [
  { q: "l2.psP1Q", a: "l2.psP1A" },
  { q: "l2.psP2Q", a: "l2.psP2A" },
  { q: "l2.psP3Q", a: "l2.psP3A" },
];

const STEPS: { num: string; q: string; a: string; icon: string }[] = [
  { num: "01", q: "l2.hw1Q", a: "l2.hw1A", icon: "search" },
  { num: "02", q: "l2.hw2Q", a: "l2.hw2A", icon: "shield" },
  { num: "03", q: "l2.hw3Q", a: "l2.hw3A", icon: "file" },
];

export function ProblemSection() {
  const { t } = useLang();
  return (
    <section id="problem" className="border-b border-line py-20 sm:py-28">
      <div className="mx-auto max-w-[1320px] px-4 sm:px-6 lg:px-8">
        <Reveal>
          <p className="font-mono text-xs uppercase tracking-[0.14em] text-inksoft">00 —— {t("l2.psEyebrow")}</p>
          <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <h2 className="max-w-xl font-serif text-[36px] font-normal leading-[1.05] text-ink2 sm:text-[48px] lg:text-[60px] lg:leading-none">{t("l2.psH2")}</h2>
            <p className="max-w-md text-base leading-relaxed text-inksoft">{t("l2.psSub")}</p>
          </div>
        </Reveal>
        <Reveal delay={100}>
          <div className="mt-10 grid gap-4 md:grid-cols-3">
            {PROBLEMS.map((p) => (
              <div key={p.q} className="flex flex-col rounded-xl border border-line bg-white p-6">
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-tier-redline bg-tier-redbg text-tier-red">
                  <Icon name="alert" size={16} />
                </span>
                <h3 className="mt-4 font-serif text-xl text-ink2">{t(p.q)}</h3>
                <p className="mt-2 text-sm leading-relaxed text-inksoft">{t(p.a)}</p>
              </div>
            ))}
          </div>
        </Reveal>
      </div>
    </section>
  );
}

export function HowItWorks() {
  const { t } = useLang();
  return (
    <section id="how" className="ruled border-b border-line bg-p2 py-20 sm:py-28">
      <div className="mx-auto max-w-[1320px] px-4 sm:px-6 lg:px-8">
        <Reveal>
          <p className="font-mono text-xs uppercase tracking-[0.14em] text-inksoft">03 —— {t("l2.hwEyebrow")}</p>
          <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <h2 className="max-w-xl font-serif text-[36px] font-normal leading-[1.05] text-ink2 sm:text-[48px] lg:text-[60px] lg:leading-none">{t("l2.hwH2")}</h2>
            <p className="max-w-md text-base leading-relaxed text-inksoft">{t("l2.hwSub")}</p>
          </div>
        </Reveal>
        <Reveal delay={100}>
          <ol className="mt-10 grid gap-4 md:grid-cols-3">
            {STEPS.map((s) => (
              <li key={s.num} className="flex flex-col rounded-xl border border-line bg-white p-6">
                <div className="flex items-baseline justify-between font-mono text-xs">
                  <span className="font-semibold text-accent">{s.num}</span>
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-line2 text-inksoft">
                    <Icon name={s.icon} size={14} />
                  </span>
                </div>
                <h3 className="mt-4 font-serif text-xl text-ink2">{t(s.q)}</h3>
                <p className="mt-2 text-sm leading-relaxed text-inksoft">{t(s.a)}</p>
              </li>
            ))}
          </ol>
        </Reveal>
      </div>
    </section>
  );
}
