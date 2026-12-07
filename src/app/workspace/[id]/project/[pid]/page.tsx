"use client";

// RUN_ID=9589b4c6-60c1-40c2-864c-ef520504cf37
// M8b: /workspace/[id]/project/[pid] = chat proyek LEBAR PENUH. Kolom Resources
// permanen DIHAPUS (poin 17) — diganti tombol "Sources (n)" di header chat
// (ChatPane) yang membuka pop-up SourcesDialog (dipasang AppChrome).
// State sources dimuat via adapter tipis src/lib/sourcesAdapter.ts; begitu
// kontrak M8b-BE (blok RUN_ID 'M8b-BE' di docs/DECISIONS.md) terpasang, hanya
// adapter itu yang diganti (lihat DECISIONS.md M8b-FE).
// RUN_ID=s1b2-20261207-owl S1b #1: useSources scope PROJECT (wid+pid) untuk
// panel riset di ChatPane (PRISMA + sitasi + daftar papers project aktif).
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ChatPane, type Preset } from "@/components/project/ChatPane";
import { SourcesDialog } from "@/components/project/SourcesDialog";
import { useProject } from "@/components/project/ProjectShell";
import { useUploads } from "@/components/project/useUploads";
import { useSources } from "@/lib/sourcesAdapter";
export default function ProjectViewPage() {
  const { lang } = useLang();
  const { wid, pid, reload, onAuthError } = useProject();
  const uploads = useUploads({ lang, wid, pid, reload, onAuthError });
  const [preset, setPreset] = useState<Preset | null>(null);
  const [sourcesOpen, setSourcesOpen] = useState(false);
  // M8b: sources state hidup di hook bersama (dipakai SourcesDialog di AppChrome).
  const sources = useSources({ wid });
  // S1b #1: state sources scope project — panel riset (ChatPane prop `research`).
  const research = useSources({ wid, pid });

  // Wave 3: preset tanpa mode — teks saja (router BE memutuskan intent).
  const quick = useCallback((p: { text: string; docId?: string }) => {
    setPreset((cur) => ({ ...p, n: (cur?.n ?? 0) + 1 }));
    setSourcesOpen(false);
  }, []);

  const attach = useCallback((files: FileList | null) => {
    void uploads.upload(files);
    if (files?.length) setSourcesOpen(true);
  }, [uploads]);

  return (
    <>
      <ChatPane onAttach={attach} attachBusy={uploads.busy} preset={preset} onOpenSources={() => setSourcesOpen(true)} sources={sources} research={research} />
      <SourcesDialog
        open={sourcesOpen} onClose={() => setSourcesOpen(false)}
        uploads={uploads} onQuick={quick}
        sources={{ papers: sources.papers, error: sources.error, source_errors: sources.source_errors, prisma: sources.prisma }}
        onSummarize={sources.summarize}
      />
    </>
  );
}
