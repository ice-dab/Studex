"use client";

import { useState } from "react";
import { useLang } from "@/i18n";

type Tier = "credible" | "check" | "retracted";
type Filter = "all" | "credible" | "check" | "flagged";

type Row = {
  title: string;
  year: string;
  journal: string;
  citations: string;
  tier: Tier;
};

const ROWS: Row[] = [
  {
    title: "Machine learning in education: a systematic review of empirical studies",
    year: "2023",
    journal: "Computers & Education",
    citations: "212",
    tier: "credible",
  },
  {
    title: "Adaptive learning systems and student outcomes in higher education",
    year: "2021",
    journal: "J. of Educational Technology",
    citations: "48",
    tier: "check",
  },
  {
    title: "Neural networks for predicting academic performance",
    year: "2019",
    journal: "Int. J. of Emerging Research",
    citations: "17",
    tier: "retracted",
  },
];

const TIER_STYLE: Record<Tier, { pill: string; labelKey: string }> = {
  credible: { pill: "border-badge-credible-border bg-badge-credible-bg text-badge-credible-text", labelKey: "landing.badgeCredible" },
  check: { pill: "border-badge-check-border bg-badge-check-bg text-badge-check-text", labelKey: "landing.badgeCheck" },
  retracted: { pill: "border-badge-retracted-border bg-badge-retracted-bg text-badge-retracted-text", labelKey: "landing.badgeRetracted" },
};

export { TIER_STYLE };
export type { Tier };

export function DemoCard() {
  const { t } = useLang();
  const [filter, setFilter] = useState<Filter>("all");

  const filters: { key: Filter; labelKey: string; count: number }[] = [
    { key: "all", labelKey: "landing.pillAll", count: ROWS.length },
    { key: "credible", labelKey: "landing.pillCredible", count: ROWS.filter((r) => r.tier === "credible").length },
    { key: "check", labelKey: "landing.pillCheck", count: ROWS.filter((r) => r.tier === "check").length },
    { key: "flagged", labelKey: "landing.pillFlagged", count: ROWS.filter((r) => r.tier === "retracted").length },
  ];

  const visible = ROWS.filter((r) =>
    filter === "all" ? true
    : filter === "flagged" ? r.tier === "retracted"
    : r.tier === filter
  );

  return (
    <div className="rounded-xl border border-card-border bg-white p-5 shadow-card-soft">
      <div role="search" aria-label={t("search.results")} className="relative">
        <span aria-hidden="true" className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-muted">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
        </span>
        <p className="flex h-11 items-center overflow-hidden whitespace-nowrap text-ellipsis rounded-lg border border-hairline bg-paper-input px-11 text-sm text-muted">
          {t("search.button")}: {t("landing.demoQuery")}
        </p>
      </div>

      <div role="group" aria-label="Credibility filter" className="mt-4 flex flex-wrap gap-2">
        {filters.map((f) => (
          <button
            key={f.key}
            type="button"
            aria-pressed={filter === f.key}
            onClick={() => setFilter(f.key)}
            className={`flex h-11 items-center rounded-full border px-4 text-sm font-medium transition-colors ${
              filter === f.key
                ? "border-ink bg-ink text-white"
                : "border-hairline bg-white text-body hover:border-muted hover:text-ink"
            }`}
          >
            {t(f.labelKey)}
            <span className="ml-1.5 text-xs opacity-70">{f.count}</span>
          </button>
        ))}
      </div>

      <ul className="mt-4 flex flex-col">
        {visible.map((r) => {
          const s = TIER_STYLE[r.tier];
          return (
            <li key={r.title} className="flex items-start justify-between gap-4 border-t border-hairline-soft py-4">
              <div className="min-w-0">
                <p className="font-serif text-[15px] leading-snug text-ink">{r.title}</p>
                <p className="mt-1.5 text-[13px] text-muted">
                  {r.year} · {r.journal} · {r.citations} {t("paper.citations")}
                </p>
              </div>
              <span className={`shrink-0 rounded-full border px-2.5 py-1 text-xs font-medium ${s.pill}`}>
                {t(s.labelKey)}
              </span>
            </li>
          );
        })}
        {visible.length === 0 && (
          <li className="border-t border-hairline-soft py-6 text-center text-sm text-muted">{t("search.empty")}</li>
        )}
      </ul>

      <p className="mt-4 border-t border-hairline-soft pt-3 text-xs leading-relaxed text-muted">{t("landing.disclaimer")}</p>
    </div>
  );
}
