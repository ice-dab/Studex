"use client";

// RUN_ID=s2ui-20261207-owl: /workspace/[id] = chat General lebar penuh
// (ProjectShell scope=workspace). SourcesDialog pindah ke AppChrome
// (ProjectSources) — tombol header chat membukanya via context
// ProjectShell.openSources; quick-preset masuk via event window.
// RUN_ID=s2ui-20261207-owl: state research workspace tetap (reload bersama).
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ChatPane, type Preset } from "@/components/project/ChatPane";
import { useProject } from "@/components/project/ProjectShell";
import { useUploads } from "@/components/project/useUploads";
import { useSources } from "@/lib/sourcesAdapter";

const QUICK_EVENT = "studex:quick-preset";

export default function WorkspaceChatPage() {
  const { lang } = useLang();
  const { wid, pid, reload, onAuthError } = useProject();
  const uploads = useUploads({ lang, wid, pid, reload, onAuthError });
  const [preset, setPreset] = useState<Preset | null>(null);
  const sources = useSources({ wid });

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
    <ChatPane onAttach={attach} attachBusy={uploads.busy} preset={preset} onResearchSaved={sources.reload} />
  );
}
