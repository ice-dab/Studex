"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useLang } from "@/i18n";
import { useAuth } from "@/lib/auth";

export function AppShell({ children }: { children: ReactNode }) {
  const { t } = useLang();
  const { token, ready } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    if (ready && !token) router.replace("/login");
  }, [ready, token, router]);

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  if (!ready || !token) {
    return (
      <p role="status" className="py-16 text-center">
        {t("common.loading")}
      </p>
    );
  }

  const links = [
    { href: "/dashboard", key: "nav.dashboard" },
    { href: "/research/new", key: "nav.newResearch" },
    { href: "/search", key: "nav.search" },
    { href: "/library", key: "nav.library" },
    { href: "/tools/pdf", key: "nav.studio" },
    { href: "/workspace", key: "nav.workspace" },
    { href: "/tools/research", key: "nav.research" },
    { href: "/transcriber", key: "nav.transcriber" },
    { href: "/history", key: "nav.history" },
    { href: "/settings", key: "nav.settings" },
  ];

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col lg:flex-row lg:gap-8">
      <button
        className="btn-secondary mb-4 w-fit lg:hidden"
        aria-expanded={menuOpen}
        onClick={() => setMenuOpen((v) => !v)}
      >
        {t("nav.menu")}
      </button>
      <nav
        aria-label="Dashboard sections"
        className={`${menuOpen ? "flex" : "hidden"} mb-6 flex-col gap-1 lg:mb-0 lg:flex lg:w-52 lg:shrink-0`}
      >
        {links.map((l) => {
          const active = pathname === l.href;
          return (
            <Link
              key={l.href}
              href={l.href}
              aria-current={active ? "page" : undefined}
              className={`flex min-h-[44px] items-center rounded px-4 py-2 font-medium ${
                active ? "bg-teal-soft text-teal-hover" : "hover:bg-teal-soft"
              }`}
            >
              {t(l.key)}
            </Link>
          );
        })}
      </nav>
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}
