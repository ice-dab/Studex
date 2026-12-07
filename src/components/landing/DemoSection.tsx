"use client";

import { useMemo, useState } from "react";
import { useLang } from "@/i18n";
import { FILTER_GROUP, PAPERS, TIER_LABEL, type Paper, type Tier } from "./data";
import { Bar, Eyebrow, Icon, ScoreDonut, TIER_UI, TierBadge } from "./bits";
import { Reveal } from "./Reveal";

const L = (lang: string) => (lang === "ms" ? "bm" : "en") as "en" | "bm";

type Filter = "all" | "credible" | "check" | "flagged";

const QUICK_TAGS = ["microplastics", "antiviral", "learning", "LLM"];

function matches(f: Filter, tier: Tier) {
  return f === "all" ? true : f === "flagged" ? tier === "retracted" || tier === "predatory" : f === "check" ? tier === "check" : tier === "credible";
}

function PaperRow({ p, active, onSelect, label, l }: { p: Paper; active: boolean; onSelect: () => void; label: string; l: "en" | "bm" }) {
  const flagged = p.tier === "retracted" || p.tier === "predatory";
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={active}
      className={`w-full rounded-xl border p-4 text-left transition-colors sm:p-5 ${
        active ? (flagged ? "border-tier-red bg-tier-redbg/60" : "border-accent bg-tier-greenbg/50") : "border-line bg-white hover:border-inksoft"
      }`}
    >
      <div className="flex items-start justify-between gap-4 max-sm:flex-col max-sm:gap-2">
        <div className="min-w-0">
          <h3 className="font-serif text-[18px] leading-[26px] text-ink2 sm:text-[20px] sm:leading-[28px]">{p.title}</h3>
          <p className="mt-1.5 text-sm text-inksoft">{p.authors}</p>
          <p className="mt-1 font-mono text-xs text-inksoft">{p.year} · {p.venue} · {p.citations} {label}</p>
        </div>
        <span className="shrink-0 max-sm:w-fit">
          <TierBadge tier={p.tier} score={p.score} solid={flagged} lang={l} />
        </span>
      </div>
    </button>
  );
}

function RubricPanel({ p }: { p: Paper }) {
  const { lang, t } = useLang();
  const l = L(lang);
  const ui = TIER_UI[p.tier];
  const flagged = p.tier === "retracted" || p.tier === "predatory";
  return (
    <div className="rounded-xl border border-line bg-white p-6">
      <div className="flex items-center gap-5 max-sm:flex-col max-sm:items-start">
        <ScoreDonut score={p.score} color={ui.donut} sub="/100" />
        <div className="min-w-0 max-sm:mt-1">
          <Eyebrow>{t("l2.credScore")}</Eyebrow>
          <div className="mt-2.5">
            <TierBadge tier={p.tier} solid={flagged} lang={l} />
          </div>
        </div>
      </div>

      <h3 className="mt-5 font-serif text-[20px] leading-[28px] text-ink2">{p.title}</h3>
      <p className="mt-2 font-mono text-xs leading-relaxed text-inksoft">
        {p.authors} · {p.venue} · {p.year}{p.doi ? ` · ${p.doi}` : ""}
      </p>

      {p.alert && (
        <div className="mt-4 rounded-lg border border-tier-redline bg-tier-redbg p-4">
          <p className="flex items-start gap-2 text-sm font-semibold text-tier-red">
            <span className="mt-0.5 shrink-0"><Icon name="alert" size={15} /></span>
            {p.alert[l]}
          </p>
          {p.alert.note && <p className="mt-1.5 pl-6 text-sm text-inksoft">{p.alert.note[l]}</p>}
        </div>
      )}

      <p className="mt-6 border-t border-line pt-4 font-mono text-xs uppercase tracking-[0.1em] text-inksoft">{t("l2.signalRubric")}</p>
      {/* QA-020 (definition-list): div boleh sebagai group, tapi hanya dt/dd di dalamnya.
          Bar + rationale dipindah keluar group div menjadi sibling-nya. */}
      <dl className="mt-2 flex flex-col">
        {(p.signals ?? []).map((s) => (
          <div key={s.name.en} className="contents">
            <dt className="flex items-center gap-1.5 text-sm font-medium text-ink2">
              {s.name[l]}
              <span title={s.rationale[l]}><Icon name="info" size={13} className="text-inksoft" /></span>
            </dt>
            <dd className="font-mono text-xs text-inksoft">{s.weight} {t("l2.weight")}
              <span className="ml-2 font-semibold text-ink2">{s.score}</span>
            </dd>
          </div>
        ))}
      </dl>
      <div className="mt-2 flex flex-col">
        {(p.signals ?? []).map((s, i) => (
          <div key={s.name.en} className="border-b border-line py-4 last:border-b-0">
            <div className="mt-2.5"><Bar index={i} pct={s.score} color={ui.donut} /></div>
            <p className="mt-2 text-[13px] leading-relaxed text-inksoft">{s.rationale[l]}</p>
          </div>
        ))}
      </div>

      <div className="mt-5 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => {
            const md = [
              `# ${p.title}`,
              "",
              `- Authors: ${p.authors}`,
              `- Venue: ${p.venue} (${p.year})`,
              `- Citations: ${p.citations}`,
              `- Credibility: ${p.score}/100 — ${TIER_LABEL[p.tier][l]}`,
              p.alert ? `- Note: ${p.alert[l]}` : "",
              ...(p.signals ?? []).map((s) => `- ${s.name[l]} (${s.weight}): ${s.score} — ${s.rationale[l]}`),
            ].join("\n");
            const blob = new Blob([md], { type: "text/markdown" });
            const a = document.createElement("a");
            a.href = URL.createObjectURL(blob);
            a.download = `${p.id}.md`;
            a.click();
            URL.revokeObjectURL(a.href);
          }}
          className="inline-flex h-11 items-center gap-2 rounded-lg border border-line bg-white px-4 text-sm font-semibold text-ink2 transition-colors hover:bg-p2"
        >
          <Icon name="file" size={15} /> {t("l2.exportMd")}
        </button>
        <button
          type="button"
          onClick={() => window.alert(t("l2.pdfPlaceholder"))}
          title={t("l2.pdfPlaceholder")}
          className="inline-flex h-11 items-center gap-2 rounded-lg border border-line bg-white px-4 text-sm font-semibold text-ink2 transition-colors hover:bg-p2"
        >
          <Icon name="file" size={15} /> {t("l2.exportPdf")}
        </button>
      </div>
    </div>
  );
}

