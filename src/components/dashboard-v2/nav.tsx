/* Dashboard v2 nav. M8 (spec sir 2026-12-04): sidebar datar; dropdown Research dihapus.
   SIR 2026-12-06 (RUN_ID nr-20261206-owl, menimpa FIXER 7e8b155c): KEMBALIKAN item
   "File Converter" + "Media Transcribe" ke sidebar sebagai item utama (bukan sub-menu
   workspace), posisi SEBELUM Workspace. Urutan: Dashboard, File Converter, Media
   Transcribe, Workspace, My Library, Settings, History.
   RUN_ID=5bfab78e-90d4-4a86-9b16-cce86491b5b6 */

export interface NavItem {
  key: "dashboard" | "converter" | "transcribe" | "workspace" | "library" | "settings" | "history";
  icon: string;
  href: string; // semua item = route nyata
}

export const NAV: NavItem[] = [
  { key: "dashboard", icon: "grid", href: "/dashboard" },
  { key: "converter", icon: "fileText", href: "/tools/pdf" },
  { key: "transcribe", icon: "clock", href: "/transcriber" },
  { key: "workspace", icon: "chat", href: "/workspace" },
  { key: "library", icon: "book", href: "/library" },
  { key: "settings", icon: "gear", href: "/settings" },
  { key: "history", icon: "history", href: "/history" },
];

/** Route -> key nav aktif. null = tidak ada (mis. /search, /tools/* lain hidup tapi tak ada di nav). */
export function navKeyForPath(pathname: string): NavItem["key"] | null {
  if (pathname === "/dashboard" || pathname === "/dashboard2") return "dashboard";
  const hit = NAV.find((n) => n.key !== "dashboard" && (pathname === n.href || pathname.startsWith(`${n.href}/`)));
  return hit?.key ?? null;
}
