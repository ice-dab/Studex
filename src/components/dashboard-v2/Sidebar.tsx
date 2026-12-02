"use client";
/* Sidebar + mobile drawer for dashboard-v2. Reference: fixed left rail, hairline, active dot.
   Wave 8: nav = 10 roadmap items with real routes (next/link); user card uses real profile
   (getProfile) — 404 profile -> link ke /onboarding. */

import Link from "next/link";
import { NAV } from "./nav";
import { V2Icon, V2LogoMark } from "./icons";
import { useProfileData } from "./RecentResearch";

export function SidebarContent({ hideBrand = false, onView }: { hideBrand?: boolean; onView?: (name: string) => void }) {
  const { profile, profileMissing, initials } = useProfileData();

  const userName = profile?.research_topic || "Your profile";
  const userMeta = profile
    ? [profile.level, profile.field].filter(Boolean).join(" · ")
    : profileMissing
      ? "Complete onboarding"
      : "";

  return (
    <div className="flex h-full flex-col">
      {/* brand — repo mark, not copied from reference */}
      {!hideBrand && (
        <div className="flex items-center gap-2.5 px-4 pb-3 pt-5">
          <V2LogoMark />
          <span className="font-serif text-[17px] font-semibold tracking-tight text-[#1A1A18]">studex</span>
        </div>
      )}

      <div className="mt-4 flex items-center justify-between border-t border-[#E2E0D8] px-4 pt-3">
        <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Workspace</span>
        <span className="font-mono text-[10px] text-[#0A6847]">01</span>
      </div>

      <nav aria-label="Workspace" className="mt-3 flex flex-col gap-0.5 px-2 pb-2">
        {NAV.map((n) => {
          const isActive = n.name === "Dashboard";
          const isInternal = n.href === null || n.href === "/dashboard"; // internal view switch
          return (
            <Link
              key={n.name}
              href={n.href ?? "/dashboard"}
              onClick={isInternal && onView ? (e) => { e.preventDefault(); onView(n.name); } : undefined}
              aria-current={isActive ? "page" : undefined}
              className={`flex min-h-[36px] items-center justify-between gap-2 px-3 py-2 text-left text-[13px] transition-colors ${
                isActive ? "bg-[#EAE9E2] font-medium text-[#1A1A18]" : "text-[#5E5D58] hover:bg-[#EAE9E2] hover:text-[#1A1A18]"
              }`}
            >
              <span className="flex items-center gap-2.5">
                <V2Icon name={n.icon} size={15} className={isActive ? "text-[#1A1A18]" : "text-[#8E8D86]"} />
                {n.name}
              </span>
              {isActive && <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-[#0A6847]" />}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto">
        <div className="flex items-center gap-2 border-t border-[#E2E0D8] px-4 py-3">
          <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-[#0A6847]" />
          <div>
            <p className="text-[12px] font-medium text-[#1A1A18]">Live credibility index</p>
            <p className="text-[11px] text-[#7A7972]">Updated 4 min ago</p>
          </div>
        </div>
        {profileMissing ? (
          <Link
            href="/onboarding"
            className="flex w-full items-center gap-2.5 border-t border-[#E2E0D8] px-4 py-3 text-left transition-colors hover:bg-[#EAE9E2]"
          >
            <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-full bg-[#0A6847] font-mono text-[10px] font-medium text-[#F8F7F2]">··</span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-[12px] font-medium text-[#1A1A18]">Set up your profile</span>
              <span className="block truncate text-[11px] text-[#7A7972]">Takes 1 minute</span>
            </span>
            <V2Icon name="chevron" size={14} className="text-[#7A7972]" />
          </Link>
        ) : (
          <div className="flex w-full items-center gap-2.5 border-t border-[#E2E0D8] px-4 py-3 text-left">
            <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-full bg-[#0A6847] font-mono text-[10px] font-medium text-[#F8F7F2]">{initials ?? "··"}</span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-[12px] font-medium text-[#1A1A18]" title={userName}>{userName}</span>
              <span className="block truncate text-[11px] text-[#7A7972]" title={userMeta}>{userMeta}</span>
            </span>
          </div>
        )}
      </div>
    </div>
  );
}

export function Sidebar({ onView }: { onView?: (name: string) => void }) {
  return (
    <aside className="hidden w-[220px] shrink-0 border-r border-[#E2E0D8] bg-[#F3F2ED] lg:block">
      <div className="sticky top-0 h-screen overflow-y-auto">
        <SidebarContent onView={onView} />
      </div>
    </aside>
  );
}

export function MobileDrawer({ open, onClose, onView }: { open: boolean; onClose: () => void; onView?: (name: string) => void }) {
  return (
    <div
      className={`fixed inset-0 z-50 lg:hidden ${open ? "" : "pointer-events-none"}`}
      aria-hidden={!open}
    >
      <div
        className={`absolute inset-0 bg-[#1A1A18]/30 transition-opacity duration-200 ${open ? "opacity-100" : "opacity-0"}`}
        onClick={onClose}
      />
      <div
        className={`absolute bottom-0 left-0 top-0 w-[260px] max-w-[85vw] overflow-y-auto border-r border-[#E2E0D8] bg-[#F3F2ED] transition-transform duration-200 ease-out ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
        role="dialog"
        aria-label="Workspace menu"
      >
        <div className="flex items-center justify-between gap-2 px-4 pb-3 pt-5">
          <div className="flex items-center gap-2.5">
            <V2LogoMark />
            <span className="font-serif text-[17px] font-semibold tracking-tight text-[#1A1A18]">studex</span>
          </div>
          <button type="button" onClick={onClose} aria-label="Close menu" className="-mr-2 flex h-11 w-11 cursor-pointer items-center justify-center text-[#1A1A18]">
            <V2Icon name="x" size={18} />
          </button>
        </div>
        <SidebarContent hideBrand onView={(n) => { if (onView) onView(n); }} />
      </div>
    </div>
  );
}
