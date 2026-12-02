"use client";

import { useLang } from "@/i18n";

export type BadgeTone = "good" | "warn" | "bad";

const TONE_CLASS: Record<BadgeTone, string> = {
  good: "v2-badge-ok",
  warn: "v2-badge-warn",
  bad: "v2-badge-bad",
};

/**
 * Semantic credibility badge v2 (dot + label). Score >= 70 ok, 50-69 warn,
 * < 50 or retracted bad.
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
    <span className={`v2-badge ${TONE_CLASS[tone]}`}>
      {retracted ? t("paper.retracted") : `${t("paper.score")}: ${score}`}
    </span>
  );
}
