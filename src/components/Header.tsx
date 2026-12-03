"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { isAppPath } from "@/components/v2/AppChrome";

export function Header() {
  const { lang, setLang, t } = useLang();
  const pathname = usePathname();
  const [authed, setAuthed] = useState(false);

  // Landing (/, /landing) renders its own marketing header; hide the app chrome there.
  const isLanding = pathname === "/" || pathname === "/landing";
  // w16: daftar path shell = isAppPath (AppChrome) — satu sumber kebenaran.
  const isDashboardV2 = isAppPath(pathname);

  // Sliding auth panel takes over the whole viewport; no app chrome.
  const isAuth = pathname === "/login" || pathname === "/signup";

  useEffect(() => {
    setAuthed(Boolean(window.localStorage.getItem("studex-token")));
  }, [pathname]);

  if (isLanding || isAuth || isDashboardV2) return null;

  return (
    <header className="flex min-h-[56px] items-center justify-between border-b border-ink/10 bg-white px-4 py-2 sm:px-6">
      <Link href="/" className="flex min-h-[44px] items-center font-serif text-lg font-bold text-ink">
        Situdex
      </Link>
      <nav className="flex items-center gap-2 sm:gap-4" aria-label="Main">
        {!authed ? (
          <>
            <Link href="/dashboard" className="min-h-[44px] px-2 py-2 leading-[28px] hover:underline">
              {t("nav.dashboard")}
            </Link>
            <Link href="/login" className="min-h-[44px] px-2 py-2 leading-[28px] hover:underline">
              {t("nav.login")}
            </Link>
          </>
        ) : (
          <button
            onClick={() => {
              window.localStorage.removeItem("studex-token");
              window.location.href = "/";
            }}
            className="min-h-[44px] px-2 py-2 leading-[28px] hover:underline"
          >
            {t("nav.logout")}
          </button>
        )}
        <select
          aria-label={t("set.language")}
          value={lang}
          onChange={(e) => setLang(e.target.value as "en" | "ms")}
          className="min-h-[44px] rounded border border-ink/30 bg-white px-2 py-2"
        >
          <option value="en">EN</option>
          <option value="ms">BM</option>
        </select>
      </nav>
    </header>
  );
}
