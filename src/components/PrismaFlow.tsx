"use client";

import { useLang } from "@/i18n";
import type { PrismaStage } from "@/lib/types";

export function PrismaFlow({ stages }: { stages: PrismaStage[] }) {
  const { t } = useLang();
  if (stages.length === 0) return null;

  return (
    <ol className="card flex flex-col divide-y divide-ink/10">
      {stages.map((s) => (
        <li key={s.stage} className="flex flex-col gap-1 p-4">
          <div className="flex items-baseline justify-between gap-4">
            <span className="font-semibold capitalize">{s.stage.replace(/_/g, " ")}</span>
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
