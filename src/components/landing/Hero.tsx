"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import { useLang } from "@/i18n";
import { HERO_PREVIEW } from "./data";
import { TIER_LABEL, type Tier } from "./data";
import { scrollToId, Icon } from "./bits";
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

type DemoStage = 0 | 1 | 2 | 3 | 4;

// Reference stage timeline: [900, 1500, 2100, 3000] — stage i reveals row i
// (skeleton→resolve), stage 3 sweeps the scan-wipe on the flagged row,
// stage 4 lands the stamp. Stage 0 is our spec'd initial state (fully
// composed first paint — no skeleton on frame 1).
const STAGE_MS = [900, 1500, 2100, 3000] as const;

/* ---------- Hero instrument badge — reference DOM fidelity ---------- */
// lucide-style icons, stroke-width 2.4, h-4 w-4 (reference markup)
const BADGE_ICONS: Record<Tier, React.ReactNode> = {
  credible: (<><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" /><path d="m9 12 2 2 4-4" /></>),
  check: (<><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" /><path d="M12 9v4" /><path d="M12 17h.01" /></>),
  retracted: (<><path d="M12 16h.01" /><path d="M12 8v4" /><path d="M15.312 2a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586l-4.688-4.688A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2z" /></>),
  predatory: (<><path d="M12 16h.01" /><path d="M12 8v4" /><path d="M15.312 2a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586l-4.688-4.688A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2z" /></>),
};

// Reference colors: Credible #15803D/#EEF8F1, Check #B45309/#FDF6E7,
// Retracted solid white-on-#B91C1C.
const BADGE_STYLE: Record<Tier, { color: string; background: string; borderColor: string }> = {
  credible: { color: "#15803D", background: "#EEF8F1", borderColor: "#15803D" },
  check: { color: "#B45309", background: "#FDF6E7", borderColor: "#B45309" },
  retracted: { color: "#FFFFFF", background: "#B91C1C", borderColor: "#B91C1C" },
  predatory: { color: "#FFFFFF", background: "#B91C1C", borderColor: "#B91C1C" },
};

function HeroBadge({ tier, score, label, testId }: { tier: Tier; score?: number; label: string; testId: string }) {
  const st = BADGE_STYLE[tier];
  return (
    <span
      data-testid={testId}
      className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border font-semibold leading-none h-8 px-2.5 text-[13px]"
      style={{ color: st.color, background: st.background, borderColor: st.borderColor }}
    >
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4" aria-hidden="true">
        {BADGE_ICONS[tier]}
      </svg>
      <span>{label}</span>
      {/* QA-020: opacity-95 dihapus — kontras score #15803D/#B45309 4.62/4.67:1 vs 4.5 diperlukan saat opacity. Tanpa opacity: 4.84/4.91:1. */}
      {typeof score === "number" && <span className="font-mono tabular-nums">· {score}</span>}
    </span>
  );
}

function PreviewCard() {
  const { lang, t } = useLang();
  const reducedMotion = useReducedMotion();
  const [stage, setStage] = useState<DemoStage>(0);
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
      setStage(4);
      setTyped(t("l2.heroQuery"));
      return () => { cancelled = true; };
    }

    // Reference timeline: typing starts at 0; stage flips at [900,1500,2100,3000]
    // (badge resolves per row, scan-wipe on the flagged row at stage 3, stamp at 4).
    // Stage 0 keeps the spec'd fully-composed initial frame; the sequence only
    // clears the query and re-derives it, then resolves rows into skeletons
    // and back — never showing a skeleton on the first paint.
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
    type();
    STAGE_MS.forEach((ms, idx) => schedule(() => setStage(idx + 1 as DemoStage), ms));

    return () => {
      cancelled = true;
      timers.current.forEach(clearTimeout);
      timers.current = [];
    };
    // t() is stable per language; a language switch restarts the sequence
    // cleanly (old chain cancelled, new one scheduled).
  }, [reducedMotion, t]);

  const done = stage >= 4;
  const fullQuery = t("l2.heroQuery");

  // Per-row reveal while the demo runs: rows dim + rise before their stage,
  // badge swaps to a pulsing skeleton until its stage resolves it, then the
  // badge springs in (scale .6 -> 1). Stage 0 and done: resting state —
  // the initial frame equals the finished frame (spec §4).
  const rowStyle = (i: number): React.CSSProperties => {
    if (reducedMotion || stage === 0 || done) return {};
    const shown = stage > i;
    return {
      opacity: shown ? 1 : 0.35,
      transform: shown ? "none" : "translateY(6px)",
      transition: "opacity 500ms cubic-bezier(0.22,1,0.36,1), transform 500ms cubic-bezier(0.22,1,0.36,1)",
    };
  };
  const badgeStyle = (i: number): React.CSSProperties => {
    if (reducedMotion || stage === 0) return {};
    const shown = stage > i;
    if (!shown) return { display: "none" };
    // spring-in: scale 0.6 -> 1 (reference spring stiffness 380 / damping 18
    // ≈ 450ms with slight overshoot — cubic-bezier approximation).
    return { transform: "scale(1)", transition: "transform 450ms cubic-bezier(0.34,1.56,0.64,1)" };
  };

  // Stamp: spring-in at stage 4 — scale 1.4 -> 1, rotate -14 -> -6,
  // translateZ(60px). Resting rotate stays -6° at every stage.
  const stampStyle: React.CSSProperties =
    reducedMotion || stage === 0
      ? { transform: "rotate(-6deg) translateZ(60px)" }
      : done
        ? {
            transform: "rotate(-6deg) translateZ(60px) scale(1)",
            transition: "transform 500ms cubic-bezier(0.34,1.45,0.64,1), opacity 300ms ease-out",
          }
        : { opacity: 0, transform: "rotate(-14deg) translateZ(60px) scale(1.4)" };

  // initialState shows the full query; the demo retypes it live.
  const queryText = reducedMotion || stage === 0 ? fullQuery : typed;
  const statusText = done ? "3 / 3" : t("l2.heroScanning");

  // Reference DOM (hero instrument card): card frame on the tilted board,
  // search bar with a teal ml-auto caret, rows floating at translateZ(30px),
  // stamp solid red rotate(-6deg) attached to the card (follows the tilt).
  const badgeIds = ["hero-badge-p2", "hero-badge-p4", "hero-badge-p3"] as const;
  return (
    <TiltBoard
      testId="hero-instrument-card"
      className="rounded-lg border border-[#D3D0C7] bg-white p-4 shadow-[0_2px_8px_rgba(26,26,26,0.06)] sm:p-6"
    >
      <div
        data-hero-stamp=""
        data-testid="hero-caught-stamp"
        aria-hidden="true"
        className="absolute -right-2 -top-4 rounded-lg border-2 border-[#B91C1C] bg-[#FAFAF8] px-3 py-1.5 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#B91C1C] sm:-right-5"
        style={stampStyle}
      >
        {t("l2.stamp")}
      </div>
      <div className="flex items-center justify-between border-b border-[#E5E3DC] pb-3 font-mono text-[11px] uppercase tracking-[0.14em] text-[#4A4D4A]">
        <span>situdex / search</span>
        <span className="flex items-center gap-1.5">
          <span className={`h-2 w-2 rounded-full ${done ? "bg-[#15803D]" : "animate-pulse bg-[#B45309]"}`} />
          {statusText}
        </span>
      </div>
      <div className="mt-4 flex h-12 items-center gap-3 rounded-lg border border-[#1A1A1A] px-3.5">
        <Icon name="search" size={16} className="h-4 w-4 text-[#1A1A1A]" />
        <span className="truncate text-[15px] text-[#1A1A1A]">{queryText}</span>
        <span aria-hidden="true" className="ml-auto h-5 w-px animate-pulse bg-[#0F766E]" />
      </div>
      <ul className="mt-3 space-y-2.5" style={{ transform: "translateZ(30px)" }}>
        {HERO_PREVIEW.map((p, i) => {
          const retracted = p.tier === "retracted";
          const shown = stage > i;
          const skeletonActive = !reducedMotion && stage > 0 && !done && !shown;
          // Row hover: border darker + soft shadow, NO translate/scale (task §8).
          const hoverCls = retracted
            ? "hover:border-[#E3A9A9] hover:shadow-[0_6px_16px_rgba(185,28,28,0.10)]"
            : "hover:border-[#D3D0C7] hover:shadow-[0_6px_16px_rgba(26,26,26,0.10)]";
          return (
            <li
              key={p.id}
              data-hero-card=""
              style={rowStyle(i)}
              className={`relative overflow-hidden rounded-lg border p-3.5 transition-colors duration-500 ${
                retracted ? "border-[#B91C1C] bg-[#FEF2F2]" : "border-[#E5E3DC] bg-[#FAFAF8]"
              } ${hoverCls}`}
            >
              {/* Scan-wipe: teal #0F766E/10 band sweeps the flagged row at stage 3. */}
              {retracted && stage === 3 && !reducedMotion && (
                <span
                  aria-hidden="true"
                  data-hero-scan=""
                  className="absolute inset-y-0 left-0 w-1/3 bg-[#0F766E]/10"
                  style={{
                    transform: "translateX(320%)",
                    transition: "transform 900ms cubic-bezier(0.42,0,0.58,1)",
                  }}
                />
              )}
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="line-clamp-2 font-serif text-[15px] leading-snug text-[#1A1A1A] sm:text-[16px]">{p.title}</p>
                  <p className="mt-1 truncate font-mono text-[11px] text-[#4A4D4A]">{p.year} · {p.venue}</p>
                </div>
                {/* Badge until its stage resolves it, skeleton until then. */}
                {skeletonActive ? (
                  <span data-hero-skeleton="" aria-hidden="true" className="h-8 w-20 shrink-0 animate-pulse rounded-lg bg-[#EBE9E1]" />
                ) : (
                  <div style={badgeStyle(i)}>
                    <HeroBadge tier={p.tier} score={p.score} label={TIER_LABEL[p.tier][lang === "ms" ? "bm" : "en"]} testId={badgeIds[i]} />
                  </div>
                )}
              </div>
              {retracted && p.alert && (done || reducedMotion) && (
                <p data-hero-note="" className="mt-2 text-[13px] font-medium leading-snug text-[#7F1D1D]">{p.alert[lang === "ms" ? "bm" : "en"]}</p>
              )}
            </li>
          );
        })}
      </ul>
    </TiltBoard>
  );
}

