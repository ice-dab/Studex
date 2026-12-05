// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
"use client";
/* DashboardApp v2 — w16v2: shell (Sidebar/TopBar/Drawer/Modal/auth guard/skip
   link) pindah ke AppChrome (components/v2/AppChrome.tsx) yang dipasang root
   layout; di sini hanya konten dashboard §5.4-5.6 (tanpa strip statistik). */

import { RecentResearch, Welcome, YourWorkspaces } from "./Sections";
import { useChrome } from "@/components/v2/AppChrome";
import { useSharedProfile } from "@/lib/profile";
import { firstNameOf, nameIsEmailDerived } from "./name";

export function DashboardApp() {
  const { lang, state, data, refetch, openModal, openNewProject } = useChrome();
  const { profile } = useSharedProfile();
  const firstName = firstNameOf(profile, data?.user ?? null);

  return (
    <>
      <Welcome lang={lang} firstName={firstName} nameIsEmailDerived={nameIsEmailDerived(profile, data?.user ?? null)} loading={state === "loading"} />
      <YourWorkspaces lang={lang} data={data} state={state} onRetry={refetch} creating={false} onNew={openModal} onNewProject={openNewProject} />
      <RecentResearch lang={lang} data={data} state={state} onRetry={refetch} />
    </>
  );
}
