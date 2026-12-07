"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import { motion, useInView, useAnimationFrame, useMotionValue, useMotionValueEvent, type MotionValue } from "framer-motion";
import { useLang } from "@/i18n";
import { HERO_PREVIEW } from "./data";
import { TIER_LABEL, type Tier } from "./data";
import { scrollToId, Icon } from "./bits";
import { TiltBoard } from "./motion/TiltBoard";
import { useReducedMotion } from "./motion/useReducedMotion";
import { HERO_TIMING, LINE_REVEAL, BOARD, EASE_OUT_EXPO } from "./motion";

// Hero entrance (RUN_ID=hero-20261207-owl):
// 0ms hidden → 150ms pill → 250/400/550ms headline lines (mask reveal y:110%→0)
// → 750ms paragraph → 900ms buttons → 1050ms stats; board from 350ms
// (fade+rise+scale .98→1). When the LAST headline line finishes (~1250ms,
// ≈1300ms per spec) heroReady flips true — only then the board's internal
// step engine may start (plus useInView 0.5 once). prefers-reduced-motion:
// every entrance resolves instantly to the final state — no movement.

/* ---------- Hero instrument badge (markup/styles unchanged) ---------- */
const BADGE_ICONS: Record<Tier, React.ReactNode> = {
  credible: (<><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" /><path d="m9 12 2 2 4-4" /></>),
  check: (<><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" /><path d="M12 9v4" /><path d="M12 17h.01" /></>),
  retracted: (<><path d="M12 16h.01" /><path d="M12 8v4" /><path d="M15.312 2a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586l-4.688-4.688A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2z" /></>),
  predatory: (<><path d="M12 16h.01" /><path d="M12 8v4" /><path d="M15.312 2a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586l-4.688-4.688A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2z" /></>),
};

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

/* ---------- Board step engine (spec §3) ----------
 * One active step auto-advancing every BOARD.stepDuration (3.5s). Driven by a
 * single rAF loop (useAnimationFrame) that accumulates elapsed time ONLY
 * while running — no raw setInterval. Pause (hover/focus/scroll-out) and
 * resume keep elapsed state; jump(i) restarts the clicked step from 0.
 * Progress is a MotionValue (0..1) consumed by children as scaleX only.
 */
function useBoardSteps(stepCount: number, started: boolean, paused: boolean) {
  const reducedMotion = useReducedMotion();
  const [active, setActive] = useState(0);
  const progress = useMotionValue(0);
  const elapsed = useRef(0);
  const activeRef = useRef(0);
  const last = useRef<number | null>(null);

  useAnimationFrame((t) => {
    if (!started || reducedMotion) return;
    if (paused) { last.current = null; return; }
    if (last.current == null) { last.current = t; return; }
    const dt = t - last.current;
    last.current = t;
    elapsed.current += dt;
    const D = BOARD.stepDuration;
    if (elapsed.current >= D) {
      elapsed.current = 0;
      const next = (activeRef.current + 1) % stepCount;
      activeRef.current = next;
      setActive(next);
      progress.set(0);
    } else {
      progress.set(elapsed.current / D);
    }
  });

  const jump = (i: number) => {
    activeRef.current = i;
    setActive(i);
    elapsed.current = 0;
    progress.set(0);
  };

  return { active, progress, jump };
}

/* ---------- PreviewCard: progress board "SITUDEX / SEARCH" ---------- */
const STEP_LABELS = ["search", "verify", "grade", "report"] as const;

function PreviewCard({ heroReady }: { heroReady: boolean }) {
  const { lang, t } = useLang();
  const reducedMotion = useReducedMotion();
  const boardRef = useRef<HTMLDivElement>(null);
  const inView = useInView(boardRef, { amount: 0.5, once: true });

  // Hover/focus = pause, leave/blur = resume (spec §3c). Touch devices have
  // no hover: auto-advance keeps running; taps go through the segment buttons.
  const [hoverPaused, setHoverPaused] = useState(false);
  const [focusPaused, setFocusPaused] = useState(false);
  const started = heroReady && inView && !reducedMotion;
  const paused = hoverPaused || focusPaused;

  const state = useBoardSteps(STEP_LABELS.length, started, paused);

  // Query typing during step 0: character count subscribed to the same
  // progress MotionValue — no second timer, one rAF drives everything.
  const fullQuery = t("l2.heroQuery");
  const [typedCount, setTypedCount] = useState(0);
  useMotionValueEvent(state.progress, "change", (p) => {
    if (state.active === 0) setTypedCount(Math.floor(Math.min(1, p) * fullQuery.length));
  });
  const queryText = !started || state.active > 0 ? fullQuery : fullQuery.slice(0, typedCount);
  const stepStatus = reducedMotion || state.active === STEP_LABELS.length - 1 ? "3 / 3" : t("l2.heroScanning");

  const badgeIds = ["hero-badge-p2", "hero-badge-p4", "hero-badge-p3"] as const;
  return (
    <div
      ref={boardRef}
      onPointerEnter={() => setHoverPaused(true)}
      onPointerLeave={() => setHoverPaused(false)}
      onFocus={() => setFocusPaused(true)}
      onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setFocusPaused(false); }}
    >
      <TiltBoard
        testId="hero-instrument-card"
        className="rounded-lg border border-[#D3D0C7] bg-white p-4 shadow-[0_2px_8px_rgba(26,26,26,0.06)] sm:p-6"
      >
        <div
          data-hero-stamp=""
          data-testid="hero-caught-stamp"
          aria-hidden="true"
          className="absolute -right-2 -top-4 rounded-lg border-2 border-[#B91C1C] bg-[#FAFAF8] px-3 py-1.5 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#B91C1C] sm:-right-5"
          style={{ transform: "rotate(-6deg) translateZ(60px)" }}
        >
          {t("l2.stamp")}
        </div>
        <div className="flex items-center justify-between border-b border-[#E5E3DC] pb-3 font-mono text-[11px] uppercase tracking-[0.14em] text-[#4A4D4A]">
          <span>situdex / search</span>
          <span className="flex items-center gap-1.5">
            <span className={`h-2 w-2 rounded-full ${state.active === STEP_LABELS.length - 1 ? "bg-[#15803D]" : "animate-pulse bg-[#B45309]"}`} />
            {stepStatus}
          </span>
        </div>
        {/* Segmented progress (spec §3b/§3c): stories-style under the board
            header. Real <button>s — focusable, Enter/Space. role=progressbar
            with aria-valuenow on the active segment. A shared-layout dot
            springs to the active segment (transform-based, no left/top). */}
        <div className="mt-3 flex items-center gap-1.5" role="group" aria-label="Search steps">
          {STEP_LABELS.map((s, i) => {
            const before = i < state.active;
            const isNow = i === state.active;
            return (
              <button
                key={s}
                type="button"
                onClick={() => state.jump(i)}
                aria-label={`${s} step${isNow ? " (active)" : ""}`}
                className="group relative flex h-6 min-w-[44px] flex-1 cursor-pointer items-center"
              >
                {isNow && (
                  <motion.span
                    layoutId="hero-step-dot"
                    className="absolute -top-1 left-0 h-2 w-2 rounded-full bg-[#0F766E]"
                    transition={BOARD.dotSpring}
                    aria-hidden="true"
                  />
                )}
                <span
                  role="progressbar"
                  aria-valuenow={isNow ? Math.round(state.progress.get() * 100) : before ? 100 : 0}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-label={`${s} progress`}
                  className={`relative block h-1 w-full overflow-hidden rounded-full ${before ? "bg-[#0F766E]" : "bg-[#E5E3DC]"}`}
                >
                  {isNow && (
                    <motion.span
                      className="absolute inset-0 origin-left rounded-full bg-[#0F766E]"
                      style={{ scaleX: state.progress }}
                      aria-hidden="true"
                    />
                  )}
                </span>
              </button>
            );
          })}
        </div>
        <div className="mt-4 flex h-12 items-center gap-3 rounded-lg border border-[#1A1A1A] px-3.5">
          <Icon name="search" size={16} className="h-4 w-4 text-[#1A1A1A]" />
          <span className="truncate text-[15px] text-[#1A1A1A]">{queryText}</span>
          <span aria-hidden="true" className="ml-auto h-5 w-px animate-pulse bg-[#0F766E]" />
        </div>
        <ul className="mt-3 space-y-2.5" style={{ transform: "translateZ(30px)" }}>
          {HERO_PREVIEW.map((p, i) => {
            const retracted = p.tier === "retracted";
            // Badges resolve once the engine reaches the grade step (step 2)
            // and its sweep covers this row; step 0/1 show skeletons.
            const resolved = reducedMotion || state.active >= 2;
            const hoverCls = retracted
              ? "hover:border-[#E3A9A9] hover:shadow-[0_6px_16px_rgba(185,28,28,0.10)]"
              : "hover:border-[#D3D0C7] hover:shadow-[0_6px_16px_rgba(26,26,26,0.10)]";
            return (
              <li
                key={p.id}
                data-hero-card=""
                className={`relative overflow-hidden rounded-lg border p-3.5 transition-colors duration-500 ${
                  retracted ? "border-[#B91C1C] bg-[#FEF2F2]" : "border-[#E5E3DC] bg-[#FAFAF8]"
                } ${hoverCls}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="line-clamp-2 font-serif text-[15px] leading-snug text-[#1A1A1A] sm:text-[16px]">{p.title}</p>
                    <p className="mt-1 truncate font-mono text-[11px] text-[#4A4D4A]">{p.year} · {p.venue}</p>
                  </div>
                  {resolved ? (
                    <HeroBadge tier={p.tier} score={p.score} label={TIER_LABEL[p.tier][lang === "ms" ? "bm" : "en"]} testId={badgeIds[i]} />
                  ) : (
                    <span data-hero-skeleton="" aria-hidden="true" className="h-8 w-20 shrink-0 animate-pulse rounded-lg bg-[#EBE9E1]" />
                  )}
                </div>
                {retracted && p.alert && resolved && (
                  <p data-hero-note="" className="mt-2 text-[13px] font-medium leading-snug text-[#7F1D1D]">{p.alert[lang === "ms" ? "bm" : "en"]}</p>
                )}
              </li>
            );
          })}
        </ul>
      </TiltBoard>
    </div>
  );
}

/* ---------- Hero parallax (behavior kept; transform-only rAF) ---------- */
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

/* ---------- Headline line mask reveal (spec §2) ----------
 * Per-line overflow-hidden mask; y: 110% -> 0, ~700ms,
 * cubic-bezier(0.22,1,0.36,1), 150ms stagger. Block spans keep mobile safe.
 * paddingBottom + equal negative marginBottom = descender room with net-zero
 * layout impact (CLS 0).
 */
function MaskedLine({ text, delay, italic = false, onDone }: { text: string; delay: number; italic?: boolean; onDone?: () => void }) {
  const reducedMotion = useReducedMotion();
  return (
    <span className="block overflow-hidden" style={{ paddingBottom: LINE_REVEAL.maskPaddingBottom, marginBottom: `calc(-1 * ${LINE_REVEAL.maskPaddingBottom})` }}>
      <motion.span
        className={`block ${italic ? "italic text-tier-green" : ""}`}
        initial={{ y: LINE_REVEAL.yFrom }}
        animate={{ y: "0%" }}
        transition={reducedMotion ? { duration: 0 } : { duration: LINE_REVEAL.duration / 1000, ease: EASE_OUT_EXPO, delay: delay / 1000 }}
        onAnimationComplete={onDone}
      >
        {text}
      </motion.span>
    </span>
  );
}

const fadeUp = (delay: number, reduced: boolean) => ({
  initial: { opacity: 0, y: 14 },
  animate: { opacity: 1, y: 0 },
  transition: reduced ? { duration: 0 } : { duration: HERO_TIMING.fadeDuration / 1000, ease: EASE_OUT_EXPO, delay: delay / 1000 },
});

export function Hero() {
  const { t } = useLang();
  const reducedMotion = useReducedMotion();
  const sectionRef = useRef<HTMLElement>(null);
  useHeroParallax(sectionRef);

  // heroReady gate: the LAST headline line reports completion via
  // onAnimationComplete (~1250ms ≈ spec's 1300ms) — only then the board's
  // internal step engine may start. Reduced motion: ready immediately.
  const [heroReady, setHeroReady] = useState(false);

  const metrics: [string, string][] = [
    ["4", t("l2.metric1")],
    ["0–100", t("l2.metric2")],
    ["<1s", t("l2.metric3")],
  ];

  return (
    <section id="top" ref={sectionRef} className="paper-grain relative overflow-hidden pb-16 pt-28 sm:pt-32 lg:pb-24 lg:pt-36">
      <div className="mx-auto grid max-w-[1320px] items-start gap-12 px-4 sm:px-6 lg:grid-cols-2 lg:gap-16 lg:px-8">
        <div data-hero-parallax="text" className="min-w-0">
          <motion.div {...fadeUp(HERO_TIMING.pill, reducedMotion)} className="mb-7">
            <p className="inline-flex items-center gap-2 rounded-lg border border-line2 bg-white px-3 py-1.5 font-mono text-xs uppercase tracking-[0.14em] text-inksoft">
              <span className="h-1.5 w-1.5 rounded-full bg-accent" />
              {t("l2.eyebrow")}
            </p>
          </motion.div>
          <h1 className="font-serif text-[44px] font-normal leading-[1.02] tracking-[-0.015em] text-ink2 sm:text-[64px] sm:tracking-[-0.02em] lg:text-[84px] lg:tracking-[-0.025em] xl:text-[92px] xl:leading-[1.0] xl:tracking-[-0.03em]">
            {(["l2.h1l1", "l2.h1l2", "l2.h1l3"] as const).map((k, i) => (
              <MaskedLine
                key={k}
                text={t(k)}
                delay={HERO_TIMING.headlineStagger[i]}
                italic={i === 2}
                onDone={i === 2 ? () => setHeroReady(true) : undefined}
              />
            ))}
          </h1>
          <motion.p {...fadeUp(HERO_TIMING.paragraph, reducedMotion)} className="mt-6 max-w-[480px] text-base leading-relaxed text-inksoft">
            {t("l2.heroSub")}
          </motion.p>
          <motion.div {...fadeUp(HERO_TIMING.buttons, reducedMotion)} className="mt-8 flex flex-col gap-3 sm:flex-row">
            <a href="/login" className="inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-accent px-5 text-sm font-semibold text-white transition-colors hover:bg-accent-hover">
              {t("l2.openStudex")} <Icon name="arrowUpRight" size={14} />
            </a>
            <a href="#demo" onClick={(e) => { e.preventDefault(); scrollToId("demo"); }} className="inline-flex h-11 items-center justify-center gap-2 rounded-lg border border-ink2 px-5 text-sm font-semibold text-ink2 transition-colors hover:bg-white">
              {t("l2.tryDemo")} <Icon name="arrowDown" size={14} />
            </a>
          </motion.div>
          <motion.dl {...fadeUp(HERO_TIMING.stats, reducedMotion)} className="mt-10 grid grid-cols-3 border-t border-line2 pt-5">
            {metrics.map(([v, label], i) => (
              <div key={label} className={i > 0 ? "pl-5" : ""}>
                <dt className="font-mono text-2xl font-semibold leading-8 text-ink2">{v}</dt>
                <dd className="mt-1 text-xs text-inksoft">{label}</dd>
              </div>
            ))}
          </motion.dl>
        </div>
        <div data-hero-parallax="card" className="min-w-0 lg:pl-4 will-change-transform">
          <motion.div
            initial={{ opacity: 0, y: HERO_TIMING.boardRise, scale: HERO_TIMING.boardScaleFrom }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={reducedMotion ? { duration: 0 } : { duration: HERO_TIMING.boardDuration / 1000, ease: EASE_OUT_EXPO, delay: HERO_TIMING.board / 1000 }}
          >
            <PreviewCard heroReady={heroReady} />
          </motion.div>
        </div>
      </div>
    </section>
  );
}
