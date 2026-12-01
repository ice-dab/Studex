"use client";

import { useEffect, useRef, useState } from "react";
import { useLang } from "@/i18n";
import { HERO_PREVIEW } from "./data";
import { Icon, TierBadge } from "./bits";
import { TiltBoard } from "./motion/TiltBoard";
import { useReducedMotion } from "./motion/useReducedMotion";

// Hero preview panel: 3D pointer tilt (TiltBoard) + a self-contained demo
// sequence (search → verify → Credible → Check → Retracted → stamp).
//
// State separation (spec §6):
// - initialState: the full composition rendered on first paint (no skeleton,
//   no hide-then-show) — SSR markup below is already complete.
// - demoState: one stage counter ("idle" → "typing" → "verifying" → "done");
//   the cards re-enter via CSS opacity/transform when a stage flips, so the
//   initial frame is identical to the finished frame.
// - pointerState / isPointerInside: owned by TiltBoard, never tied to the
//   demo timeline.
// - reducedMotion: stages resolve instantly (all visible, no motion).
//
// Timer discipline (spec §4): one setTimeout chain inside a single effect,
// guarded by a cancelled flag — React 18 StrictMode double-mount and
// unrelated re-renders cannot start a second chain.

type DemoStage = "idle" | "typing" | "verifying" | "done";

const STAGE_MS = { idle: 400, typing: 1500, verifying: 1100 } as const;

