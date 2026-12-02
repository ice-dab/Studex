"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";

export function Header() {
  const { lang, setLang, t } = useLang();
  const pathname = usePathname();
  const [authed, setAuthed] = useState(false);

  // Landing (/, /landing) renders its own marketing header; hide the app chrome there.
  const isLanding = pathname === "/" || pathname === "/landing";
  // dashboard-v2 renders its own full-bleed shell (sidebar + topbar); no app chrome.
  // w12a: halaman batch A (PageShell v2) juga render shell sendiri.
  const isDashboardV2 =
    pathname === "/dashboard" ||
    pathname === "/dashboard2" ||
    ["/settings", "/history", "/library", "/search", "/workspace", "/transcriber"].includes(pathname ?? "") ||
    // w12b: halaman batch B render PageShell v2 sendiri
    ["/research", "/drafts", "/tools", "/workspace/"].some((p) => (pathname ?? "").startsWith(p));

  // Sliding auth panel takes over the whole viewport; no app chrome.
  const isAuth = pathname === "/login" || pathname === "/signup";

  useEffect(() => {
    setAuthed(Boolean(window.localStorage.getItem("studex-token")));
  }, [pathname]);

  if (isLanding || isAuth || isDashboardV2) return null;

  return (
    <header className="flex min-h-[56px] items-center justify-between border-b border-ink/10 bg-white px-4 py-2 sm:px-6">
      <Link href="/" className="flex min-h-[44px] items-center font-serif text-lg font-bold text-ink">
        Studex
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
