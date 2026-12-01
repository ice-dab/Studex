"use client";

import { useLang } from "@/i18n";
import { PAPERS } from "./data";
import { Bar, Eyebrow, Icon, ScoreDonut, TIER_UI, TierBadge } from "./bits";
import { Reveal } from "./Reveal";

export function RubricSection() {
  const { lang, t } = useLang();
  const l = lang === "ms" ? "bm" : "en";
  const p = PAPERS.find((x) => x.id === "binaural")!;
  const ui = TIER_UI[p.tier];

  return (
    <section id="rubric" className="border-b border-line py-20 sm:py-28">
      <div className="mx-auto max-w-[1320px] px-4 sm:px-6 lg:px-8">
        <Reveal>
          <Eyebrow>03 —— {t("l2.eyebrow3")}</Eyebrow>
          <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <h2 className="max-w-xl font-serif text-[36px] font-normal leading-[1.05] text-ink2 sm:text-[48px] lg:text-[60px] lg:leading-none">{t("l2.rubricH2")}</h2>
            <p className="max-w-md text-base leading-relaxed text-inksoft">{t("l2.rubricSub")}</p>
          </div>
        </Reveal>

        <div className="mt-10 grid gap-6 lg:grid-cols-[1fr_380px] xl:grid-cols-[1fr_420px]">
          {/* Left: big rubric card */}
          <Reveal delay={100}>
            <div className="h-full rounded-xl border border-line bg-white">
              <div className="flex items-center justify-between border-b border-line px-6 py-3.5 font-mono text-xs uppercase tracking-[0.1em] text-inksoft">
                <span>Rubric / {p.doi?.toUpperCase()}</span>
                <span className="flex items-center gap-1.5 text-tier-red"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-tier-red" />{t("l2.live")}</span>
              </div>
              <div className="p-6">
                <div className="flex items-center gap-5 max-sm:flex-col max-sm:items-start">
                  <ScoreDonut score={p.score} color={ui.donut} sub="/100" />
                  <div className="min-w-0 max-sm:mt-1">
                    <TierBadge tier={p.tier} solid lang={l} />
                    <h3 className="mt-3 font-serif text-[20px] leading-[28px] text-ink2">{p.title}</h3>
                    <p className="mt-1.5 font-mono text-xs text-inksoft">{p.venue} · {p.year} · {p.citations} {t("l2.citations")}</p>
                  </div>
                </div>
                {p.alert && <p className="mt-4 text-sm leading-relaxed text-tier-red">{p.alert[l]}</p>}
                <div className="mt-6 grid gap-x-8 border-t border-line pt-2 sm:grid-cols-2">
                  {(p.signals ?? []).map((s) => (
                    <div key={s.name.en} className="border-b border-line py-4">
                      <div className="flex items-baseline justify-between gap-3">
                        <h4 className="flex items-center gap-1.5 text-sm font-medium text-ink2">
                          {s.name[l]}
                          <span title={s.rationale[l]}><Icon name="info" size={13} className="text-inksoft" /></span>
                        </h4>
                        <p className="font-mono text-xs text-inksoft">{s.weight} {t("l2.weight")}
                          <span className="ml-2 font-semibold text-ink2">{s.score}</span>
                        </p>
                      </div>
                      <div className="mt-2.5"><Bar pct={s.score} color={ui.donut} /></div>
                      <p className="mt-2 text-[13px] leading-relaxed text-inksoft">{s.rationale[l]}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </Reveal>

          {/* Right: 3 stacked cards */}
          <div className="flex flex-col gap-4">
            <Reveal delay={150}>
              <div className="rounded-xl border border-line bg-white p-6">
                <p className="flex flex-wrap items-center gap-2 font-mono text-xs text-inksoft">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-line2 px-3 py-1"><Icon name="info" size={11} />{t("l2.predatoryChecklist")}</span>
                  <span className="inline-flex items-center rounded-full bg-ink2 px-3 py-1 text-white">{t("l2.failsItems")}</span>
                </p>
                <h3 className="mt-4 font-serif text-xl text-ink2">{t("l2.explainH")}</h3>
                <p className="mt-2 text-sm leading-relaxed text-inksoft">{t("l2.explainB")}</p>
              </div>
            </Reveal>
            <Reveal delay={200}>
              <div className="rounded-xl border border-line bg-white p-6">
                <p className="flex items-center gap-2.5 rounded-lg border border-dashed border-line2 px-4 py-3 font-mono text-sm text-inksoft">
                  <Icon name="search" size={15} />doi:10.0000/unresolved
                </p>
                <h3 className="mt-4 font-serif text-xl text-ink2">{t("l2.unsureH")}</h3>
                <p className="mt-2 text-sm leading-relaxed text-inksoft">{t("l2.unsureB")}</p>
              </div>
            </Reveal>
            <Reveal delay={250}>
              <div className="rounded-xl border border-line bg-white p-6">
                <p className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-lg border border-line2 px-3 py-1.5 font-mono text-xs text-inksoft"><Icon name="file" size={12} />.md</span>
                  <span className="inline-flex items-center gap-1.5 rounded-lg border border-line2 px-3 py-1.5 font-mono text-xs text-inksoft"><Icon name="file" size={12} />.pdf</span>
                </p>
                <h3 className="mt-4 font-serif text-xl text-ink2">{t("l2.exportsH")}</h3>
                <p className="mt-2 text-sm leading-relaxed text-inksoft">{t("l2.exportsB")}</p>
              </div>
            </Reveal>
          </div>
        </div>
      </div>
    </section>
  );
}
