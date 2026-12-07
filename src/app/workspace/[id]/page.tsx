"use client";

// RUN_ID=9589b4c6-60c1-40c2-864c-ef520504cf37
// M8b poin 16-17: /workspace/[id] LANGSUNG tampil chat General lebar penuh
// (bukan grid card). Layout dipakai ulang dari ProjectShell scope=workspace
// (sidebar project sama, isi/posisi tidak diubah). Kolom kanan TIDAK ada;
// tombol "Sources (n)" di header chat membuka pop-up SourcesDialog.
// Documents scope = dokumen yang di-link ke workspace (GET /api/workspaces/{wid}/papers,
// adapter src/lib/sourcesAdapter.ts) — kontrak M8b-BE menyusul.
import { useCallback, useState } from "react";
import { useLang } from "@/i18n";
import { ChatPane, type Preset } from "@/components/project/ChatPane";
import { SourcesDialog } from "@/components/project/SourcesDialog";
import { useProject } from "@/components/project/ProjectShell";
import { useUploads } from "@/components/project/useUploads";
import { useSources } from "@/lib/sourcesAdapter";

export default function WorkspaceChatPage() {
  const { lang } = useLang();
  const { wid, pid, reload, onAuthError, documents } = useProject();
  // uploads: route workspace memakai endpoint upload proyek sementara (backend M8b
  // akan menambah upload workspace; Documents panel tetap berfungsi penuh di pop-up).
  const uploads = useUploads({ lang, wid, pid, reload, onAuthError });
  const [preset, setPreset] = useState<Preset | null>(null);
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const sources = useSources({ wid });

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
      <ChatPane onAttach={attach} attachBusy={uploads.busy} preset={preset} onOpenSources={() => setSourcesOpen(true)} sources={sources} />
      <SourcesDialog
        open={sourcesOpen} onClose={() => setSourcesOpen(false)}
        uploads={uploads} onQuick={quick}
        sources={{ papers: sources.papers, error: sources.error, source_errors: sources.source_errors, prisma: sources.prisma }}
        onSummarize={sources.summarize}
      />
    </>
  );
}
