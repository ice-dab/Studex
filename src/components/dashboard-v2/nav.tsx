/* Dashboard v2 nav. M8 (spec sir 2026-12-04): sidebar datar 7 item, dropdown Research dihapus.
   Urutan: Dashboard, Workspace, My Library, File Converter, Media Transcribe, Settings, History.
   RUN_ID=05902b13-cf26-42aa-9686-8cc6954d2d0d */

export interface NavItem {
  key: "dashboard" | "workspace" | "library" | "converter" | "transcribe" | "settings" | "history";
  icon: string;
  href: string; // semua item = route nyata
}

export const NAV: NavItem[] = [
  { key: "dashboard", icon: "grid", href: "/dashboard" },
  { key: "workspace", icon: "chat", href: "/workspace" },
  { key: "library", icon: "book", href: "/library" },
  { key: "converter", icon: "fileText", href: "/tools/pdf" },
  { key: "transcribe", icon: "clock", href: "/transcriber" },
  { key: "settings", icon: "gear", href: "/settings" },
  { key: "history", icon: "history", href: "/history" },
];

/** Route -> key nav aktif. null = tidak ada (mis. /search, /tools/research hidup tapi tak ada di nav). */
export function navKeyForPath(pathname: string): NavItem["key"] | null {
  if (pathname === "/dashboard" || pathname === "/dashboard2") return "dashboard";
  const hit = NAV.find((n) => n.key !== "dashboard" && (pathname === n.href || pathname.startsWith(`${n.href}/`)));
  return hit?.key ?? null;
}
