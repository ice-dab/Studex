"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { checkCredibility } from "@/services/credibility";
import { exportPaper } from "@/services/export";
import { ApiError } from "@/lib/api";
import { classifySaveError } from "@/lib/saveResult";
import { useAutoDismiss } from "@/lib/notice";
import { getWorkspaces, getProjects, savePaperToProject } from "@/lib/workspace";
import type { WsWorkspace, WsProject, PaperSaveResult } from "@/lib/workspace";
import type { CredibilityResult, Paper, ScoreBreakdownComponent } from "@/lib/types";
import { CredibilityBadge } from "@/components/CredibilityBadge";
import { PageShell } from "@/components/v2/PageShell";

// ponytail: fetch detail by re-searching the last query from localStorage; real GET /paper/{id} comes with backend work.
export default function PaperDetailPage() {
  const { t } = useLang();
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const id = decodeURIComponent(Array.isArray(params?.id) ? params.id[0] : (params?.id ?? ""));

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cred, setCred] = useState<CredibilityResult | null>(null);
  const [breakdown, setBreakdown] = useState<ScoreBreakdownComponent[] | null>(null);
  const [paper, setPaper] = useState<Paper | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportNotice, setExportNotice] = useState<string | null>(null);

  // S1 F2: Simpan dari detail — reuse pola picker (getWorkspaces/getProjects/saveTo).
  const [pickerOpen, setPickerOpen] = useState(false);
  const [wsList, setWsList] = useState<WsWorkspace[]>([]);
  const [projectList, setProjectList] = useState<WsProject[]>([]);
  const [saving, setSaving] = useState(false);
  const saveNotice = useAutoDismiss(4000);
  const [savedProjectHref, setSavedProjectHref] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  useEffect(() => {
    const paperJson = window.localStorage.getItem(`studex-paper-${id}`);
    if (!paperJson) {
      setLoading(false);
      setError(t("search.error"));
      return;
    }
    const p = JSON.parse(paperJson) as Paper;
    setPaper(p);
    setLoading(false);
    checkCredibility(p)
      .then((c) => {
        setCred(c);
        // S1 W4 FIX-3: BE menaruh breakdown di score_v2.breakdown (+ tier
        // score_v2). Baca dari sana; fallback c.breakdown lama (jangan
        // bergantung — gate: situs BE live sesungguhnya di score_v2).
        const bd = c.score_v2?.breakdown ?? (c as CredibilityResult & { breakdown?: ScoreBreakdownComponent[] }).breakdown;
        setBreakdown(Array.isArray(bd) && bd.length > 0 ? bd : null);
      })
      .catch(() => setError(t("search.error")));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  // picker: lazy load workspaces/projects (pola search/page.tsx)
  useEffect(() => {
    if (!pickerOpen) return;
    setSaveError(null);
    getWorkspaces()
      .then(async (r) => {
        setWsList(r.workspaces);
        if (r.workspaces.length === 0) { setProjectList([]); return; }
        const all: WsProject[] = [];
        for (const w of r.workspaces) {
          const pr = await getProjects(w.id);
          all.push(...pr.projects.map((p) => ({ ...p, workspace: w.id } as WsProject & { workspace: string })));
        }
        setProjectList(all);
      })
      .catch((e) => setSaveError(e instanceof ApiError ? e.message : t("search.loadProjectsErr")));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pickerOpen]);

  const paperText = (p: Paper): string =>
    [
      `Title: ${p.title}`,
      p.authors.length ? `Authors: ${p.authors.join(", ")}` : null,
      p.year ? `Year: ${p.year}` : null,
      p.doi ? `DOI: ${p.doi}` : null,
      p.source_url ? `URL: ${p.source_url}` : null,
    ].filter(Boolean).join("\n");

  const saveTo = async (pid: string, wid: string) => {
    if (!paper) return;
    setSaving(true);
    setSaveError(null);
    try {
      const r: PaperSaveResult = await savePaperToProject(pid, {
        title: paper.title,
        text: paperText(paper),
        authors: paper.authors,
        year: paper.year ?? undefined,
        url: paper.source_url ?? (paper.doi ? `https://doi.org/${paper.doi}` : undefined),
      });
      saveNotice.show(fmt(t("search.savedMsg"), { title: r.paper.title }));
      setSavedProjectHref(`/workspace/${wid}/project/${pid}`);
      setPickerOpen(false);
    } catch (e) {
      // S1 B3-UI: 409 = sudah tersimpan → sukses di UI.
      const out = e instanceof ApiError ? classifySaveError(e.status) : "error";
      if (out === "saved") {
        saveNotice.show(fmt(t("search.savedMsg"), { title: paper.title }));
        setSavedProjectHref(`/workspace/${wid}/project/${pid}`);
        setPickerOpen(false);
        return;
      }
      setSaveError(e instanceof ApiError ? e.message : t("search.saveErr"));
    } finally {
      setSaving(false);
    }
  };

  const doExport = async (format: "md" | "pdf") => {
    if (!paper) return;
    setExporting(true);
    setExportNotice(null);
    try {
      // S1 W4 FIX-3: ekspor paper INI (params title/authors/year/doi/url).
      const res = await exportPaper(
        { title: paper.title, authors: paper.authors, year: paper.year, doi: paper.doi ?? null, source_url: paper.source_url ?? null },
        format,
      );
      if (format === "md") {
        const blob = new Blob([res.content], { type: "text/markdown" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = res.filename.endsWith(".md") ? res.filename : `${res.filename}.md`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch (e) {
      // Jujur: PDF 501 BE -> pesan eksplisit, bukan silent fail / error generik.
      if (format === "pdf" && e instanceof ApiError && e.status === 501) {
        setExportNotice(t("export.pdfUnavailable"));
      } else {
        setError(t("search.error"));
      }
    } finally {
      setExporting(false);
    }
  };

  if (loading) {
    return (
      <PageShell>
        <p role="status" className="v2-meta">{t("common.loading")}</p>
      </PageShell>
    );
  }

  if (error && !paper) {
    return (
      <PageShell>
        <div className="flex flex-col gap-4" role="alert">
          <p className="v2-error px-4 py-3 text-[14px]">{error}</p>
          <Link href="/search" className="v2-link w-fit">
            {t("paper.back")}
          </Link>
        </div>
      </PageShell>
    );
  }

  const p = paper;
  const score = cred?.score;
  // S1 W4 FIX-3: tier dari score_v2 bila ada (BE v2), fallback tier lama.
  const tier = cred?.score_v2?.tier ?? cred?.tier;

  return (
    <PageShell>
      <article className="flex flex-col gap-6">
        <div className="flex flex-wrap items-center gap-4">
          <Link href="/search" className="v2-link w-fit">
            &larr; {t("paper.back")}
          </Link>
          {/* s2uifinalfe2: kembali ke chat asal (paper dibuka dari bubble). */}
          <button type="button" onClick={() => router.back()} data-testid="back-to-chat" className="v2-btn-secondary w-fit">
            &larr; {t("paper.backToChat")}
          </button>
        </div>
        <h1 className="font-[family-name:var(--font-serif-v2)] text-[28px] font-normal leading-tight text-[var(--ink)] [overflow-wrap:anywhere]">
          {p?.title}
        </h1>
        <p className="v2-meta">
          {p?.authors.join(", ") || "—"} · {p?.year || "—"} · {p?.citation_count ?? 0} {t("paper.citations")}
          {p?.doi ? ` · DOI: ${p.doi}` : ""}
        </p>

        {p && <CredibilityBadge paper={p} />}

        {/* S1 F2: skor besar 0-100 + breakdown komponen berbobot. */}
        {cred && (
          <section className="v2-card v2-rows p-5" aria-label={t("tool.credibility")}>
            <div className="flex flex-wrap items-baseline justify-between gap-3">
              <h2 className="v2-h3">{t("tool.credibility")}</h2>
              <p className="flex items-baseline gap-2">
                <span className="font-[family-name:var(--font-serif-v2)] text-[40px] font-normal leading-none text-[var(--ink)]" data-testid="cred-score">
                  {score}
                </span>
                <span className="v2-meta">/ 100{tier ? ` · ${tier}` : ""}</span>
              </p>
            </div>
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-[14px]">
              <dt className="font-medium">{t("paper.citationBand")}</dt>
              <dd>{cred.citation_band}</dd>
              <dt className="font-medium">{t("paper.metadata")}</dt>
              <dd>{cred.metadata_complete ? "Yes" : "No"}</dd>
              <dt className="font-medium">{t("paper.predatoryFlags")}</dt>
              <dd>{cred.predatory_flags.length > 0 ? cred.predatory_flags.join(", ") : "—"}</dd>
            </dl>
            {cred.retracted && (
              <p className="v2-error px-3 py-2 text-[14px] font-medium">{t("paper.retracted")}</p>
            )}
            {breakdown && breakdown.length > 0 && (
              <div className="border-t border-[var(--line-soft)] pt-3" data-testid="cred-breakdown">
                <h3 className="v2-meta mb-2">{t("paper.breakdown")}</h3>
                <ul className="flex flex-col gap-3">
                  {breakdown.map((c) => (
                    <li key={c.name} className="flex flex-col gap-1">
                      <div className="flex items-baseline justify-between gap-2 text-[14px]">
                        <span className="font-medium">{c.name}</span>
                        <span className="v2-meta">
                          {Math.round((c.points * c.weight) / 100)} / {c.weight}
                        </span>
                      </div>
                      <div className="h-1 w-full bg-[var(--line-soft)]" role="presentation">
                        <div
                          className="h-1 bg-[var(--accent)]"
                          style={{ width: `${Math.max(0, Math.min(100, c.points))}%` }}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <p className="text-[14px] text-[var(--ink-2)]">{cred.narrative}</p>
          </section>
        )}

        {/* S1 F2: Simpan dari detail (picker project) + export md/pdf. */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            className="v2-btn-secondary"
            aria-expanded={pickerOpen}
            onClick={() => { setSaveError(null); setPickerOpen((o) => !o); }}
          >
            {t("search.save")}
          </button>
          <button type="button" className="v2-btn-secondary" onClick={() => void doExport("md")} disabled={exporting}>
            {t("export.md")}
          </button>
          <button type="button" className="v2-btn-secondary" onClick={() => void doExport("pdf")} disabled={exporting}>
            {t("export.pdf")}
          </button>
          {exporting && <p role="status" className="v2-meta">{t("export.loading")}</p>}
        </div>
        {exportNotice && (
          <p role="status" data-testid="export-notice" className="v2-meta px-4 py-3 text-[14px]">{exportNotice}</p>
        )}

        {pickerOpen && (
          <div className="v2-card p-4 text-[14px]" role="group" aria-label={t("search.chooseProject")}>
            {projectList.length === 0 ? (
              <p className="v2-body">
                {t("search.noProjects")}{" "}
                <Link href="/workspace" className="v2-link">{t("search.createInWs")}</Link>
              </p>
            ) : (
              <ul className="flex flex-col gap-1">
                {projectList.map((pr) => (
                  <li key={pr.id}>
                    <button
                      type="button"
                      disabled={saving}
                      onClick={() => {
                        const w = wsList.find((w) => w.id === (pr as WsProject & { workspace: string }).workspace);
                        if (w) void saveTo(pr.id, w.id);
                      }}
                      className="v2-focus min-h-[44px] w-full rounded-[4px] px-2 py-1.5 text-left transition-colors duration-[120ms] hover:bg-[#ECEBE4] disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      {pr.name}{" "}
                      <span className="v2-meta">
                        (
                        {wsList.find((w) => w.id === (pr as WsProject & { workspace: string }).workspace)?.name ??
                          t("search.wsFallback")}
                        )
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {saving && <p role="status" className="mt-2 v2-meta">{t("res.saving")}</p>}
          </div>
        )}

        {/* S1 B3-UI: banner save auto-dismiss 4 dtk. */}
        {saveNotice.notice && (
          <p role="status" data-testid="save-notice" className="v2-ok px-4 py-3 text-[14px]">
            {saveNotice.notice}{" "}
            {savedProjectHref && (
              <Link href={savedProjectHref} className="v2-link">{t("search.openProject")}</Link>
            )}
          </p>
        )}
        {saveError && (
          <p role="alert" className="v2-error px-4 py-3 text-[14px]">{saveError}</p>
        )}
        {error && paper && (
          <p role="status" className="v2-error px-4 py-3 text-[14px]">{error}</p>
        )}
      </article>
    </PageShell>
  );
}
