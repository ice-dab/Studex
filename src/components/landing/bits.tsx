"use client";

import { useLang } from "@/i18n";
import { TIER_LABEL, type Tier } from "./data";

/* ---------- Icons (inline stroke, 24 viewBox, lucide-style) ---------- */
const PATHS: Record<string, React.ReactNode> = {
  search: (<><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></>),
  chevron: <path d="m6 9 6 6 6-6" />,
  up: <path d="m18 15-6-6-6 6" />,
  shield: (<><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" /><path d="m9 12 2 2 4-4" /></>),
  warn: (<><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" /><path d="M12 9v4" /><path d="M12 17h.01" /></>),
  alert: (<><circle cx="12" cy="12" r="10" /><path d="M12 8v4" /><path d="M12 16h.01" /></>),
  info: (<><circle cx="12" cy="12" r="10" /><path d="M12 16v-4" /><path d="M12 8h.01" /></>),
  file: (<><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /><path d="M14 2v5h5" /></>),
  arrowUpRight: (<><path d="M7 7h10v10" /><path d="M7 17 17 7" /></>),
  arrowDown: (<><path d="M12 5v14" /><path d="m19 12-7 7-7-7" /></>),
  x: <path d="M18 6 6 18M6 6l12 12" />,
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  book: (<><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" /><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" /></>),
  doc: (<><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /><path d="M14 2v5h5" /><path d="m9 13 2 2 4-4" /></>),
};

export function Icon({ name, size = 16, className = "" }: { name: keyof typeof PATHS | string; size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={className}>
      {PATHS[name]}
    </svg>
  );
}

/* ---------- Tier styling ---------- */
export const TIER_UI: Record<Tier, { pill: string; dot: string; solid?: string; bar: string; donut: string }> = {
  credible: { pill: "border-tier-greenline bg-tier-greenbg text-tier-green", dot: "bg-tier-green", bar: "bg-tier-green", donut: "#127A52" },
  check: { pill: "border-tier-amberline bg-tier-amberbg text-tier-amber", dot: "bg-tier-amber", bar: "bg-tier-amber", donut: "#B45309" },
  retracted: { pill: "border-tier-redline bg-tier-redbg text-tier-red", dot: "bg-tier-red", bar: "bg-tier-red", donut: "#B91C1C" },
  predatory: { pill: "border-tier-redline bg-tier-redbg text-tier-red", dot: "bg-tier-red", bar: "bg-tier-red", donut: "#B91C1C" },
};

export function TierBadge({ tier, score, solid = false, icon = true, lang, flagLabel }: { tier: Tier; score?: number; solid?: boolean; icon?: boolean; lang: "en" | "bm"; flagLabel?: string }) {
  const ui = TIER_UI[tier];
  const iconName = tier === "credible" ? "shield" : tier === "check" ? "warn" : "alert";
  const label = flagLabel ?? TIER_LABEL[tier][lang];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-xs font-medium ${solid ? "border-transparent bg-tier-red text-white" : ui.pill}`}>
      {icon && <Icon name={iconName} size={12} />}
      {label}
      {typeof score === "number" && <span aria-hidden="true">· {score}</span>}
    </span>
  );
}

/* ---------- Score donut ---------- */
export function ScoreDonut({ score, color, size = 96, stroke = 7, sub }: { score: number; color: string; size?: number; stroke?: number; sub?: string }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const filled = (score / 100) * c;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`Score ${score} of 100`} className="shrink-0">
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#E5E3DC" strokeWidth={stroke} />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={stroke} strokeLinecap="round" strokeDasharray={`${filled} ${c - filled}`} transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      <text x="50%" y="47%" dominantBaseline="middle" textAnchor="middle" className="fill-ink2 font-serif" style={{ fontSize: size * 0.3, fontWeight: 500 }}>{score}</text>
      {sub && <text x="50%" y="63%" dominantBaseline="middle" textAnchor="middle" className="fill-inksoft" style={{ fontSize: size * 0.1, fontFamily: "var(--font-jetbrains), monospace" }}>{sub}</text>}
    </svg>
  );
}

/* ---------- Signal bar ---------- */
export function Bar({ pct, color }: { pct: number; color: string }) {
  return (
    <div className="h-1 w-full rounded-full bg-line/70" role="presentation">
      <div className="h-full rounded-full" style={{ width: `${pct}%`, backgroundColor: color }} />
    </div>
  );
}

/* ---------- Logo ---------- */
// Reference (Primitives.tsx): rect 32 rx-8 fill #0F766E, document path
// stroke #FAFAF8 2.2, check stroke 2.4 — drawn on a 32 viewBox.
export function LogoMark({ size = 32, className = "" }: { size?: number; className?: string }) {
  // Situdex concept-2 symbol (buku terbuka + lensa) — teal #0E6F59, aksen #A3291F.
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 128 128"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <circle cx="64" cy="42" r="26" fill="none" stroke="#0E6F59" strokeWidth="7" />
      <line x1="64" y1="68" x2="64" y2="80" stroke="#0E6F59" strokeWidth="7" strokeLinecap="round" />
      <circle cx="55" cy="35" r="5.5" fill="#A3291F" />
      <path d="M62 74 C48 66 32 66 20 72 L20 108 C32 102 48 102 62 110 Z" fill="#0E6F59" />
      <path d="M66 74 C80 66 96 66 108 72 L108 108 C96 102 80 102 66 110 Z" fill="#0E6F59" />
    </svg>
  );
}

// Logo + wordmark lockup (reference Header/Footer).
export function Logo({ size = 32, dark = false }: { size?: number; dark?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark size={size} />
      <span className={`font-serif text-lg font-semibold ${dark ? "text-white" : "text-[#0E6F59]"}`}>
        Situd<span className={dark ? "" : "text-[#A3291F]"}>ex</span>
      </span>
    </span>
  );
}

/* ---------- Smooth scroll (reference scrollToId, native) ----------
 * Lenis branch kept for contract parity, but no lenis dependency exists here:
 * native scrollIntoView + CSS scroll-behavior/scroll-margin-top is visually
 * equivalent for this page (verified vs reference: fixed 64px header, 72px
 * offset). lenis would only earn its dep if we needed eased momentum scroll.
 * ponytail: swap the native call for lenis.scrollTo only if momentum scroll
 * becomes a requirement.
 */
export function scrollToId(id: string) {
  const el = document.getElementById(id);
  if (!el) return;
  const lenis = (window as unknown as { __lenis?: { scrollTo: (e: Element, o?: { offset?: number }) => void } }).__lenis;
  if (lenis) lenis.scrollTo(el, { offset: -72 });
  else el.scrollIntoView({ behavior: "smooth", block: "start" });
}

/* ---------- Eyebrow ---------- */
export function Eyebrow({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <p className={`font-mono text-xs uppercase tracking-[0.14em] text-inksoft ${className}`}>{children}</p>;
}

/* ---------- Lang toggle (reference segmented style) ---------- */
export function LangToggle2({ dark = false, onNavigate }: { dark?: boolean; onNavigate?: () => void }) {
  const { lang, setLang } = useLang();
  const opts: ("en" | "ms" | "bm" | string)[] = ["en", "bm"];
  return (
    <div role="group" aria-label="Language" className={`flex items-center rounded-full border ${dark ? "border-white/25" : "border-line2"} p-0.5`}>
      {opts.map((o) => (
        <button
          key={o}
          type="button"
          aria-pressed={lang === (o === "bm" ? "ms" : o)}
          onClick={() => { setLang(o === "bm" ? "ms" : "en"); onNavigate?.(); }}
          className={`flex h-8 min-w-[40px] items-center justify-center rounded-full px-2.5 font-mono text-xs font-medium uppercase transition-colors ${
            lang === (o === "bm" ? "ms" : o) ? (dark ? "bg-white text-ink2" : "bg-ink2 text-white") : dark ? "text-white/60 hover:text-white" : "text-inksoft hover:text-ink2"
          }`}
        >
          {o === "en" ? "EN" : "BM"}
        </button>
      ))}
    </div>
  );
}

/* ---------- Primary / secondary buttons ---------- */
export function BtnPrimary({ href, children, className = "", dark = false }: { href: string; children: React.ReactNode; className?: string; dark?: boolean }) {
  return (
    <a href={href} className={`inline-flex h-11 items-center justify-center gap-2 rounded-lg px-4 text-sm font-semibold transition-colors ${dark ? "bg-white text-accent hover:bg-white/90" : "bg-accent text-white hover:bg-accent-hover"} ${className}`}>
      {children}
      <Icon name="arrowUpRight" size={14} />
    </a>
  );
}

export function BtnOutline({ href, children, className = "", dark = false }: { href: string; children: React.ReactNode; className?: string; dark?: boolean }) {
  return (
    <a href={href} className={`inline-flex h-11 items-center justify-center gap-2 rounded-lg border px-4 text-sm font-semibold transition-colors ${dark ? "border-white/30 text-white hover:bg-white/10" : "border-ink2 text-ink2 hover:bg-white"}`}>
      {children}
    </a>
  );
}
