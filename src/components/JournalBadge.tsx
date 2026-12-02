"use client";

import { useLang } from "@/i18n";
import type { TopicJournal } from "@/lib/types";

export function JournalBadge({ journal }: { journal: TopicJournal }) {
  const { t } = useLang();
  const cr = journal.credibility_rubric;
  const retracted = cr?.retracted || journal.is_retracted;
  const score = cr?.score ?? 0;
  const tone = retracted || score < 50 ? "bad" : score < 70 ? "warn" : "ok";
  return (
    <span className={`v2-badge v2-badge-${tone}`}>
      {t("paper.score")}: {score}
      {retracted ? ` · ${t("paper.retracted")}` : ""}
    </span>
  );
}
