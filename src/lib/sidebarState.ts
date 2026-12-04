"use client";
// M8b poin 18: state collapse sidebar per sidebar, localStorage, default per lebar.
// 390px: tertutup + mode drawer; >=768: terbuka (nilai tersimpan dipakai).
export type SidebarId = "app" | "project";

export function sidebarStorageKey(id: SidebarId): string {
  return `studex-sidebar-${id}`;
}

export function readSidebarOpen(id: SidebarId, isMobile: boolean): boolean {
  if (typeof window === "undefined") return !isMobile;
  if (isMobile) return false; // 390px default tertutup, drawer
  try {
    const v = window.localStorage.getItem(sidebarStorageKey(id));
    if (v === "0") return false;
    if (v === "1") return true;
  } catch { /* storage diblokir -> default */ }
  return true;
}

export function writeSidebarOpen(id: SidebarId, open: boolean): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(sidebarStorageKey(id), open ? "1" : "0");
  } catch { /* abaikan */ }
}