// Hero parallax (reference components__landing__Hero.jsx):
// useScroll(target=hero, offset ["start start","end start"]) →
//   textY [0,1]→[0,+60] (left column sinks), cardY [0,1]→[0,-90] (panel rises).
// Implemented 0-dep: one rAF loop maps scroll to translateY on the two
// grid-column wrappers — OUTSIDE TiltBoard's perspective/preserve-3d chain,
// so the tilt matrix3d is untouched. Transform-only (no layout shift);
// pointer events pass through; prefers-reduced-motion: disabled.
const PARALLAX_TEXT_PX = 60;
const PARALLAX_CARD_PX = -90;

function useHeroParallax(sectionRef: RefObject<HTMLElement | null>) {
  const reducedMotion = useReducedMotion();

  useEffect(() => {
    const section = sectionRef.current;
    if (!section) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const textCol = section.querySelector<HTMLElement>("[data-hero-parallax='text']");
    const cardCol = section.querySelector<HTMLElement>("[data-hero-parallax='card']");
    if (!textCol || !cardCol) return;

    let raf = 0;
    let lastT = -1;
    let lastC = -1;
    const tick = () => {
      // progress 0 at "start start" (section top = viewport top),
      // 1 at "end start" (section bottom = viewport top) — linear, clamped.
      const r = section.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, -r.top / r.height));
      const t = Math.round(p * PARALLAX_TEXT_PX * 100) / 100;
      const c = Math.round(p * PARALLAX_CARD_PX * 100) / 100;
      if (t !== lastT) {
        textCol.style.transform = t === 0 ? "" : `translateY(${t}px)`;
        lastT = t;
      }
      if (c !== lastC) {
        cardCol.style.transform = c === 0 ? "" : `translateY(${c}px)`;
        lastC = c;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [sectionRef, reducedMotion]);
}

export function Hero() {
  const { t } = useLang();
  const sectionRef = useRef<HTMLElement>(null);
  useHeroParallax(sectionRef);
  const metrics: [string, string][] = [
    ["4", t("l2.metric1")],
    ["0–100", t("l2.metric2")],
    ["<1s", t("l2.metric3")],
  ];
  return (
    <section id="top" ref={sectionRef} className="paper-grain relative overflow-hidden pb-16 pt-28 sm:pt-32 lg:pb-24 lg:pt-36">
      <div className="mx-auto grid max-w-[1320px] items-start gap-12 px-4 sm:px-6 lg:grid-cols-2 lg:gap-16 lg:px-8">
        <div data-hero-parallax="text" className="min-w-0">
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
            <a href="#demo" onClick={(e) => { e.preventDefault(); scrollToId("demo"); }} className="inline-flex h-11 items-center justify-center gap-2 rounded-lg border border-ink2 px-5 text-sm font-semibold text-ink2 transition-colors hover:bg-white">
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
        <div data-hero-parallax="card" className="lg:pl-4 will-change-transform">
          <PreviewCard />
        </div>
      </div>
    </section>
  );
}