function PreviewCard() {
  const { lang, t } = useLang();
  const reducedMotion = useReducedMotion();
  const [stage, setStage] = useState<DemoStage>("idle");
  const [typed, setTyped] = useState("");
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);

  useEffect(() => {
    let cancelled = false;
    const schedule = (fn: () => void, ms: number) => {
      const id = setTimeout(() => { if (!cancelled) fn(); }, ms);
      timers.current.push(id);
    };

    if (reducedMotion) {
      // Minimal motion: settle on the finished state immediately.
      setStage("done");
      setTyped(t("l2.heroQuery"));
      return () => { cancelled = true; };
    }

    // Demo starts only after the page is ready (post-paint), never on the
    // very first frame — that frame is the spec's initial state.
    schedule(() => {
      const query = t("l2.heroQuery");
      let i = 0;
      const type = () => {
        if (cancelled) return;
        i += 1;
        setTyped(query.slice(0, i));
        if (i < query.length) {
          const id = setTimeout(type, 28 + Math.random() * 40);
          timers.current.push(id);
        }
      };
      setStage("typing");
      type();
    }, STAGE_MS.idle);
    schedule(() => setStage("verifying"), STAGE_MS.idle + STAGE_MS.typing);
    schedule(() => setStage("done"), STAGE_MS.idle + STAGE_MS.typing + STAGE_MS.verifying);

    return () => {
      cancelled = true;
      timers.current.forEach(clearTimeout);
      timers.current = [];
    };
    // t() is stable per language; a language switch restarts the sequence
    // cleanly (old chain cancelled, new one scheduled).
  }, [reducedMotion, t]);

  const verifying = stage === "verifying";
  const done = stage === "done";
  const fullQuery = t("l2.heroQuery");

  // Card reveal is staggered only while the demo is running; before the
  // sequence starts and after it ends every card sits in the same resting
  // style — so reload never sees a different composition (spec §4).
  const cardStyle = (i: number): React.CSSProperties => {
    if (reducedMotion || stage === "idle" || done) return {};
    return {
      opacity: 0,
      transform: "translateY(6px)",
      transition: "opacity 480ms ease-out, transform 480ms ease-out",
      transitionDelay: `${i * 140}ms`,
      ...(verifying ? { opacity: 1, transform: "none" } : {}),
    };
  };
  const stampStyle: React.CSSProperties = (reducedMotion || stage === "idle" || done)
    ? {}
    : { opacity: 0, transform: "scale(0.94)", transition: "opacity 300ms ease-out, transform 300ms ease-out" };

  // initialState shows the full query; the demo clears and retypes it once
  // the sequence starts (after page ready) — never on the first frame.
  const queryText = reducedMotion || stage === "idle" ? fullQuery : typed;
  const statusText = verifying
    ? lang === "ms" ? "Mengesahkan…" : "Verifying…"
    : done
      ? "3 / 3"
      : "1 / 3";

  return (
    <TiltBoard className="relative">
      <span aria-hidden="true" data-hero-stamp="" className="absolute -right-3 -top-4 z-10" style={{ padding: 4, ...stampStyle }}>
        <span className="block rotate-[7deg] rounded border-2 border-dashed border-tier-red bg-white px-3 py-1.5 font-mono text-[11px] font-bold uppercase tracking-[0.1em] text-tier-red shadow-sm">
          {t("l2.stamp")}
        </span>
      </span>
      <div className="rounded-xl border border-line bg-white p-5 shadow-[0_1px_2px_rgba(20,20,19,0.03),0_12px_32px_rgba(20,20,19,0.07)]">
        <div className="flex items-center justify-between font-mono text-xs uppercase tracking-[0.1em] text-inksoft">
          <span>Studex / Search</span>
          <span className={`flex items-center gap-1.5 ${done ? "text-tier-green" : "text-inksoft"}`}>
            {done && <span className="h-1.5 w-1.5 rounded-full bg-tier-green" />}
            {statusText}
          </span>
        </div>
        <div className="relative mt-3">
          <span aria-hidden="true" className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-inksoft"><Icon name="search" size={15} /></span>
          <p className="flex h-11 items-center rounded-lg border border-line bg-white pl-10 pr-4 text-sm text-ink2">
            {queryText}
            {stage === "typing" && <span className="ml-0.5 inline-block h-4 w-[2px] animate-pulse bg-inksoft" aria-hidden="true" />}
          </p>
        </div>
        <ul className="mt-3 flex flex-col gap-2.5">
          {HERO_PREVIEW.map((p, i) => {
            const retracted = p.tier === "retracted";
            // Row hover (video analysis task): border darker + soft shadow under
            // the row, NO translate/scale. Applies to result rows only — the
            // searchbar/badge/stamp carry no hover. Border color must stay
            // darker on hover in BOTH row variants.
            const hoverCls = retracted
              ? "hover:border-[#E3A9A9] hover:shadow-[0_6px_16px_rgba(185,28,28,0.10)]"
              : "hover:border-line2 hover:shadow-[0_6px_16px_rgba(20,20,19,0.10)]";
            return (
              <li key={p.id} data-hero-card="" style={cardStyle(i)} className={`rounded-lg border p-3.5 transition-[border-color,box-shadow] duration-200 ${retracted ? "border-tier-redline bg-tier-redbg" : "border-line bg-white"} ${hoverCls}`}>
                <div className="flex items-start justify-between gap-3">
                  <p className="line-clamp-2 font-serif text-[15px] leading-snug text-ink2">{p.title}</p>
                  <span className="shrink-0"><TierBadge tier={p.tier} score={p.score} solid={retracted} lang={lang === "ms" ? "bm" : "en"} /></span>
                </div>
                <p className="mt-1.5 font-mono text-xs text-inksoft">{p.year} · {p.venue}</p>
                {retracted && p.alert && (
                  <p className="mt-2 text-xs leading-relaxed text-tier-red">{p.alert[lang === "ms" ? "bm" : "en"]}</p>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </TiltBoard>
  );
}

export function Hero() {
  const { t } = useLang();
  const metrics: [string, string][] = [
    ["4", t("l2.metric1")],
    ["0–100", t("l2.metric2")],
    ["<1s", t("l2.metric3")],
  ];
  return (
    <section id="top" className="paper-grain relative overflow-hidden pb-16 pt-28 sm:pt-32 lg:pb-24 lg:pt-36">
      <div className="mx-auto grid max-w-[1320px] items-start gap-12 px-4 sm:px-6 lg:grid-cols-2 lg:gap-16 lg:px-8">
        <div>
          <p className="mb-7 inline-flex items-center gap-2 rounded-lg border border-line2 bg-white px-3 py-1.5 font-mono text-xs uppercase tracking-[0.14em] text-inksoft">
            <span className="h-1.5 w-1.5 rounded-full bg-accent" />
            {t("l2.eyebrow")}
          </p>
          <h1 className="font-serif text-[44px] font-normal leading-[1.02] tracking-[-0.015em] text-ink2 sm:text-[64px] sm:tracking-[-0.02em] lg:text-[84px] lg:tracking-[-0.025em] xl:text-[92px] xl:leading-[1.0] xl:tracking-[-0.03em]">
            {t("l2.h1l1")}<br />{t("l2.h1l2")}<br /><em className="italic text-tier-green">{t("l2.h1l3")}</em>
          </h1>
          <p className="mt-6 max-w-[480px] text-base leading-relaxed text-inksoft">{t("l2.heroSub")}</p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <a href="/login" className="inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-accent px-5 text-sm font-semibold text-white transition-colors hover:bg-accent-hover">
              {t("l2.openStudex")} <Icon name="arrowUpRight" size={14} />
            </a>
            <a href="#demo" className="inline-flex h-11 items-center justify-center gap-2 rounded-lg border border-ink2 px-5 text-sm font-semibold text-ink2 transition-colors hover:bg-white">
              {t("l2.tryDemo")} <Icon name="arrowDown" size={14} />
            </a>
          </div>
          <dl className="mt-10 grid grid-cols-3 border-t border-line2 pt-5">
            {metrics.map(([v, label], i) => (
              <div key={label} className={i > 0 ? "pl-5" : ""}>
                <dt className="font-mono text-2xl font-semibold leading-8 text-ink2">{v}</dt>
                <dd className="mt-1 text-xs text-inksoft">{label}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="lg:pl-4">
          <PreviewCard />
        </div>
      </div>
    </section>
  );
}