export function DemoSection() {
  const { lang, t } = useLang();
  const l = L(lang);
  const [filter, setFilter] = useState<Filter>("all");
  const [selected, setSelected] = useState<string>("x17");
  const [query, setQuery] = useState("");

  const counts = useMemo(() => ({
    all: PAPERS.length,
    credible: PAPERS.filter((p) => p.tier === "credible").length,
    check: PAPERS.filter((p) => p.tier === "check").length,
    flagged: PAPERS.filter((p) => p.tier === "retracted" || p.tier === "predatory").length,
  }), []);

  const visible = PAPERS.filter((p) => matches(filter, p.tier) && (query ? (p.title + p.venue).toLowerCase().includes(query.toLowerCase()) : true));
  const paper = PAPERS.find((p) => p.id === selected) ?? PAPERS[2];

  return (
    <section id="demo" className="border-b border-line bg-[#FAFAF8] py-20 sm:py-28">
      <div className="mx-auto max-w-[1320px] px-4 sm:px-6 lg:px-8">
        <Reveal>
          <Eyebrow>01 —— {t("l2.eyebrow1")}</Eyebrow>
          <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <h2 className="max-w-xl font-serif text-[36px] font-normal leading-[1.05] text-ink2 sm:text-[48px] lg:text-[60px] lg:leading-none">{t("l2.demoH2")}</h2>
            <p className="max-w-md text-base leading-relaxed text-inksoft">{t("l2.demoSub")}
              <span className="mt-1 block font-mono text-xs text-inksoft">* {t("l2.demoNote")}</span>
            </p>
          </div>
        </Reveal>

        <Reveal delay={100}>
          <div className="mt-8 flex flex-col gap-3">
            <div className="relative">
              <span aria-hidden="true" className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-inksoft"><Icon name="search" size={16} /></span>
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t("l2.demoPlaceholder")}
                aria-label={t("l2.demoPlaceholder")}
                className="h-12 w-full rounded-lg border border-line bg-white pl-11 pr-4 text-sm text-ink2 placeholder:text-inksoft focus:border-accent focus:outline-none"
              />
            </div>
            <div role="group" aria-label={t("l2.filterLabel")} className="flex flex-wrap items-center gap-2">
              {FILTER_GROUP.map((f) => {
                const on = filter === f.key;
                return (
                  <button
                    key={f.key}
                    type="button"
                    aria-pressed={on}
                    onClick={() => setFilter(f.key)}
                    className={`flex h-10 items-center gap-1.5 rounded-full border px-4 font-mono text-xs font-medium transition-colors ${
                      on ? "border-transparent bg-ink2 text-white" : "border-line2 bg-white text-inksoft hover:border-inksoft hover:text-ink2"
                    }`}
                  >
                    {f.label[l]}
                    <span className="opacity-70">{counts[f.key]}</span>
                  </button>
                );
              })}
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs uppercase tracking-[0.1em] text-inksoft">{t("l2.try")}</span>
              {QUICK_TAGS.map((tag) => (
                <button key={tag} type="button" onClick={() => setQuery(tag)} className="rounded-full border border-dashed border-line2 px-3 py-1 font-mono text-xs text-inksoft transition-colors hover:border-accent hover:text-accent">
                  {tag}
                </button>
              ))}
            </div>
            <p className="font-mono text-xs text-inksoft">{visible.length} {t("l2.results")}</p>
          </div>
        </Reveal>

        <Reveal delay={150}>
          <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_420px] xl:grid-cols-[1fr_460px]">
            <div className="flex flex-col gap-2.5">
              {visible.map((p) => (
                <PaperRow key={p.id} p={p} active={p.id === paper.id} onSelect={() => setSelected(p.id)} label={t("l2.citations")} l={l} />
              ))}
              {visible.length === 0 && (
                <p className="rounded-xl border border-dashed border-line2 p-8 text-center text-sm text-inksoft">{t("l2.noResults")}</p>
              )}
            </div>
            <div aria-live="polite" className="rounded-2xl border border-line2 bg-white p-4 sm:p-5">
              <p className="mb-3 font-mono text-xs text-inksoft">{t("l2.selectPaper")}</p>
              <RubricPanel p={paper} />
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
