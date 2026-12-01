"use client";

import { useLang } from "@/i18n";
import { SIGNALS_METHOD } from "./data";
import { Eyebrow, TierBadge } from "./bits";
import { Reveal } from "./Reveal";

const BAR_PCT = [75, 88, 72, 60];

export function MethodSection() {
  const { lang, t } = useLang();
  const l = lang === "ms" ? "bm" : "en";
  return (
    <section id="method" className="ruled border-b border-line bg-p2 py-20 sm:py-28">
      <div className="mx-auto max-w-[1320px] px-4 sm:px-6 lg:px-8">
        <Reveal>
          <Eyebrow>02 —— {t("l2.eyebrow2")}</Eyebrow>
          <h2 className="mt-4 max-w-xl font-serif text-[36px] font-normal leading-[1.05] text-ink2 sm:text-[48px] lg:text-[60px] lg:leading-none">{t("l2.methodH2")}</h2>
          <p className="mt-4 max-w-xl text-base leading-relaxed text-inksoft">{t("l2.methodSub")}</p>
        </Reveal>

        <Reveal delay={100}>
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {SIGNALS_METHOD.map((s, i) => (
              <div key={s.num} className="flex flex-col rounded-xl border border-line bg-white p-6">
                <div className="flex items-baseline justify-between font-mono text-xs">
                  <span className="font-semibold text-accent">{s.num}</span>
                  <span className="text-inksoft">{s.weight} {t("l2.weight")}</span>
                </div>
                <h3 className="mt-4 font-serif text-xl text-ink2">{s.title[l]}</h3>
                <p className="mt-2.5 flex-1 text-sm leading-relaxed text-inksoft">{s.body[l]}</p>
                <div className="mt-5 h-1 w-full rounded-full bg-line/70">
                  <div className="h-full rounded-full bg-ink2" style={{ width: `${BAR_PCT[i]}%` }} />
                </div>
              </div>
            ))}
          </div>
        </Reveal>

        <Reveal delay={150}>
          <div className="mt-4 flex flex-col gap-6 rounded-xl border border-line bg-white p-6 lg:flex-row lg:items-center lg:justify-between lg:p-8">
            <div>
              <p className="font-mono text-lg font-semibold text-ink2">{t("l2.formula")}</p>
              <p className="mt-2.5 flex items-center gap-2 text-sm text-tier-red">
                <span className="h-1.5 w-1.5 rounded-full bg-tier-red" />
                {t("l2.formulaNote")}
              </p>
            </div>
            <div className="flex flex-col gap-2 sm:flex-row">
              {([["80–100", "l2.bCredible", "credible"], ["50–79", "l2.bCheck", "check"], ["0–49", "l2.bFlagged", "retracted"]] as const).map(([range, key, tier]) => (
                <div key={range} className="flex items-center gap-3 rounded-lg border border-line bg-[#FAFAF8] px-4 py-2.5">
                  <span className="font-mono text-sm text-inksoft">{range}</span>
                  <TierBadge tier={tier} icon={false} solid={tier === "retracted"} lang={l} flagLabel={t(key)} />
                </div>
              ))}
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
