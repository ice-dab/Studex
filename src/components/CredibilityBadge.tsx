"use client";

import { useLang } from "@/i18n";
import type { Paper } from "@/lib/types";

export function CredibilityBadge({ paper }: { paper: Paper }) {
  const { t } = useLang();
  const c = paper.credibility;
  const retracted = c?.retracted || paper.is_retracted;
  const high = c?.score != null && c.score >= 70;
  return (
    <div className="mt-2 flex flex-wrap gap-2 text-xs">
      {retracted && (
        <span className="rounded bg-red-600 px-2 py-1 font-bold text-white">{t("paper.retracted")}</span>
      )}
      {c && (
        <span
          className={`rounded px-2 py-1 font-semibold ${
            retracted
              ? "bg-red-100 text-red-800"
              : high
                ? "bg-green-100 text-green-800"
                : "bg-yellow-100 text-yellow-800"
          }`}
        >
          {t("paper.score")}: {c.score} · {c.citation_band}
        </span>
      )}
      {c?.predatory_flags?.length > 0 && (
        <span className="rounded bg-orange-100 px-2 py-1 font-semibold text-orange-800">
          {c.predatory_flags.length} {t("paper.predatoryFlags")}
        </span>
      )}
    </div>
  );
}
