"use client";

import { usePathname } from "next/navigation";
import { useLang } from "@/i18n";

/**
 * Persistent auth shell (design.md §6, §7, §10).
 * Route group (auth): this layout stays mounted across /login <-> /signup.
 * Rev2: login = form LEFT / brand RIGHT; signup = brand LEFT / form RIGHT.
 * Divider sits on the brand edge facing the form (login: left, signup: right).
 */
export function AuthShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { t } = useLang();
  const isSignIn = pathname === "/login";

  return (
    <div className={`ax-shell ${isSignIn ? "ax-login" : "ax-signup"}`}>
      <aside className="ax-brand" aria-label="Studex">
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
            Longest radius = 230 (dot on ellipse-a at cx 230+200). viewBox 460.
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
          <div className={`ax-card ${isSignIn ? "ax-card-login" : "ax-card-signup"}`}>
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
      <div className="ax-form-col">{children}</div>
    </div>
  );
}
