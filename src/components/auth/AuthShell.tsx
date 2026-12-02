"use client";

import { usePathname } from "next/navigation";
import { useLang } from "@/i18n";

/**
 * Persistent auth shell (design.md §6, §7, §10).
 * Route group (auth): this layout stays mounted across /login <-> /signup,
 * so the brand column animates across sides while the form crossfades.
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
          <svg className="ax-orbits" viewBox="0 0 460 460" fill="none" aria-hidden="true">
            <ellipse className="ax-orbit ax-orbit-a" cx="230" cy="230" rx="210" ry="80" stroke="var(--green)" strokeWidth="1" />
            <ellipse className="ax-orbit ax-orbit-b" cx="230" cy="230" rx="200" ry="70" stroke="var(--green)" strokeWidth="1" />
            <circle className="ax-orbit-dot" cx="440" cy="230" r="4" fill="var(--green)" />
          </svg>
          <div className="ax-card">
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
