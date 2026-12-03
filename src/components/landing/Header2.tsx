"use client";

import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { Icon, LangToggle2, Logo, scrollToId } from "./bits";

const NAV = [
  { href: "problem", key: "l2.navProblem", idx: "00" },
  { href: "demo", key: "l2.navDemo", idx: "01" },
  { href: "method", key: "l2.navMethod", idx: "02" },
  { href: "how", key: "l2.navHow", idx: "03" },
  { href: "rubric", key: "l2.navRubric", idx: "04" },
  { href: "faq", key: "l2.navFaq", idx: "05" },
];

export function Header2() {
  const { t } = useLang();
  const [open, setOpen] = useState(false);

  // lock body scroll while mobile menu open
  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    return () => { document.body.style.overflow = ""; };
  }, [open]);

  return (
    <header className="fixed inset-x-0 top-0 z-50 border-b border-line bg-[#FAFAF8]">
      <div className="mx-auto flex h-16 max-w-[1320px] items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        <a href="#top" onClick={(e) => { e.preventDefault(); scrollToId("top"); }} className="flex min-h-[44px] items-center gap-2.5" aria-label="Situdex — home">
          <Logo />
        </a>

        <nav className="hidden items-center gap-1 lg:flex" aria-label="Primary">
          {NAV.map((n) => (
            <a key={n.href} href={`#${n.href}`} onClick={(e) => { e.preventDefault(); scrollToId(n.href); }} className="flex h-11 items-center rounded-lg px-3.5 text-sm font-medium text-inksoft transition-colors hover:bg-p2 hover:text-ink2">
              {t(n.key)}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <LangToggle2 />
          <a href="/login" className="inline-flex h-11 items-center gap-2 rounded-lg bg-accent px-5 text-sm font-semibold text-white transition-colors hover:bg-accent-hover">
            {t("l2.openStudex")}
            <Icon name="arrowUpRight" size={14} />
          </a>
        </div>

        <button
          type="button"
          aria-expanded={open}
          aria-controls="l2-mobile-menu"
          aria-label={open ? t("nav.menu") : t("nav.menu")}
          onClick={() => setOpen((v) => !v)}
          className="flex h-11 w-11 items-center justify-center rounded-lg border border-line2 text-ink2 lg:hidden"
        >
          <Icon name={open ? "x" : "menu"} size={18} />
        </button>
      </div>

      {open && (
        <nav id="l2-mobile-menu" aria-label="Mobile" className="border-t border-line bg-[#FAFAF8] shadow-lg lg:hidden">
          <ul className="flex flex-col px-4">
            {NAV.map((n) => (
              <li key={n.href} className="border-b border-line last:border-b-0">
                <a href={`#${n.href}`} onClick={(e) => { e.preventDefault(); setOpen(false); scrollToId(n.href); }} className="flex min-h-[52px] items-center justify-between py-2 font-serif text-lg text-ink2">
                  {t(n.key)}
                  <span className="font-mono text-xs text-inksoft">{n.idx}</span>
                </a>
              </li>
            ))}
          </ul>
          <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-4">
            <LangToggle2 onNavigate={() => setOpen(false)} />
            <a href="/login" onClick={() => setOpen(false)} className="inline-flex h-11 flex-1 items-center justify-center gap-2 rounded-lg bg-accent px-5 text-sm font-semibold text-white">
              {t("l2.openStudex")}
              <Icon name="arrowUpRight" size={14} />
            </a>
          </div>
        </nav>
      )}
    </header>
  );
}
