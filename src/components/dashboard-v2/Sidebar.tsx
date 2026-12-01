"use client";
/* Sidebar + mobile drawer for dashboard-v2. Reference: fixed left rail, hairline, active dot. */

import { NAV } from "./data";
import { V2Icon, V2LogoMark } from "./icons";

export function SidebarContent({ active, onNav, onUser, hideBrand = false }: { active: string; onNav: (n: string) => void; onUser?: () => void; hideBrand?: boolean }) {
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

      <nav aria-label="Workspace" className="mt-3 flex flex-col gap-0.5 px-2">
        {NAV.map((n) => {
          const isActive = active === n.name;
          return (
            <button
              key={n.name}
              type="button"
              onClick={() => onNav(n.name)}
              aria-current={isActive ? "page" : undefined}
              className={`flex min-h-[36px] cursor-pointer items-center justify-between gap-2 px-3 py-2 text-left text-[13px] transition-colors ${
                isActive ? "bg-[#EAE9E2] font-medium text-[#1A1A18]" : "text-[#5E5D58] hover:bg-[#EAE9E2] hover:text-[#1A1A18]"
              }`}
            >
              <span className="flex items-center gap-2.5">
                <V2Icon name={n.icon} size={15} className={isActive ? "text-[#1A1A18]" : "text-[#8E8D86]"} />
                {n.name}
              </span>
              {isActive && <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-[#0A6847]" />}
            </button>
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
        <button
          type="button"
          onClick={onUser}
          className="flex w-full cursor-pointer items-center gap-2.5 border-t border-[#E2E0D8] px-4 py-3 text-left transition-colors hover:bg-[#EAE9E2]"
        >
          <span aria-hidden="true" className="flex h-7 w-7 items-center justify-center rounded-full bg-[#0A6847] font-mono text-[10px] font-medium text-[#F8F7F2]">AM</span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-[12px] font-medium text-[#1A1A18]">Alex Morgan</span>
            <span className="block truncate text-[11px] text-[#7A7972]">University of Bristol</span>
          </span>
          <V2Icon name="chevron" size={14} className="text-[#7A7972]" />
        </button>
      </div>
    </div>
  );
}

export function Sidebar({ active, onNav }: { active: string; onNav: (n: string) => void }) {
  return (
    <aside className="hidden w-[220px] shrink-0 border-r border-[#E2E0D8] bg-[#F3F2ED] lg:block">
      <div className="sticky top-0 h-screen">
        <SidebarContent active={active} onNav={onNav} />
      </div>
    </aside>
  );
}

export function MobileDrawer({ open, onClose, active, onNav }: { open: boolean; onClose: () => void; active: string; onNav: (n: string) => void }) {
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
        className={`absolute bottom-0 left-0 top-0 w-[260px] max-w-[85vw] border-r border-[#E2E0D8] bg-[#F3F2ED] transition-transform duration-200 ease-out ${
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
        <SidebarContent
          active={active}
          onNav={(n) => {
            onNav(n);
            onClose();
          }}
          hideBrand
        />
      </div>
    </div>
  );
}
