"use client";

// RUN_ID=s2ui-20261207-owl: /workspace/[id]/project/[pid] = chat project
// TINGGI PENUH. Panel riset pindah ke halaman terpisah /research (route baru).
// SourcesDialog dipindah ke AppChrome (ProjectSources) — tombol header chat
// membukanya via context ProjectShell.openSources; quick-preset dari dialog
// masuk ke sini lewat event window "studex:quick-preset" (dialog AppChrome
// tidak bisa pegang state composer di page ini).
// State useSources({wid,pid}) TETAP hidup di sini supaya FIX stale-state
// PRISMA jalan: savePaper di ChatPane memanggil reload hook ini via
// onResearchSaved — panel PRISMA + paper list halaman Research langsung
// update setelah save (tanpa ubah endpoint/shape BE).
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ChatPane, type Preset } from "@/components/project/ChatPane";
import { useProject } from "@/components/project/ProjectShell";
import { useUploads } from "@/components/project/useUploads";
import { useSources } from "@/lib/sourcesAdapter";

const QUICK_EVENT = "studex:quick-preset";

export default function ProjectViewPage() {
  const { lang } = useLang();
  const { wid, pid, reload, onAuthError } = useProject();
  const uploads = useUploads({ lang, wid, pid, reload, onAuthError });
  const [preset, setPreset] = useState<Preset | null>(null);
  // RUN_ID=s2ui-20261207-owl: state research scope project — reload-nya
  // dipicu dari ChatPane.savePaper (onResearchSaved); dipakai halaman Research.
  const research = useSources({ wid, pid });

  useEffect(() => {
    const onQuick = (e: Event) => {
      const p = (e as CustomEvent<{ text: string; docId?: string }>).detail;
      if (!p?.text) return;
      setPreset((cur) => ({ ...p, n: (cur?.n ?? 0) + 1 }));
    };
    window.addEventListener(QUICK_EVENT, onQuick);
    return () => window.removeEventListener(QUICK_EVENT, onQuick);
  }, []);

  const attach = useCallback((files: FileList | null) => {
    void uploads.upload(files);
  }, [uploads]);

  return (
    <ChatPane onAttach={attach} attachBusy={uploads.busy} preset={preset} onResearchSaved={research.reload} />
  );
}
