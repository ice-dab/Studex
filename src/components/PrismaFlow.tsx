"use client";

import type { PrismaStage } from "@/lib/types";

// Pipeline order per PRISMA flow; duplicates_removed sits between identified and screened.
const STAGE_ORDER = ["identified", "duplicates_removed", "screened", "eligible", "included"] as const;

const STAGE_LABEL: Record<string, string> = {
  identified: "Identification",
  duplicates_removed: "Duplicates removed",
  screened: "Screening",
  eligible: "Eligibility",
  included: "Included",
};

export function PrismaFlow({ stages }: { stages: PrismaStage[] }) {
  if (stages.length === 0) return null;

  const byStage = new Map(stages.map((s) => [s.stage, s]));
  const ordered = [
    ...STAGE_ORDER.map((k) => byStage.get(k)).filter((s): s is PrismaStage => Boolean(s)),
    ...stages.filter((s) => !STAGE_ORDER.includes(s.stage as (typeof STAGE_ORDER)[number])),
  ];

  return (
    <ol className="card flex flex-col divide-y divide-ink/10">
      {ordered.map((s) => (
        <li key={s.stage} className="flex flex-col gap-1 p-4">
          <div className="flex items-baseline justify-between gap-4">
            <span className="font-semibold">{STAGE_LABEL[s.stage] ?? s.stage.replace(/_/g, " ")}</span>
            <span className="font-serif text-2xl font-bold text-teal-hover" aria-label={`${s.stage}: ${s.count}`}>
              {s.count}
            </span>
          </div>
          {s.exclude_reasons.length > 0 && (
            <p className="text-sm text-ink/70">
              {s.exclude_reasons.join("; ")}
            </p>
          )}
        </li>
      ))}
    </ol>
  );
}
