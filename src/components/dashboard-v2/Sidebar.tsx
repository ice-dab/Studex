// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
"use client";
/* Sidebar v2 per spec §5.1/§5.2 + sliding dot indicator (permintaan khusus sir).
   - 248px, padding 24 16, border-right --line, tanpa fill.
   - Nav 5 item + Research dropdown (default open), dot aktif BERANIMASI BERPINDAH
     — w16v2 opsi B (tanpa library): SATU elemen dot absolute di container nav,
     translateY 300ms cubic-bezier(0.22,1,0.36,1); posisi dari offsetTop item
     aktif, re-ukur saat route berubah / grup Research buka-tutup / resize
     (ResizeObserver). Dot ke baris induk Research saat grup tertutup dan item
     aktif ada di dalamnya. Load pertama (mount/refresh) TANPA animasi.
   - Sidebar dipasang AppChrome (layout bersama) — tidak unmount saat navigasi.
   - Kolom: logo (fixed) + menu tengah overflow-y-auto + kartu akun pinned bawah
     (flex h-full min-h-0; §5.1). Data user dari GET /api/dashboard. */

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { NAV, RESEARCH_OPTIONS, researchKeyForPath } from "./nav";
import { COPY, pick, type Lang } from "./i18n";
import { V2Icon } from "./icons";
import type { DashUser } from "./shared";
import { Avatar } from "@/components/profile/Avatar";
import { useSharedProfile } from "@/lib/profile";

export type SidebarView = "dashboard" | "rubric";

// dot 6px tinggi; posisi vertikal = center elemen aktif, via offsetTop.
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
  view: SidebarView;
  onView: (v: SidebarView) => void;
  /** drawer: kelas max-[899px]:hidden tidak dipasang; drawer render terpisah */
  inDrawer?: boolean;
  onNavigate?: () => void;
  /** w11: buka modal "New workspace" dari opsi dropdown Research */
  onNewWorkspace?: () => void;
}

