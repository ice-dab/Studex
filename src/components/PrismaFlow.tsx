"use client";

import { useT } from "@/i18n/w12b";
import type { PrismaStage } from "@/lib/types";

// Pipeline order per PRISMA flow; duplicates_removed sits between identified and screened.
const STAGE_ORDER = ["identified", "duplicates_removed", "screened", "eligible", "included"] as const;

export function PrismaFlow({ stages }: { stages: PrismaStage[] }) {
  const { t: x } = useT();
  if (stages.length === 0) return null;

  const byStage = new Map(stages.map((s) => [s.stage, s]));
  const ordered = [
    ...STAGE_ORDER.map((k) => byStage.get(k)).filter((s): s is PrismaStage => Boolean(s)),
    ...stages.filter((s) => !STAGE_ORDER.includes(s.stage as (typeof STAGE_ORDER)[number])),
  ];

  return (
    <ol className="v2-card v2-rows overflow-hidden">
      {ordered.map((s) => (
        <li key={s.stage} className="flex flex-col gap-1 px-5 py-4">
          <div className="flex items-baseline justify-between gap-4">
            <span className="v2-eyebrow !text-[var(--ink)]">{STAGE_ORDER.includes(s.stage as (typeof STAGE_ORDER)[number]) ? x(`topic.stage.${s.stage}`) : s.stage.replace(/_/g, " ")}</span>
            <span className="font-[family-name:var(--font-serif-v2)] text-[32px] leading-none text-[var(--accent)]" aria-label={`${s.stage}: ${s.count}`}>
              {s.count}
            </span>
          </div>
          {s.exclude_reasons.length > 0 && (
            <p className="v2-body !text-[14px]">
              {s.exclude_reasons.join("; ")}
            </p>
          )}
        </li>
      ))}
    </ol>
  );
}
