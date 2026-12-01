"use client";

import { useLang } from "@/i18n";
import { STATUS_LABEL } from "@/lib/types";

/**
 * Semantic status pill (green completed / amber running-created / red failed)
 * with human labels replacing raw API enums. Falls back to the raw string for
 * unknown statuses (still visible, never silently dropped).
 */
export function StatusPill({ status }: { status: string }) {
  const { lang } = useLang();
  const label = STATUS_LABEL[status]?.[lang] ?? status;
  const tone =
    status === "completed"
      ? "border-good/40 bg-goodsoft text-good"
      : status === "failed"
        ? "border-bad/40 bg-badsoft text-bad"
        : "border-warn/40 bg-warnsoft text-warn";
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-semibold ${tone}`}>
      {label}
    </span>
  );
}
