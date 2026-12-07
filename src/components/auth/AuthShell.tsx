"use client";

import { usePathname } from "next/navigation";
import { flushSync } from "react-dom";
import { useCallback, useEffect, useRef, useState } from "react";
import { useLang } from "@/i18n";
import { AuthPanel, type AuthMode } from "@/components/AuthPanel";

/**
 * Persistent auth shell. ONE timeline (~700ms) owned here; the brand column
 * never unmounts and only moves via transform. A single form wrapper holds
 * <AuthPanel key={mode}>.
 *   0-150    old form fades out + 8px; brand anticipates 80px toward the screen edge
 *   150-550  brand sweeps across (cubic-bezier(0.76,0,0.24,1))
 *   350      form content + form side swap (opacity 0, behind the curtain)
 *   450-700  new form fades in + rises 8px on the newly opened side
 *   550      brand lands in its mirrored grid cell (transform dropped in the same task)
 */
const modeOf = (p: string | null): AuthMode => (p === "/signup" ? "sign-up" : "sign-in");
const pathOf = (m: AuthMode) => (m === "sign-up" ? "/signup" : "/login");
const FIRST_ID: Record<AuthMode, string> = { "sign-in": "ax-login-id", "sign-up": "ax-signup-name" };
const EASE = "cubic-bezier(0.76, 0, 0.24, 1)";

export function AuthShell({ children }: { children?: React.ReactNode }) {
  void children; // pages render null; the form lives here so nothing remounts
  const pathname = usePathname();
  const { t } = useLang();
  const initial = modeOf(pathname);
  const [mode, setMode] = useState<AuthMode>(initial); // form content + form side
  const [side, setSide] = useState<AuthMode>(initial); // brand grid side
  const [locked, setLocked] = useState(false);

  const brandRef = useRef<HTMLElement | null>(null);
  const formRef = useRef<HTMLDivElement | null>(null);
  const targetRef = useRef<AuthMode>(initial);
  const runningRef = useRef(false);
  const timers = useRef<number[]>([]);
  const anims = useRef<Animation[]>([]);
  const pathModeRef = useRef<AuthMode>(initial);
  pathModeRef.current = modeOf(pathname);

  useEffect(
    () => () => {
      timers.current.forEach(clearTimeout);
      anims.current.forEach((a) => a.cancel());
    },
    []
  );

  const at = (ms: number, fn: () => void) => {
    timers.current.push(window.setTimeout(fn, ms));
  };

  const go = useCallback((to: AuthMode) => {
    if (runningRef.current || to === targetRef.current) return;
    runningRef.current = true;
    targetRef.current = to;
    setLocked(true);
    document.title = to === "sign-up" ? "Sign up — Situdex" : "Log in — Situdex";

    const brand = brandRef.current;
    const form = formRef.current;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const desktop = window.matchMedia("(min-width: 761px)").matches;
    const toSignup = to === "sign-up";

    const cancelAll = () => {
      anims.current.forEach((a) => a.cancel());
      anims.current = [];
    };
    const done = () => {
      timers.current = [];
      cancelAll();
      runningRef.current = false;
      setLocked(false);
      document.getElementById(FIRST_ID[to])?.focus({ preventScroll: true });
      // back/forward arrived mid-transition -> follow the URL
      if (pathModeRef.current !== targetRef.current) go(pathModeRef.current);
    };
    const fadeIn = (dur: number, dy: number) => {
      const a = form?.animate(
        [
          { opacity: 0, transform: `translateY(${dy}px)` },
          { opacity: 1, transform: "translateY(0)" },
        ],
        { duration: dur, easing: "ease-out", fill: "both" }
      );
      if (a) anims.current.push(a);
    };
    const fadeOut = (dur: number, dy: number) => {
      const a = form?.animate(
        [
          { opacity: 1, transform: "translateY(0)" },
          { opacity: 0, transform: `translateY(${dy}px)` },
        ],
        { duration: dur, easing: "ease-in", fill: "forwards" } // ease-in: stays visible until the curtain is about to cover it
      );
      if (a) anims.current.push(a);
    };
    const swapAll = () =>
      flushSync(() => {
        setMode(to);
        setSide(to);
      });

    if (!form || typeof form.animate !== "function") {
      swapAll();
      done();
      return;
    }
    // prefers-reduced-motion: no curtain, 150ms fade only
    if (reduced) {
      swapAll();
      fadeIn(150, 0);
      at(150, done);
      return;
    }
    // mobile (<=760px): brand is a compact header; simple fade/slide of the form
    if (!desktop || !brand) {
      fadeOut(120, 8);
      at(120, () => {
        swapAll();
        cancelAll();
        fadeIn(180, 8);
      });
      at(300, done);
      return;
    }

    fadeOut(150, 8);
    const sweep = brand.animate(
      [
        { transform: "translateX(0px)", easing: "ease-out" },
        { transform: `translateX(${toSignup ? 80 : -80}px)`, offset: 150 / 550, easing: EASE },
        { transform: `translateX(${toSignup ? "-100%" : "100%"})` },
      ],
      { duration: 550, fill: "forwards" }
    );
    anims.current.push(sweep);
    at(350, () => flushSync(() => setMode(to))); // behind the curtain; form holds opacity 0
    at(450, () => {
      form.getAnimations().forEach((a) => a.cancel());
      anims.current = anims.current.filter((a) => a === sweep);
      fadeIn(250, 8);
    });
    // brand lands in the mirrored cell; drop the transform in the same task (no paint between)
    at(550, () => {
      flushSync(() => setSide(to));
      sweep.cancel();
    });
    at(700, done);
  }, []);

  // URL -> mode (back/forward)
  useEffect(() => {
    if (pathModeRef.current !== targetRef.current) go(pathModeRef.current);
  }, [pathname, go]);

  const switchMode = (next: AuthMode) => {
    if (runningRef.current || next === targetRef.current) return;
    window.history.pushState(null, "", pathOf(next));
    go(next);
  };

  return (
    <div
      className={`ax-shell ${side === "sign-in" ? "ax-login" : "ax-signup"} ${locked ? "ax-sweeping" : ""}`}
      data-form={mode}
    >
      <aside className="ax-brand" ref={brandRef} aria-label="Situdex">
        <div className="ax-brand-top">
          <a className="ax-wordmark" href="/">
            <span className="ax-wordmark-link">Situd</span><span className="ax-wordmark-ex">ex</span>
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
          <div className="ax-card">
            <p className="ax-card-eyebrow">{t("auth.brandNote")}</p>
            <p className="ax-card-line">{t("auth.cardLine")}</p>
            <div className="ax-card-rules">
              <p>DOI 10.0000/situdex.0001</p>
              <p>{t("auth.cardRule2")}</p>
              <p>&nbsp;</p>
              <p>&nbsp;</p>
            </div>
          </div>
        </div>

        <p className="ax-brand-footer">{t("auth.brandFooter")}</p>
      </aside>

      <div className="ax-form-col" ref={formRef} aria-busy={locked || undefined}>
        <AuthPanel key={mode} mode={mode} locked={locked} onSwitch={switchMode} />
      </div>
    </div>
  );
}
