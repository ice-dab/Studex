"use client";
// w16v2: route Rubric — sebelumnya href:null memaksa push /dashboard dari
// halaman v2 mana pun (bug 3: klik Rubric masuk Dashboard). Placeholder
// gaya sama dengan halaman v2 lain (PageHead + PageShell). Tidak ada redirect
// diam; rubric grading nyata menyusul.

import { ComingSoonGeneric } from "@/components/dashboard-v2/ComingSoon";
import { PageHead, PageShell } from "@/components/v2/PageShell";

export default function RubricPage() {
  return (
    <PageShell>
      <PageHead eyebrow="ACCOUNT · RUBRIC" title="Rubric" lead="Rubric grading tools — coming soon." />
      <ComingSoonGeneric
        eyebrow="Rubric"
        note="Rubric grading tools are on the roadmap. Until then, use workspaces and research runs from the dashboard."
      />
    </PageShell>
  );
}
