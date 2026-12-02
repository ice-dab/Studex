"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useLang } from "@/i18n";

/**
 * Persistent auth shell (design.md §6, §7, §10 Rev2).
 * Route group (auth): this layout stays mounted across /login <-> /signup,
 * so the brand column is NEVER unmounted during the curtain transition.
 * Rev2: login = form LEFT / brand RIGHT; signup = brand LEFT / form RIGHT.
 */
type Phase = null | "to-signup" | "to-login";

export function AuthShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { t } = useLang();
  const brandRef = useRef<HTMLElement | null>(null);
  const cardRef = useRef<HTMLDivElement | null>(null);
  const newFormRef = useRef<HTMLDivElement | null>(null);

  const prevPathRef = useRef<string | null>(null);
  const prevChildrenRef = useRef<React.ReactNode>(children);
  const [phase, setPhase] = useState<Phase>(null);

  const isSignIn = pathname === "/login";
  // The form being LEFT is the OLD form while a sweep is running.
  const oldChildren = phase ? prevChildrenRef.current : null;

  useEffect(() => {
    const prev = prevPathRef.current;
    if (!prev) {
      prevPathRef.current = pathname;
      prevChildrenRef.current = children;
      return;
    }
    if (prev === pathname) return;
    prevChildrenRef.current = children; // park the form we are LEAVING
    prevPathRef.current = pathname;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const mobile = !window.matchMedia("(min-width: 761px)").matches;
    prevPathRef.current = pathname;
    // Reduced motion and mobile get a plain CSS crossfade; no curtain (§10.4).
    if (reduced || mobile) return;
    // JS animation unavailable -> plain route change, no animation (§10.4).
    if (typeof (document.documentElement as any).animate !== "function") return;

    const dir: Phase = pathname === "/signup" ? "to-signup" : "to-login";
    setPhase(dir);
  }, [pathname]);

  useEffect(() => {
    if (!phase) return;
    const brand = brandRef.current;
    const card = cardRef.current;
    const newForm = newFormRef.current;
    if (!brand) {
      setPhase(null);
      return;
    }

    const toSignup = phase === "to-signup";
    // §10.1 login->signup: brand (right half) pulls +32px right, sweeps LEFT
    //   across the screen to cover the left half: x [0, 32, -100%].
    // §10.2 signup->login: brand (left half) pulls -32px left, sweeps RIGHT:
    //   x [0, -32, +100%]. Times [0, 0.23, 1]; pull ease-out 0-220ms,
    //   sweep cubic-bezier(0.76,0,0.24,1) 220-870ms. Only transform+opacity.
    const anim = brand.animate(
      [
        { transform: "translateX(0px)" },
        { transform: `translateX(${toSignup ? 32 : -32}px)`, offset: 0.23, easing: "cubic-bezier(0.76, 0, 0.24, 1)" },
        { transform: `translateX(${toSignup ? "-100%" : "100%"})` },
      ],
      { duration: 870, fill: "forwards", easing: "ease-out" }
    );

    // Card tilt interpolates -4deg <-> +4deg across the sweep (§10.1 settle).
    card?.animate(
      [
        { transform: `rotate(${toSignup ? -4 : 4}deg)` },
        { transform: `rotate(${toSignup ? 4 : -4}deg)` },
      ],
      { duration: 870, fill: "forwards" }
    );

    // Reveal: the new form fades in + rises 16px, 300ms, starting as the
    // column passes the screen center (~450ms into the sweep).
    newForm?.animate(
      [
        { opacity: 0, transform: "translateY(16px)" },
        { opacity: 1, transform: "translateY(0px)" },
      ],
      { duration: 300, delay: 450, fill: "backwards", easing: "ease-out" }
    );

    const finish = () => {
      anim.cancel(); // drop fill, brand returns to its grid cell
      setPhase(null);
    };
    anim.onfinish = finish;
    anim.oncancel = finish;
    return () => {
      anim.onfinish = null;
      anim.oncancel = null;
      anim.cancel();
    };
  }, [phase]);

  // During a sweep the form region is inert (§10.4): aria-busy + pointer-events.
  const busy = phase !== null;

  return (
    <div
      className={`ax-shell ${isSignIn ? "ax-login" : "ax-signup"} ${busy ? "ax-sweeping" : ""}`}
      data-phase={phase ?? undefined}
    >
      <aside className="ax-brand" ref={brandRef} aria-label="Studex">
        <div className="ax-brand-top">
          <a className="ax-wordmark" href="/">
            Studex<span className="ax-dot">.</span>
          </a>
          <p className="ax-brand-eyebrow">{t("auth.brandEyebrow")}</p>
        </div>

        <div className="ax-stage" aria-hidden="true">
          {/*
            §7 orbit fix: ellipses rotated INSIDE the SVG via transform on <g>,
            overflow:visible + viewBox >= 2x longest radius, dot lives in the
            same rotating group as its ellipse so it can never leave the orbit.
          */}
          <svg
            className="ax-orbits"
            viewBox="-230 -230 460 460"
            fill="none"
            aria-hidden="true"
            style={{ overflow: "visible" }}
          >
            <g className="ax-orbit-spin">
              <g className="ax-orbit-tilt">
                <ellipse cx="0" cy="0" rx="200" ry="78" stroke="var(--green)" strokeWidth="1" />
                <circle className="ax-orbit-dot" cx="200" cy="0" r="4" fill="var(--green)" />
              </g>
              <g className="ax-orbit-tilt-b">
                <ellipse cx="0" cy="0" rx="184" ry="64" stroke="var(--green)" strokeWidth="1" />
              </g>
            </g>
          </svg>
          <div className={`ax-card ${isSignIn ? "ax-card-login" : "ax-card-signup"}`} ref={cardRef}>
            <p className="ax-card-eyebrow">{t("auth.brandNote")}</p>
            <p className="ax-card-line">{t("auth.cardLine")}</p>
            <div className="ax-card-rules">
              <p>DOI 10.0000/studex.0001</p>
              <p>{t("auth.cardRule2")}</p>
              <p>&nbsp;</p>
              <p>&nbsp;</p>
            </div>
          </div>
        </div>

        <p className="ax-brand-footer">{t("auth.brandFooter")}</p>
      </aside>

      {/* New form: its grid cell follows the NEW route (left on login, right on signup). */}
      <div
        className={`ax-form-col ${busy ? "ax-form-new" : ""}`}
        ref={newFormRef}
        aria-busy={busy || undefined}
      >
        {children}
      </div>

      {/* Old form: absolutely positioned in its OLD half, covered by the sweep,
          unmounted when the transition ends. */}
      {oldChildren !== null && (
        <div className={`ax-form-old ax-form-old-${isSignIn ? "right" : "left"}`} aria-busy="true" aria-hidden="true">
          {oldChildren}
        </div>
      )}
    </div>
  );
}
