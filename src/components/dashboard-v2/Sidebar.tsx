// RUN_ID=05902b13-cf26-42aa-9686-8cc6954d2d0d
"use client";
/* Sidebar v2. M8: nav datar 7 item (Dashboard, Workspace, My Library, File Converter,
   Media Transcribe, Settings, History); dropdown Research dihapus.
   - 248px, border-right --line. Dot aktif BERANIMASI BERPINDAH (satu elemen, translateY 300ms);
     posisi dari rect item aktif, re-ukur saat route / resize. Load pertama TANPA animasi.
   - Kolom: logo + menu tengah overflow-y-auto + kartu akun pinned bawah. */

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { NAV, navKeyForPath } from "./nav";
import { COPY, pick, type Lang } from "./i18n";
import { V2Icon } from "./icons";
import type { DashUser } from "./shared";
import { Avatar } from "@/components/profile/Avatar";
import { useSharedProfile } from "@/lib/profile";
import { displayUserName } from "./name";
import { AccountMenu } from "@/components/v2/AccountMenu";

export type SidebarView = "dashboard";

const DOT_H = 6;
const DOT_TRANSITION = "transform 300ms cubic-bezier(0.22, 1, 0.36, 1)";

function initialsOf(name: string | null): string {
  const src = (name ?? "").trim() || "?";
  return src.split(/\s+/).slice(0, 2).map((w) => w[0]!.toUpperCase()).join("");
}

export interface SidebarProps {
  lang: Lang;
  user: DashUser | null;
  userReady: boolean;
  view?: SidebarView;
  onView?: (v: SidebarView) => void;
  inDrawer?: boolean;
  onNavigate?: () => void;
  onNewWorkspace?: () => void;
}

