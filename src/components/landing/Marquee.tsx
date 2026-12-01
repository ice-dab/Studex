"use client";

import { useLang } from "@/i18n";
import { Icon } from "./bits";

// Sequence from reference marquee: pill + italic serif label, x2 sets.
const ITEMS: { pillKey: string; labelKey: string; kind: "green" | "amber" | "red-solid" }[] = [
  { pillKey: "l2.bCredible", labelKey: "l2.mCitation", kind: "green" },
  { pillKey: "l2.bCheck", labelKey: "l2.mRetraction", kind: "amber" },
  { pillKey: "l2.bFlagged", labelKey: "l2.mPredatory", kind: "red-solid" },
  { pillKey: "l2.bCredible", labelKey: "l2.mMetadata", kind: "green" },
  { pillKey: "l2.bCheck", labelKey: "l2.mCredibility", kind: "amber" },
  { pillKey: "l2.bFlagged", labelKey: "l2.mRead", kind: "red-solid" },
];

const PILL: Record<string, string> = {
  green: "border-tier-greenline bg-tier-greenbg text-tier-green",
  amber: "border-tier-amberline bg-tier-amberbg text-tier-amber",
  "red-solid": "border-transparent bg-tier-red text-white",
};

function Row() {
  const { t } = useLang();
  return (
    <div className="flex shrink-0 items-center gap-10 pr-10" aria-hidden="true">
      {ITEMS.map((it, i) => (
        <span key={i} className="flex items-center gap-3.5">
          <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-xs font-medium ${PILL[it.kind]}`}>
            <Icon name={it.kind === "green" ? "shield" : it.kind === "amber" ? "warn" : "alert"} size={11} />
            {t(it.pillKey)}
          </span>
          <span className="font-serif text-3xl italic text-ink2 sm:text-4xl">{t(it.labelKey)}</span>
        </span>
      ))}
    </div>
  );
}

export function Marquee() {
  return (
    <div className="marquee-wrap overflow-hidden border-y border-ink2 bg-p2 py-12">
      <div className="marquee-track flex w-max">
        <Row />
        <Row />
      </div>
    </div>
  );
}
