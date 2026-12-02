/* Dashboard v2 nav — struktur sidebar per docs/DASHBOARD-SPEC.md §5.1/§5.2.
   5 item top: Dashboard, Research (dropdown 6 opsi), File converter, Rubric, Settings.
   "PDF Studio" dihapus total; Rubric = coming-soon internal (pakai ComingSoon).
   Route memakai href nyata yang sudah ada dari nav wave8.
   RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3 */

export interface NavItem {
  /** key i18n + identitas internal stabil */
  key: "dashboard" | "research" | "converter" | "rubric" | "settings";
  icon: string;
  href: string | null; // null = internal view switch (Dashboard sendiri / coming-soon)
}

export const NAV: NavItem[] = [
  { key: "dashboard", icon: "grid", href: null },
  { key: "research", icon: "search", href: null }, // dropdown trigger, bukan link
  { key: "converter", icon: "fileText", href: "/tools/pdf" },
  { key: "rubric", icon: "doc", href: null },
  { key: "settings", icon: "gear", href: "/settings" },
];

export interface ResearchOption {
  key: "new" | "literature" | "library" | "workspace" | "assistant" | "transcriber" | "history";
  href: string | null; // null = internal coming-soon view
}

/** Urutan PERSIS §5.2 + transcriber (wave10) setelah assistant. */
export const RESEARCH_OPTIONS: ResearchOption[] = [
  { key: "new", href: "/research/new" },
  { key: "literature", href: "/search" },
  { key: "library", href: "/library" },
  { key: "workspace", href: "/workspace" },
  { key: "assistant", href: "/tools/research" },
  { key: "transcriber", href: "/transcriber" },
  { key: "history", href: "/history" },
];

/** Route -> key opsi dropdown Research (untuk sliding dot saat pilihan dropdown aktif). */
export function researchKeyForPath(pathname: string): string | null {
  if (pathname === "/research/new" || pathname.startsWith("/research")) return "new";
  if (pathname === "/search" || pathname.startsWith("/search/")) return "literature";
  if (pathname === "/library") return "library";
  if (pathname === "/workspace" || pathname.startsWith("/workspace")) return "workspace";
  if (pathname === "/tools/research" || pathname.startsWith("/tools/research")) return "assistant";
  if (pathname === "/transcriber") return "transcriber";
  if (pathname === "/history" || pathname.startsWith("/history")) return "history";
  return null;
}
