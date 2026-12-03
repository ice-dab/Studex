// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
"use client";
/* DashboardApp v2 — w16v2: shell (Sidebar/TopBar/Drawer/Modal/auth guard/skip
   link) pindah ke AppChrome (components/v2/AppChrome.tsx) yang dipasang root
   layout; di sini hanya konten dashboard §5.4-5.6 (tanpa strip statistik). */

import { RecentResearch, Welcome, YourWorkspaces } from "./Sections";
import { ComingSoonGeneric } from "./ComingSoon";
import { useChrome } from "@/components/v2/AppChrome";

export function DashboardApp() {
  const { lang, view, state, data, refetch, openModal } = useChrome();
  const firstName = data?.user?.name?.trim().split(/\s+/)[0] ?? null;

  return view === "dashboard" ? (
    <>
      <Welcome lang={lang} firstName={firstName} loading={state === "loading"} />
      <YourWorkspaces lang={lang} data={data} state={state} onRetry={refetch} creating={false} onNew={openModal} />
      <RecentResearch lang={lang} data={data} state={state} onRetry={refetch} />
    </>
  ) : view === "rubric" ? (
    <ComingSoonGeneric eyebrow="Rubric" note="Rubric grading tools are on the roadmap. Until then, use workspaces and research runs from the dashboard." />
  ) : null;
}
