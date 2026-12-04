"use client";
// Kartu akun = tombol menu: Settings, bahasa EN/BM, Log out. Tanpa info paket (keputusan sir).
// Keyboard: Enter/Space/ArrowUp buka, Arrow/Home/End pindah, Escape tutup + fokus balik, Tab tutup.
import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import type { ReactNode } from "react";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { useLang } from "@/i18n";
import { clearSession } from "@/lib/auth";

type L = "en" | "ms";
const T = {
  settings: { en: "Settings", ms: "Tetapan" },
  language: { en: "Language", ms: "Bahasa" },
  logout: { en: "Log out", ms: "Log keluar" },
  menu: { en: "Account menu", ms: "Menu akaun" },
} as const;
const ITEM = "flex min-h-[44px] w-full items-center gap-3 rounded-[8px] px-3 text-left text-[16px] text-[#1A1A18] hover:bg-[#ECEBE4] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#0E6F59]";

export function AccountMenu({ lang, name, sub, avatar, onNavigate }: {
  lang: L; name: string; sub: string; avatar: ReactNode; onNavigate?: () => void;
}) {
  const { setLang } = useLang();
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const btn = useRef<HTMLButtonElement>(null);
  const id = useId();

  const items = () => Array.from(root.current?.querySelectorAll<HTMLElement>('[role="menuitem"],[role="menuitemradio"]') ?? []);
  const close = (refocus = true) => { setOpen(false); if (refocus) btn.current?.focus(); };

  useEffect(() => {
    if (!open) return;
    items()[0]?.focus();
    const onDoc = (e: MouseEvent) => { if (!root.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, [open]);

  const onMenuKey = (e: React.KeyboardEvent) => {
    const els = items(); const i = els.indexOf(document.activeElement as HTMLElement);
    if (e.key === "Escape") { e.preventDefault(); close(); }
    else if (e.key === "Tab") setOpen(false);
    else if (e.key === "ArrowDown") { e.preventDefault(); els[(i + 1) % els.length]?.focus(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); els[(i - 1 + els.length) % els.length]?.focus(); }
    else if (e.key === "Home") { e.preventDefault(); els[0]?.focus(); }
    else if (e.key === "End") { e.preventDefault(); els[els.length - 1]?.focus(); }
  };

  const logout = () => { clearSession(); window.location.href = "/"; };

  return (
    <div ref={root} className="relative">
      {open && (
        <div
          id={id} role="menu" aria-label={T.menu[lang]} onKeyDown={onMenuKey}
          className="absolute bottom-full left-0 right-0 z-30 mb-2 flex flex-col gap-0.5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] p-1.5"
        >
          <Link href="/settings" role="menuitem" tabIndex={-1} onClick={() => { setOpen(false); onNavigate?.(); }} className={ITEM}>
            <V2Icon name="gear" size={16} strokeWidth={1.6} className="shrink-0 text-[#5C5B53]" />{T.settings[lang]}
          </Link>
          <div role="group" aria-label={T.language[lang]} className="border-y border-[#E6E4DA] py-1">
            <p className="px-3 pt-1 text-[14px] text-[#5C5B53]">{T.language[lang]}</p>
            {(["en", "ms"] as const).map((l) => (
              <button key={l} type="button" role="menuitemradio" aria-checked={lang === l} tabIndex={-1} onClick={() => { setLang(l); close(); }} className={ITEM}>
                <span className="flex h-4 w-4 shrink-0 items-center justify-center text-[#0E6F59]">{lang === l && <V2Icon name="check" size={16} strokeWidth={2} />}</span>
                {l === "en" ? "English" : "Bahasa Melayu"}
              </button>
            ))}
          </div>
          <button type="button" role="menuitem" tabIndex={-1} onClick={logout} className={ITEM}>
            <V2Icon name="logout" size={16} strokeWidth={1.6} className="shrink-0 text-[#5C5B53]" />{T.logout[lang]}
          </button>
        </div>
      )}
      <button
        ref={btn} type="button" aria-haspopup="menu" aria-expanded={open} aria-controls={open ? id : undefined} aria-label={`${T.menu[lang]}: ${name}`}
        onClick={() => setOpen((o) => !o)}
        onKeyDown={(e) => { if (e.key === "ArrowUp" || e.key === "ArrowDown") { e.preventDefault(); setOpen(true); } }}
        className="flex min-h-[56px] w-full items-center gap-3 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 py-2.5 text-left hover:border-[#1A1A18] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0E6F59]"
      >
        {avatar}
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[16px] font-medium leading-tight text-[#1A1A18]">{name}</span>
          <span className="block truncate text-[14px] text-[#5C5B53]">{sub}</span>
        </span>
        <V2Icon name="chevron" size={14} className={`shrink-0 text-[#5C5B53] transition-transform ${open ? "" : "rotate-180"}`} />
      </button>
    </div>
  );
}