export function SidebarContent({ lang, user, userReady, view, onView, inDrawer = false, onNavigate, onNewWorkspace }: SidebarProps) {
  const pathname = usePathname();
  const navRef = useRef<HTMLElement | null>(null);
  const [dotY, setDotY] = useState<number | null>(null);
  // true = dot boleh beranimasi (setelah posisi pertama terpasang TANPA animasi)
  const [animate, setAnimate] = useState(false);
  const initedRef = useRef(false);

  // dropdown Research default open di dashboard (§5.2); auto-buka saat route
  // aktif di dalam grup (4a), status manual bertahan saat pindah antar sub-item.
  const [researchOpen, setResearchOpen] = useState(true);
  const activeResearch = researchKeyForPath(pathname ?? "");
  useEffect(() => {
    if (activeResearch) setResearchOpen(true);
  }, [activeResearch]);

  // key aktif: rubric internal, opsi dropdown via route, else nav item
  const activeNavKey: string | null | undefined =
    view === "rubric" ? "rubric"
        : activeResearch ? "research"
          : pathname && !pathname.startsWith("/dashboard")
            ? NAV.find((n) => n.key !== "research" && n.href && (pathname === n.href || pathname.startsWith(`${n.href}/`)))?.key ?? null
            : "dashboard";

  // posisi dot = center elemen aktif relatif kolom nav (state React; transisi
  // CSS berjalan saat transform berubah antar render). Klik cepat beruntun:
  // element tidak remount, transition CSS selalu retarget dari posisi computed
  // saat ini ke item aktif terakhir.
  const measureDot = useCallback(() => {
    if (activeNavKey === null || activeNavKey === undefined) { setDotY(null); return; }
    const container = navRef.current;
    if (!container) return;
    // grup tertutup + item aktif di dalamnya -> dot ke baris induk Research
    let sel: string;
    if (activeResearch && activeNavKey === "research") {
      sel = researchOpen ? `[data-nav-key="${activeResearch}"]` : `[data-nav-key="research"]`;
    } else {
      sel = `[data-nav-key="${activeNavKey}"]`;
    }
    const el = container.querySelector(sel) as HTMLElement | null;
    if (!el) { setDotY(null); return; }
    // offsetTop TIDAK dipakai langsung: offsetParent tiap item = div.relative
    // pembungkusnya (bukan nav) -> nilainya ~0. Posisi benar = jarak rect
    // elemen ke rect nav + scroll menu (nav = container overflow-y-auto).
    const navTop = container.getBoundingClientRect().top;
    const elTop = el.getBoundingClientRect().top;
    const y = elTop - navTop + container.scrollTop + el.offsetHeight / 2 - DOT_H / 2;
    setDotY(y);
  }, [activeNavKey, activeResearch, researchOpen]);

  useLayoutEffect(() => {
    measureDot();
    // setelah posisi pertama terpasang render berikutnya boleh beranimasi
    if (!initedRef.current && dotY !== null) {
      initedRef.current = true;
      setAnimate(true);
    }
  }, [measureDot, researchOpen, lang]);

  const measureRef = useRef(measureDot);
  measureRef.current = measureDot;
  useEffect(() => {
    const onResize = () => measureRef.current();
    window.addEventListener("resize", onResize);
    // re-ukur saat font selesai load (dot bergeser pas) + saat layout sidebar berubah
    if ("fonts" in document) document.fonts.ready.then(() => measureRef.current());
    const ro = typeof ResizeObserver !== "undefined" && navRef.current
      ? new ResizeObserver(() => measureRef.current())
      : null;
    if (ro && navRef.current) ro.observe(navRef.current);
    return () => {
      window.removeEventListener("resize", onResize);
      ro?.disconnect();
    };
  }, []);

  // w17: display_name (profil) menang atas name signup; avatar opsional, fallback inisial
  const { profile, rev } = useSharedProfile();
  const shownName = (profile?.display_name ?? "").trim() || (user?.name ?? "").trim();
  const first = shownName.split(/\s+/)[0] || null;

  return (
    <div className="flex h-full min-h-0 flex-col">
      {/* Logo 28x28 + wordmark */}
      <Link href="/dashboard" className="flex shrink-0 items-center gap-2.5 px-1 pb-5 focus-visible:w9-focus" onClick={(e) => { if (!inDrawer) { e.preventDefault(); onView("dashboard"); } onNavigate?.(); }}>
        <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-[6px] border border-[#1A1A18]">
          <span className="font-serif text-[16px] leading-none text-[#0E6F59]">S</span>
        </span>
        <span className="font-serif text-[24px] leading-none tracking-[-0.01em] text-[#1A1A18]">Studex</span>
      </Link>

      <nav ref={navRef} aria-label="Main" className="relative min-h-0 flex-1 overflow-y-auto">
        {/* SATU sliding dot indicator — data-testid stabil untuk E2E.
            Render pertama: transition none (dot langsung di posisi benar);
            setelah itu transisi 300ms. reduced-motion: .w9-dot
            transition:none !important di globals.css. */}
        {dotY !== null && (
          <span
            data-testid="nav-dot"
            aria-hidden="true"
            className="w9-dot absolute left-0 z-10 h-1.5 w-1.5 rounded-full bg-[#0E6F59]"
            style={{ top: 0, transform: `translateY(${dotY}px)`, transition: animate ? DOT_TRANSITION : "none" }}
          />
        )}

        {NAV.map((n) => {
          const label = pick(lang, COPY.nav[n.key]);
          if (n.key === "research") {
            const triggerActive = activeNavKey === "research" || activeResearch !== null;
            return (
              <div key={n.key} className="relative">
                <button
                  type="button"
                  data-nav-key="research"
                  aria-expanded={researchOpen}
                  aria-current={triggerActive ? "true" : undefined}
                  onClick={() => setResearchOpen((o) => !o)}
                  className={`mt-2 flex min-h-[44px] w-full cursor-pointer items-center gap-2.5 rounded-[6px] border px-3 py-[9px] text-left text-[14px] transition-colors duration-[120ms] focus-visible:w9-focus ${
                    triggerActive
                      ? "border-[#DCDAD0] bg-[#FFFFFF] font-semibold text-[#1A1A18]"
                      : "border border-transparent text-[#3F3E38] hover:bg-[#ECEBE4]"
                  }`}
                >
                  <V2Icon name={n.icon} size={16} strokeWidth={1.4} className={triggerActive ? "text-[#1A1A18]" : "text-[#5C5B53]"} />
                  {label}
                  <span
                    aria-hidden="true"
                    className={`ml-auto text-[#5C5B53] transition-transform duration-150 ease-out ${researchOpen ? "rotate-180" : ""}`}
                  >
                    <V2Icon name="chevron" size={12} strokeWidth={1.8} />
                  </span>
                </button>
                {researchOpen && (
                  <ul aria-label={label} className="mb-1 mt-1 flex flex-col">
                    {RESEARCH_OPTIONS.map((opt) => {
                      const oLabel = pick(lang, COPY.research[opt.key]);
                      const active = activeResearch === opt.key;
                      const inner = (
                        <span
                          data-nav-key={opt.key}
                          className={`flex min-h-[44px] items-center rounded-[6px] border border-transparent px-3 pb-[7px] pl-10 pt-[7px] text-[13.5px] leading-[1.2] transition-colors duration-[120ms] ${
                            active ? "bg-[#ECEBE4] font-medium text-[#0E6F59]" : "text-[#3F3E38] hover:bg-[#ECEBE4] hover:text-[#0E6F59]"
                          }`}
                        >
                          {oLabel}
                        </span>
                      );
                      return (
                        <li key={opt.key} className="relative -my-px">
                          {opt.modal ? (
                            <button
                              type="button"
                              data-nav-key={opt.key}
                              aria-current={active ? "true" : undefined}
                              onClick={() => { onNavigate?.(); onNewWorkspace?.(); }}
                              className="w-full cursor-pointer text-left focus-visible:w9-focus"
                            >
                              {inner}
                            </button>
                          ) : opt.href ? (
                            <Link href={opt.href} aria-current={active ? "page" : undefined} className="block focus-visible:w9-focus" onClick={onNavigate}>
                              {inner}
                            </Link>
                          ) : (
                            <button
                              type="button"
                              aria-current={active ? "true" : undefined}
                              onClick={() => { onView("dashboard"); onNavigate?.(); }}
                              className="w-full cursor-pointer text-left focus-visible:w9-focus"
                            >
                              {inner}
                            </button>
                          )}
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            );
          }

          const active = activeNavKey === n.key;
          const content = (
            <span className="flex items-center gap-2.5">
              <V2Icon name={n.icon} size={16} strokeWidth={1.4} className={active ? "text-[#1A1A18]" : "text-[#5C5B53]"} />
              {label}
            </span>
          );
          return (
            <div key={n.key} className="relative">
              {n.href ? (
                <Link
                  href={n.href}
                  data-nav-key={n.key}
                  aria-current={active ? "page" : undefined}
                  onClick={onNavigate}
                  className={`mt-2 flex min-h-[44px] w-full items-center rounded-[6px] border px-3 py-[9px] text-[14px] transition-colors duration-[120ms] focus-visible:w9-focus ${
                    active ? "border-[#DCDAD0] bg-[#FFFFFF] font-semibold text-[#1A1A18]" : "border border-transparent text-[#3F3E38] hover:bg-[#ECEBE4]"
                  }`}
                >
                  {content}
                </Link>
              ) : (
                <button
                  type="button"
                  data-nav-key={n.key}
                  aria-current={active ? "true" : undefined}
                  onClick={() => { onView(n.key === "rubric" ? "rubric" : "dashboard"); onNavigate?.(); }}
                  className={`mt-2 flex min-h-[44px] w-full cursor-pointer items-center rounded-[6px] border px-3 py-[9px] text-[14px] transition-colors duration-[120ms] focus-visible:w9-focus ${
                    active ? "border-[#DCDAD0] bg-[#FFFFFF] font-semibold text-[#1A1A18]" : "border border-transparent text-[#3F3E38] hover:bg-[#ECEBE4]"
                  }`}
                >
                  {content}
                </button>
              )}
            </div>
          );
        })}
      </nav>

      <div className="shrink-0 pt-6">
        {/* Account card — pinned bottom (§5.1); skeleton ukuran sama (2 baris,
            tinggi kartu identik) saat data belum siap, tanpa teks "—" */}
        <div className="rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 py-2.5" aria-label="Account">
          <div className="flex items-center gap-2.5">
            {userReady && (profile?.has_avatar ?? false) ? (
              <Avatar profile={profile} rev={rev} name={user?.name} email={user?.email} size={32} testId="sidebar-avatar" />
            ) : (
              <span aria-hidden="true" data-testid="sidebar-initials" className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#0E6F59] font-mono text-[12px] font-medium text-white">
                {userReady ? initialsOf(shownName || null) : "··"}
              </span>
            )}
            <span className="min-w-0 flex-1">
              <span className="block truncate text-[13.5px] font-semibold leading-tight text-[#1A1A18]">
                {userReady ? first ?? user?.email ?? "Student" : <span className="v2-skeleton block h-[16px] w-[92px]" />}
              </span>
              <span className="block truncate font-mono text-[11px] text-[#5C5B53]">Student · Free plan</span>
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function Sidebar(props: Omit<SidebarProps, "inDrawer" | "onNavigate">) {
  return (
    <aside className="hidden w-[248px] shrink-0 border-r border-[#DCDAD0] min-[900px]:block">
      <div className="h-full p-4 py-6">
        <SidebarContent {...props} />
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
          <button type="button" onClick={onClose} aria-label="Close menu" className="flex h-11 w-11 cursor-pointer items-center justify-center rounded-[6px] text-[#1A1A18] hover:bg-[#ECEBE4] focus-visible:w9-focus">
            <V2Icon name="x" size={18} strokeWidth={1.8} />
          </button>
        </div>
        <SidebarContent {...props} inDrawer onNavigate={onClose} onNewWorkspace={onNewWorkspace} />
      </div>
    </div>
  );
}
