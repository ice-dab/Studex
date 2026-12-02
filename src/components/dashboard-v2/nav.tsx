/* Dashboard v2 nav — Wave 8: 10-item roadmap nav, real routes.
   'Literature Search' belum punya fitur -> internal view 'coming soon'.
   RUN_ID=abad514f-3c4d-4f0e-976b-caa006c4a438 */

export interface NavItem {
  name: string;
  icon: string;
  href: string | null; // null = internal coming-soon view
  external?: boolean; // outside dashboard content area
}

export const NAV: NavItem[] = [
  { name: "Dashboard", icon: "grid", href: "/dashboard", external: true },
  { name: "New Research", icon: "search", href: "/research/new", external: true },
  { name: "Literature Search", icon: "doc", href: null },
  { name: "My Library", icon: "doc", href: "/library", external: true },
  { name: "PDF Studio", icon: "fileText", href: "/tools/pdf", external: true },
  { name: "Workspace", icon: "grid", href: "/workspace", external: true },
  { name: "Research Assistant", icon: "shieldCheck", href: "/tools/research", external: true },
  { name: "Media Transcriber", icon: "download", href: "/transcriber", external: true },
  { name: "History", icon: "clock", href: "/history", external: true },
  { name: "Settings", icon: "gear", href: "/settings", external: true },
];

export function isNavExternal(item: NavItem): boolean {
  return Boolean(item.external);
}
