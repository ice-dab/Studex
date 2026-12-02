"use client";

import { useLang } from "@/i18n";
import { STATUS_LABEL } from "@/lib/types";

/** Badge status v2 (dot + label, spec §5.7). Status tak dikenal: label mentah, tone warn. */
const TONE: Record<string, string> = { completed: "ok", failed: "bad", created: "idle" };

export function StatusPill({ status }: { status: string }) {
  const { lang } = useLang();
  const label = STATUS_LABEL[status]?.[lang] ?? status;
  return <span className={`v2-badge v2-badge-${TONE[status] ?? "warn"}`}>{label}</span>;
}
