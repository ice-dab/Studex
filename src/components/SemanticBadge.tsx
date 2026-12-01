"use client";

import { useLang } from "@/i18n";

export type BadgeTone = "good" | "warn" | "bad";

const TONE_CLASS: Record<BadgeTone, string> = {
  good: "border-good/40 bg-goodsoft text-good",
  warn: "border-warn/40 bg-warnsoft text-warn",
  bad: "border-bad/40 bg-badsoft text-bad",
};

/**
 * Semantic credibility badge (green/amber/red) for history rows, dashboard
 * cards, and topic lists. Score >= 70 good, 50-69 warn, < 50 or retracted bad.
 */
export function CredibilityBadge({
  score,
  retracted = false,
}: {
  score: number | null;
  retracted?: boolean;
}) {
  const { t } = useLang();
  if (score == null && !retracted) return null;
  const tone: BadgeTone =
    retracted || (score ?? 0) < 50 ? "bad" : (score ?? 0) < 70 ? "warn" : "good";
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-semibold ${TONE_CLASS[tone]}`}>
      {retracted ? t("paper.retracted") : `${t("paper.score")}: ${score}`}
    </span>
  );
}
