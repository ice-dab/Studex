"use client";
// RUN_ID=s2ui-20261207-owl: pemilik tunggal SourcesDialog untuk shell project
// (dipasang AppChrome, selalu mounted untuk route /workspace/{wid}[/project]).
// Alasan: tombol "Sources" kini di dua tempat (header ChatPane + nav
// sidebar, termasuk dari halaman Research) — dialog harus hidup di luar
// page chat supaya bisa dibuka dari halaman mana pun dalam shell.
// SourcesDialog sendiri render null saat open=false.
import { useCallback } from "react";
import { useLang } from "@/i18n";
import { useProject } from "./ProjectShell";
import { useUploads } from "./useUploads";
import { useSources } from "@/lib/sourcesAdapter";
import { SourcesDialog } from "./SourcesDialog";

export function ProjectSources({
  wid, pid, open, onClose, onQuick,
}: {
  wid: string;
  pid: string | undefined;
  open: boolean;
  onClose: () => void;
  onQuick: (p: { text: string; docId?: string }) => void;
}) {
  const { lang } = useLang();
  const { reload, onAuthError } = useProject();
  const uploads = useUploads({ lang, wid, pid: pid ?? "", reload, onAuthError });
  const sources = useSources({ wid });
  const close = useCallback(() => onClose(), [onClose]);

  return (
    <SourcesDialog
      open={open}
      onClose={close}
      uploads={uploads}
      onQuick={onQuick}
      sources={{ papers: sources.papers, error: sources.error, source_errors: sources.source_errors, prisma: sources.prisma }}
      onSummarize={sources.summarize}
    />
  );
}