export function SidebarContent({ lang, user, userReady, onNavigate }: SidebarProps) {
  const pathname = usePathname();
  const navRef = useRef<HTMLElement | null>(null);
  const [dotY, setDotY] = useState<number | null>(null);
  const [animate, setAnimate] = useState(false);
  const initedRef = useRef(false);
  const activeKey = navKeyForPath(pathname ?? "");

  const measureDot = useCallback(() => {
    const container = navRef.current;
    if (!activeKey || !container) { setDotY(null); return; }
    const el = container.querySelector(`[data-nav-key="${activeKey}"]`) as HTMLElement | null;
    if (!el) { setDotY(null); return; }
    const y = el.getBoundingClientRect().top - container.getBoundingClientRect().top + container.scrollTop + el.offsetHeight / 2 - DOT_H / 2;
    setDotY(y);
  }, [activeKey]);

  useLayoutEffect(() => {
    measureDot();
    if (!initedRef.current && dotY !== null) {
      initedRef.current = true;
      setAnimate(true);
    }
  }, [measureDot, lang]); // eslint-disable-line react-hooks/exhaustive-deps

  const measureRef = useRef(measureDot);
  measureRef.current = measureDot;
  useEffect(() => {
    const onResize = () => measureRef.current();
    window.addEventListener("resize", onResize);
    if ("fonts" in document) document.fonts.ready.then(() => measureRef.current());
    const ro = typeof ResizeObserver !== "undefined" && navRef.current ? new ResizeObserver(() => measureRef.current()) : null;
    if (ro && navRef.current) ro.observe(navRef.current);
    return () => { window.removeEventListener("resize", onResize); ro?.disconnect(); };
  }, []);

  const { profile, rev } = useSharedProfile();
  const shownName = displayUserName(profile, user);
  const first = shownName.split(/\s+/)[0] || null;

  return (
    <div className="flex h-full min-h-0 flex-col">
      <Link href="/dashboard" onClick={onNavigate} className="flex shrink-0 items-center gap-2.5 px-1 pb-5 focus-visible:w9-focus">
        <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-[8px] border border-[#1A1A18]">
          <svg width="16" height="16" viewBox="0 0 128 128" focusable="false">
            <circle cx="64" cy="42" r="26" fill="none" stroke="#0E6F59" strokeWidth="10" />
            <line x1="64" y1="68" x2="64" y2="80" stroke="#0E6F59" strokeWidth="10" strokeLinecap="round" />
            <circle cx="55" cy="35" r="5.5" fill="#A3291F" />
            <path d="M62 74 C48 66 32 66 20 72 L20 108 C32 102 48 102 62 110 Z" fill="#0E6F59" />
            <path d="M66 74 C80 66 96 66 108 72 L108 108 C96 102 80 102 66 110 Z" fill="#0E6F59" />
          </svg>
        </span>
        <span className="font-serif text-[24px] leading-none tracking-[-0.01em] text-[#1A1A18]">Situd<span className="text-[#A3291F]">ex</span></span>
      </Link>

      <nav ref={navRef} aria-label="Main" className="relative min-h-0 flex-1 overflow-y-auto">
        {dotY !== null && (
          <span
            data-testid="nav-dot"
            aria-hidden="true"
            className="w9-dot absolute left-0 z-10 h-1.5 w-1.5 rounded-full bg-[#0E6F59]"
            style={{ top: 0, transform: `translateY(${dotY}px)`, transition: animate ? DOT_TRANSITION : "none" }}
          />
        )}
        {NAV.map((n) => {
          const active = activeKey === n.key;
          return (
            <Link
              key={n.key}
              href={n.href}
              data-nav-key={n.key}
              aria-current={active ? "page" : undefined}
              onClick={onNavigate}
              className={`mt-2 flex min-h-[44px] w-full items-center gap-2.5 rounded-[8px] border px-3 py-[9px] text-[16px] transition-colors duration-[120ms] focus-visible:w9-focus ${
                active ? "border-[#DCDAD0] bg-[#FFFFFF] font-semibold text-[#1A1A18]" : "border-transparent text-[#3F3E38] hover:bg-[#ECEBE4]"
              }`}
            >
              <V2Icon name={n.icon} size={16} strokeWidth={1.4} className={active ? "text-[#1A1A18]" : "text-[#5C5B53]"} />
              {pick(lang, COPY.nav[n.key])}
            </Link>
          );
        })}
      </nav>

      <div className="shrink-0 pt-6">
        {userReady ? (
          <AccountMenu
            lang={lang === "bm" ? "ms" : "en"} name={first ?? shownName ?? "Student"} sub={pick(lang, ["Student", "Pelajar"])}
            avatar={(profile?.has_avatar ?? false)
              ? <Avatar profile={profile} rev={rev} name={user?.name} email={user?.email} size={32} testId="sidebar-avatar" />
              : <span aria-hidden="true" data-testid="sidebar-initials" className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#0E6F59] font-mono text-[12px] font-medium text-white">{initialsOf(shownName || null)}</span>}
            onNavigate={onNavigate}
          />
        ) : (
          <div aria-busy="true" className="flex items-center gap-2.5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 py-2.5">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#ECEBE4]" /><span className="v2-skeleton block h-[16px] w-[92px]" />
          </div>
        )}
      </div>
    </div>
  );
}

export function Sidebar(props: Omit<SidebarProps, "inDrawer" | "onNavigate"> & { collapsed?: boolean; onToggleCollapse?: () => void }) {
  const { collapsed, onToggleCollapse, ...rest } = props;
  if (collapsed) {
    return (
      <aside className="hidden w-[56px] shrink-0 flex-col items-center gap-2 border-r border-[#DCDAD0] py-6 min-[900px]:flex" data-testid="app-sidebar-collapsed">
        <button
          type="button" onClick={onToggleCollapse} aria-expanded={false} aria-controls="app-sidebar"
          aria-label={pick(props.lang, ["Show menu", "Tunjuk menu"])} data-testid="app-sidebar-expand"
          className="flex h-11 w-11 cursor-pointer items-center justify-center rounded-[8px] text-[#1A1A18] hover:bg-[#ECEBE4] focus-visible:w9-focus"
        >
          <V2Icon name="panelLeft" size={18} strokeWidth={1.7} />
        </button>
        <Link href="/dashboard" className="flex h-7 w-7 items-center justify-center rounded-[8px] border border-[#1A1A18] focus-visible:w9-focus" aria-label="Situdex">
          <svg width="16" height="16" viewBox="0 0 128 128" focusable="false" aria-hidden="true">
            <circle cx="64" cy="42" r="26" fill="none" stroke="#0E6F59" strokeWidth="10" />
            <line x1="64" y1="68" x2="64" y2="80" stroke="#0E6F59" strokeWidth="10" strokeLinecap="round" />
            <circle cx="55" cy="35" r="5.5" fill="#A3291F" />
            <path d="M62 74 C48 66 32 66 20 72 L20 108 C32 102 48 102 62 110 Z" fill="#0E6F59" />
            <path d="M66 74 C80 66 96 66 108 72 L108 108 C96 102 80 102 66 110 Z" fill="#0E6F59" />
          </svg>
        </Link>
      </aside>
    );
  }
  return (
      <aside id="app-sidebar" className="relative hidden w-[248px] shrink-0 border-r border-[#DCDAD0] min-[900px]:block">
        {/* QA-020: id app-sidebar = target aria-controls toggle collapse. */}
      {onToggleCollapse && (
        <button
          type="button" onClick={onToggleCollapse} aria-expanded aria-controls="app-sidebar"
          aria-label={pick(props.lang, ["Hide menu", "Sembunyi menu"])} data-testid="app-sidebar-toggle"
          className="absolute right-2 top-5 z-10 flex h-11 w-11 cursor-pointer items-center justify-center rounded-[8px] text-[#1A1A18] hover:bg-[#ECEBE4] focus-visible:w9-focus"
        >
          <V2Icon name="panelLeft" size={18} strokeWidth={1.7} />
        </button>
      )}
      <div className="h-full p-4 py-6">
        <SidebarContent {...rest} />
      </div>
    </aside>
  );
}

export function MobileDrawer({ open, onClose, onNewWorkspace, ...props }: Omit<SidebarProps, "inDrawer" | "onNavigate"> & { open: boolean; onClose: () => void; onNewWorkspace?: () => void }) {
  return (
    <div className={`fixed inset-0 z-50 min-[900px]:hidden ${open ? "" : "pointer-events-none"}`} aria-hidden={!open}>
      <div
        className={`absolute inset-0 bg-[#1A1A18]/30 transition-opacity duration-200 ${open ? "opacity-100" : "opacity-0"}`}
        onClick={onClose}
      />
      <div
        role="dialog"
        aria-label="Main menu"
        className={`absolute bottom-0 left-0 top-0 w-[248px] max-w-[85vw] overflow-y-auto border-r border-[#DCDAD0] bg-[#F6F5F0] p-4 py-6 transition-transform duration-200 ease-out ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex justify-end -mt-2 mb-2">
          <button type="button" onClick={onClose} aria-label="Close menu" className="flex h-11 w-11 cursor-pointer items-center justify-center rounded-[8px] text-[#1A1A18] hover:bg-[#ECEBE4] focus-visible:w9-focus">
            <V2Icon name="x" size={18} strokeWidth={1.8} />
          </button>
        </div>
        <SidebarContent {...props} inDrawer onNavigate={onClose} onNewWorkspace={onNewWorkspace} />
      </div>
    </div>
  );
}
