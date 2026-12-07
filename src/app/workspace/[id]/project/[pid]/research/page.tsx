"use client";
// RUN_ID=s2ui-20261207-owl: halaman Research terpisah —
// /workspace/[id]/project/[pid]/research. Isi = GuidedResearchForm +
// ProjectResearchPanel (pindah dari bawah ChatPane). Header: breadcrumb +
// h1 nama proyek (dari state ProjectShell, bukan URL) + meta papers/PRISMA
// + tombol "Kembali ke Chat". Lingkup ikut proyek terpilih ({wid,pid}).
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useLang } from "@/i18n";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { useProject } from "@/components/project/ProjectShell";
import { useSources } from "@/lib/sourcesAdapter";
import { ProjectResearchPanel } from "@/components/project/ProjectResearchPanel";
import { C, tr } from "@/components/project/copy";
import { S } from "@/components/project/sourcesCopy";

export default function ProjectResearchPage() {
  const { lang, wid, pid, workspace, project, openMenu } = useProject();
  const t = (p: Parameters<typeof tr>[1]) => tr(lang, p);
  // Lingkup = proyek terpilih (URL pid); reload dipicu GuidedResearchForm +
  // savePaper di halaman chat (notify via reload di ProjectShell nonce? —
  // hook ini hidup di halaman ini; chat page punya instance sendiri).
  const research = useSources({ wid, pid });
  const [formOpen, setFormOpen] = useState(false);
  const [runNotice, setRunNotice] = useState<{ count: number } | null>(null);
  const mainRef = useRef<HTMLElement | null>(null);

  // A11y: fokus ke main saat route masuk — user keyboard tidak tersangkut sidebar.
  useEffect(() => { mainRef.current?.focus(); }, [pid]);

  const onRunDone = useCallback((count: number) => setRunNotice({ count }), []);

  const title = project?.name ?? null;
  const nPapers = research.papers?.length ?? null;

  return (
    <section
      ref={mainRef}
      tabIndex={-1}
      aria-labelledby="research-page-h1"
      className="flex min-h-0 min-w-0 flex-1 flex-col"
    >
      <header className="border-b border-[var(--line)] px-4 pb-4 pt-4 sm:px-6">
        <div className="flex items-start gap-2">
          <button type="button" onClick={openMenu} aria-label={t(C.menu)} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-sm)] text-[var(--ink)] hover:bg-[var(--hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)] md:hidden">
            <V2Icon name="menu" size={20} strokeWidth={1.8} />
          </button>
          <div className="min-w-0 flex-1">
            <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-1.5 text-[14px] text-[var(--muted)]">
              <Link href={`/workspace/${wid}`} className="inline-flex min-h-[44px] items-center hover:text-[var(--ink)] hover:underline">{workspace?.name ?? "…"}</Link>
              <span aria-hidden="true">›</span>
              <span aria-hidden="true" className="inline-flex min-h-[44px] items-center">{t(C.research)}</span>
            </nav>
            {title ? (
              <h1 id="research-page-h1" className="mt-1 min-w-0 truncate font-[family-name:var(--font-serif-v2)] text-[28px] font-normal leading-tight tracking-[-0.01em] text-[var(--ink)] sm:text-[36px]" title={title}>
                {title}
              </h1>
            ) : (
              <span className="v2-skeleton mt-2 block h-9 w-56" aria-hidden="true" />
            )}
            <p className="v2-meta mt-1">
              {nPapers != null ? `${nPapers} ${t(C.researchPapers)}` : "…"} · {t(C.researchActive)}
            </p>
          </div>
          <Link
            href={`/workspace/${wid}/project/${pid}`}
            className="v2-btn-secondary inline-flex min-h-[44px] shrink-0 items-center gap-2"
          >
            <V2Icon name="chat" size={16} strokeWidth={1.5} className="text-[var(--accent)]" />
            {t(C.backToChat)}
          </Link>
        </div>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto">
        <ProjectResearchPanel
          sources={research}
          wid={wid}
          pid={pid}
          formOpen={formOpen}
          onToggleForm={() => setFormOpen((o) => !o)}
          onCloseForm={() => setFormOpen(false)}
          onRunDone={onRunDone}
          runNotice={runNotice}
        />
      </div>
    </section>
  );
}
