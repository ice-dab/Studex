"use client";

import { useEffect, useRef, useState } from "react";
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

type DemoStage = "idle" | "typing" | "verifying" | "done";

const STAGE_MS = { idle: 400, typing: 1500, verifying: 1100 } as const;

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
      {typeof score === "number" && <span className="font-mono tabular-nums opacity-95">· {score}</span>}
    </span>
  );
}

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
  // Stamp keeps its -6° rotation at every stage (reference resting state).
  const stampStyle: React.CSSProperties = (reducedMotion || stage === "idle" || done)
    ? {}
    : { opacity: 0, transform: "rotate(-6deg) scale(0.94)", transition: "opacity 300ms ease-out, transform 300ms ease-out" };

  // initialState shows the full query; the demo clears and retypes it once
  // the sequence starts (after page ready) — never on the first frame.
  const queryText = reducedMotion || stage === "idle" ? fullQuery : typed;
  const statusText = verifying
    ? lang === "ms" ? "Mengesahkan…" : "Verifying…"
    : done
      ? "3 / 3"
      : "1 / 3";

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
        style={{ transform: "rotate(-6deg)", ...stampStyle }}
      >
        {t("l2.stamp")}
      </div>
      <div className="flex items-center justify-between border-b border-[#E5E3DC] pb-3 font-mono text-[11px] uppercase tracking-[0.14em] text-[#4A4D4A]">
        <span>studex / search</span>
        <span className="flex items-center gap-1.5">
          <span className={`h-2 w-2 rounded-full ${done ? "bg-[#15803D]" : "bg-[#4A4D4A]/40"}`} />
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
          // Row hover: border darker + soft shadow, NO translate/scale (task §8).
          const hoverCls = retracted
            ? "hover:border-[#E3A9A9] hover:shadow-[0_6px_16px_rgba(185,28,28,0.10)]"
            : "hover:border-[#D3D0C7] hover:shadow-[0_6px_16px_rgba(26,26,26,0.10)]";
          return (
            <li
              key={p.id}
              data-hero-card=""
              style={cardStyle(i)}
              className={`relative overflow-hidden rounded-lg border p-3.5 transition-colors duration-500 ${
                retracted ? "border-[#B91C1C] bg-[#FEF2F2]" : "border-[#E5E3DC] bg-[#FAFAF8]"
              } ${hoverCls}`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="line-clamp-2 font-serif text-[15px] leading-snug text-[#1A1A1A] sm:text-base">{p.title}</p>
                  <p className="mt-1 truncate font-mono text-[11px] text-[#4A4D4A]">{p.year} · {p.venue}</p>
                </div>
                <div style={cardStyle(i)}>
                  <HeroBadge tier={p.tier} score={p.score} label={TIER_LABEL[p.tier][lang === "ms" ? "bm" : "en"]} testId={badgeIds[i]} />
                </div>
              </div>
              {retracted && p.alert && (
                <p className="mt-2 text-[13px] font-medium leading-snug text-[#7F1D1D]">{p.alert[lang === "ms" ? "bm" : "en"]}</p>
              )}
            </li>
          );
        })}
      </ul>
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
        <div className="lg:pl-4">
          <PreviewCard />
        </div>
      </div>
    </section>
  );
}
