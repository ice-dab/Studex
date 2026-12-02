"use client";

import { useLang } from "@/i18n";
import type { Paper } from "@/lib/types";

export function CredibilityBadge({ paper }: { paper: Paper }) {
  const { t } = useLang();
  const c = paper.credibility;
  const retracted = c?.retracted || paper.is_retracted;
  const high = c?.score != null && c.score >= 70;
  return (
    <div className="mt-2 flex flex-wrap gap-2">
      {retracted && <span className="v2-badge v2-badge-bad">{t("paper.retracted")}</span>}
      {c && (
        <span className={`v2-badge ${retracted ? "v2-badge-bad" : high ? "v2-badge-ok" : "v2-badge-warn"}`}>
          {t("paper.score")}: {c.score} · {c.citation_band}
        </span>
      )}
      {c?.predatory_flags?.length > 0 && (
        <span className="v2-badge v2-badge-warn">
          {c.predatory_flags.length} {t("paper.predatoryFlags")}
        </span>
      )}
    </div>
  );
}
