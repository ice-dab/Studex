"use client";

// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7: /workspace/[id]/project/[pid] = chat proyek (tengah) + panel resources (kanan).
// Sidebar kiri dipasang ProjectShell (AppChrome). Panel: >=1024 kolom inline collapsible,
// <1024 drawer kanan.
import { useCallback, useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ChatPane, type Preset } from "@/components/project/ChatPane";
import { ResourcesPanel } from "@/components/project/ResourcesPanel";
import { useProject } from "@/components/project/ProjectShell";
import { useUploads } from "@/components/project/useUploads";
import { C, tr } from "@/components/project/copy";

export default function ProjectViewPage() {
  const { lang } = useLang();
  const { wid, pid, reload, onAuthError } = useProject();
  const uploads = useUploads({ lang, wid, pid, reload, onAuthError });
  const [open, setOpen] = useState(false);
  const [wide, setWide] = useState(false);
  const [preset, setPreset] = useState<Preset | null>(null);

  // >=1024: panel terbuka bawaan; <1024: tertutup (drawer)
  useEffect(() => {
    const mq = window.matchMedia("(min-width: 1024px)");
    const apply = () => { setWide(mq.matches); setOpen(mq.matches); };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, []);

  useEffect(() => {
    if (!open || wide) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, wide]);

  const quick = useCallback((p: { mode: Preset["mode"]; text: string; docId?: string }) => {
    setPreset((cur) => ({ ...p, n: (cur?.n ?? 0) + 1 }));
    if (!wide) setOpen(false);
  }, [wide]);

  const attach = useCallback((files: FileList | null) => {
    void uploads.upload(files);
    if (files?.length) setOpen(true);
  }, [uploads]);

  return (
    <>
      <ChatPane panelOpen={open} onTogglePanel={() => setOpen((o) => !o)} onAttach={attach} attachBusy={uploads.busy} preset={preset} />
      {wide ? (
        open && (
          <aside id="pj-panel" aria-label={tr(lang, C.tabRes)} className="w-[340px] shrink-0 border-l border-[var(--line)] xl:w-[380px]">
            <ResourcesPanel uploads={uploads} onClose={() => setOpen(false)} onQuick={quick} />
          </aside>
        )
      ) : (
        <div className={`fixed inset-0 z-40 ${open ? "" : "pointer-events-none"}`} aria-hidden={!open}>
          <div className={`absolute inset-0 bg-[var(--ink)]/30 transition-opacity duration-200 motion-reduce:transition-none ${open ? "opacity-100" : "opacity-0"}`} onClick={() => setOpen(false)} />
          <aside
            id="pj-panel" role="dialog" aria-modal="true" aria-label={tr(lang, C.tabRes)}
            className={`absolute inset-y-0 right-0 w-[380px] max-w-[92vw] border-l border-[var(--line)] transition-transform duration-200 ease-out motion-reduce:transition-none ${open ? "translate-x-0" : "translate-x-full"}`}
          >
            {open && <ResourcesPanel uploads={uploads} onClose={() => setOpen(false)} onQuick={quick} />}
          </aside>
        </div>
      )}
    </>
  );
}
