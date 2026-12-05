/* Dashboard v2 nav. M8 (spec sir 2026-12-04): sidebar datar; dropdown Research dihapus.
   FIXER 7e8b155c (sir): HAPUS item "File Converter" + "Media Transcribe" dari sidebar
   (tools pindah konteks ke /tools — bukan nav utama). Urutan: Dashboard, Workspace,
   My Library, Settings, History.
   RUN_ID=7e8b155c-9c27-403a-aa4e-55ad1c7b8233 */

export interface NavItem {
  key: "dashboard" | "workspace" | "library" | "settings" | "history";
  icon: string;
  href: string; // semua item = route nyata
}

export const NAV: NavItem[] = [
  { key: "dashboard", icon: "grid", href: "/dashboard" },
  { key: "workspace", icon: "chat", href: "/workspace" },
  { key: "library", icon: "book", href: "/library" },
  { key: "settings", icon: "gear", href: "/settings" },
  { key: "history", icon: "history", href: "/history" },
];

/** Route -> key nav aktif. null = tidak ada (mis. /search, /tools/* hidup tapi tak ada di nav). */
export function navKeyForPath(pathname: string): NavItem["key"] | null {
  if (pathname === "/dashboard" || pathname === "/dashboard2") return "dashboard";
  const hit = NAV.find((n) => n.key !== "dashboard" && (pathname === n.href || pathname.startsWith(`${n.href}/`)));
  return hit?.key ?? null;
}
