"use client";

import Link from "next/link";
import { useState } from "react";
import { useLang, type Lang } from "@/i18n";

export function LangToggle({ compact = false }: { compact?: boolean }) {
  const { lang, setLang } = useLang();
  const opts: Lang[] = ["en", "ms"];
  return (
    <div
      role="group"
      aria-label="Language"
      className={`flex items-center rounded-full border border-hairline ${compact ? "h-10" : "h-12"}`}
    >
      {opts.map((o) => (
        <button
          key={o}
          type="button"
          aria-pressed={lang === o}
          onClick={() => setLang(o)}
          className={`h-11 min-w-[44px] rounded-full px-3 text-xs font-medium ${
            lang === o ? "bg-landing-ink text-white" : "text-body hover:text-ink"
          }`}
        >
          {o === "en" ? "EN" : "BM"}
        </button>
      ))}
    </div>
  );
}

export function Logo({ height = "h-9" }: { height?: string }) {
  return (
      <Link href="/" className="flex min-h-[44px] items-center gap-2" aria-label="Situdex — home">
      <span aria-hidden="true" className={`flex ${height} w-9 items-center justify-center`}>
        <svg width="28" height="28" viewBox="0 0 128 128" role="img" aria-hidden="true" focusable="false">
          <circle cx="64" cy="42" r="26" fill="none" stroke="#0E6F59" strokeWidth="7" />
          <line x1="64" y1="68" x2="64" y2="80" stroke="#0E6F59" strokeWidth="7" strokeLinecap="round" />
          <circle cx="55" cy="35" r="5.5" fill="#A3291F" />
          <path d="M62 74 C48 66 32 66 20 72 L20 108 C32 102 48 102 62 110 Z" fill="#0E6F59" />
          <path d="M66 74 C80 66 96 66 108 72 L108 108 C96 102 80 102 66 110 Z" fill="#0E6F59" />
        </svg>
      </span>
      <span className="font-serif text-[18px] font-semibold text-[#0E6F59]">Situd<span className="text-[#A3291F]">ex</span></span>
    </Link>
  );
}

export function LandingHeader({ ctaLabel }: { ctaLabel: string }) {
  const { t } = useLang();
  const [open, setOpen] = useState(false);

  const links = [
    { href: "#how-it-works", label: t("landing.navHow") },
    { href: "#credibility-rubric", label: t("landing.navRubric") },
    { href: "#faq", label: t("landing.navFaq") },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-hairline bg-paper/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        <Logo />
        <nav className="hidden items-center gap-1 md:flex" aria-label="Primary">
          {links.map((l) => (
            <a
              key={l.href}
              href={l.href}
              className="flex min-h-[44px] items-center rounded px-3 text-sm font-medium text-body transition-colors hover:text-ink"
            >
              {l.label}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-2 sm:gap-3">
          <div className="hidden sm:block">
            <LangToggle />
          </div>
          <Link
            href="/login"
            className="hidden min-h-[44px] items-center rounded-full bg-teal px-4 text-sm font-medium text-white transition-colors hover:bg-teal-hover sm:inline-flex"
          >
            {ctaLabel}
          </Link>
          <button
            type="button"
            aria-expanded={open}
            aria-controls="landing-mobile-nav"
            aria-label="Menu"
            onClick={() => setOpen((v) => !v)}
            className="flex h-11 w-11 items-center justify-center rounded-lg text-ink md:hidden"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              {open ? <path d="M6 6l12 12M18 6L6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>
        </div>
      </div>
      {open && (
        <nav id="landing-mobile-nav" aria-label="Mobile" className="border-t border-hairline bg-paper px-4 py-3 md:hidden">
          <ul className="flex flex-col">
            {links.map((l) => (
              <li key={l.href}>
                <a href={l.href} onClick={() => setOpen(false)} className="flex min-h-[44px] items-center rounded px-3 text-sm font-medium text-body hover:text-ink">
                  {l.label}
                </a>
              </li>
            ))}
          </ul>
          <div className="mt-2 flex items-center justify-between gap-3 border-t border-hairline pt-3">
            <LangToggle />
            <Link href="/login" className="inline-flex min-h-[44px] items-center rounded-full bg-teal px-4 text-sm font-medium text-white hover:bg-teal-hover">
              {ctaLabel}
            </Link>
          </div>
        </nav>
      )}
    </header>
  );
}
