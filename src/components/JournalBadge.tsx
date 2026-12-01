"use client";

import { useLang } from "@/i18n";
import type { TopicJournal } from "@/lib/types";

export function JournalBadge({ journal }: { journal: TopicJournal }) {
  const { t } = useLang();
  const c = journal.credibility_rubric;
  const retracted = c?.retracted || journal.is_retracted;
  const score = c?.score ?? 0;
  const tone = retracted || score < 50 ? "bad" : score < 70 ? "warn" : "good";
  const tones = {
    good: "border-good/40 bg-goodsoft text-good",
    warn: "border-warn/40 bg-warnsoft text-warn",
    bad: "border-bad/40 bg-badsoft text-bad",
  } as const;
  return (
    <span className={`inline-flex items-center rounded border px-2 py-1 text-xs font-semibold ${tones[tone]}`}>
      {t("paper.score")}: {score}
      {retracted ? ` · ${t("paper.retracted")}` : ""}
    </span>
  );
}
