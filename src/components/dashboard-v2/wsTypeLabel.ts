// RUN_ID=aa7e960d-c2e2-4057-b6e0-246e0ef36538
// QA-030: label tipe workspace humanis (enum -> label EN/BM) — dipakai kartu
// workspace dashboard & sidebar. Sumber label: modal-i18n MODAL_COPY.types
// (satu sumber kebenaran, tidak duplikat copy).
import { MODAL_COPY } from "./modal-i18n";

export function wsTypeLabel(type: string | null | undefined, lang: "en" | "bm"): string | null {
  if (!type) return null;
  const t = type.trim().toLowerCase();
  const pair = (MODAL_COPY.types as Record<string, { title: readonly [string, string] }>)[t]?.title;
  if (pair) return lang === "bm" ? pair[1] : pair[0];
  return null;
}
