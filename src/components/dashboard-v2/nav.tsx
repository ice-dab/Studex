/* Dashboard v2 nav — struktur sidebar per docs/DASHBOARD-SPEC.md §5.1/§5.2.
   w20 (order pemilik): Rubric KELUAR dari sidebar — entri {key:'rubric'} dihapus
   dari NAV (total item tidak ditampilkan). Route /rubric dan page TETAP ADA,
   hanya tidak bisa dicapai dari nav. View internal "rubric" ikut dihapus
   dari SidebarView karena pemicunya satu-satunya adalah nav item itu.
   RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3 */

export interface NavItem {
  /** key i18n + identitas internal stabil */
  key: "dashboard" | "research" | "converter" | "settings";
  icon: string;
  href: string | null; // null = internal view switch (Dashboard sendiri)
}

export const NAV: NavItem[] = [
  { key: "dashboard", icon: "grid", href: null },
  { key: "research", icon: "search", href: null }, // dropdown trigger, bukan link
  { key: "converter", icon: "fileText", href: "/tools/pdf" },
  { key: "settings", icon: "gear", href: "/settings" },
];

export interface ResearchOption {
  key: "new" | "literature" | "library" | "workspace" | "assistant" | "transcriber" | "history";
  href: string | null; // null = internal coming-soon view
  /** w11: true = buka modal "New workspace" (bukan navigasi). Route lama dipertahankan. */
  modal?: boolean;
}

/** Urutan PERSIS §5.2 + transcriber (wave10) setelah assistant.
    w11: opsi "new" sekarang buka modal New workspace (spec menang atas nav lama);
    route /research/new TETAP ADA dan tidak dihapus. */
export const RESEARCH_OPTIONS: ResearchOption[] = [
  { key: "new", href: null, modal: true }, // w11: modal, bukan /research/new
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
