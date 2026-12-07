"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { searchPapers } from "@/services/search";
import type { Paper, SearchResponse } from "@/lib/types";
import { CredibilityBadge } from "@/components/CredibilityBadge";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { getWorkspaces, getProjects, savePaperToProject, ApiError } from "@/lib/workspace";
import type { WsWorkspace, WsProject, PaperSaveResult } from "@/lib/workspace";

/* ponytail: abstract tidak ada di model Paper (backend /api/search tidak
   mengirimnya) — teks tersimpan = title + authors + year + DOI + URL. */
function paperText(p: Paper): string {
  const lines = [
    `Title: ${p.title}`,
    p.authors.length ? `Authors: ${p.authors.join(", ")}` : null,
    p.year ? `Year: ${p.year}` : null,
    p.doi ? `DOI: ${p.doi}` : null,
    p.source_url ? `URL: ${p.source_url}` : null,
  ].filter(Boolean);
  return lines.join("\n");
}

export default function SearchPage() {
  const { t } = useLang();
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<Paper[] | null>(null);
  const [lastQuery, setLastQuery] = useState("");

  // Save-to-workspace state (wave10)
  const [savingId, setSavingId] = useState<string | null>(null);
  const [pickerFor, setPickerFor] = useState<Paper | null>(null);
  const [wsList, setWsList] = useState<WsWorkspace[]>([]);
  const [projectList, setProjectList] = useState<WsProject[]>([]);
  const [saved, setSaved] = useState<{ pid: string; wid: string; title: string } | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  // muat workspaces + project sekali saat user membuka picker (lazy, hemat fetch)
  useEffect(() => {
    if (!pickerFor) return;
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
  }, [pickerFor]);

  const saveTo = async (pid: string, wid: string) => {
    if (!pickerFor) return;
    setSavingId(pickerFor.id);
    setSaveError(null);
    try {
      const r: PaperSaveResult = await savePaperToProject(pid, {
        title: pickerFor.title,
        text: paperText(pickerFor),
        authors: pickerFor.authors,
        year: pickerFor.year ?? undefined,
        url: pickerFor.source_url ?? (pickerFor.doi ? `https://doi.org/${pickerFor.doi}` : undefined),
      });
      setSaved({ pid, wid, title: r.paper.title });
      setPickerFor(null);
    } catch (e) {
      setSaveError(e instanceof ApiError ? e.message : t("search.saveErr"));
    } finally {
      setSavingId(null);
    }
  };

  const run = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setLastQuery(query);
    try {
      const res: SearchResponse = await searchPapers(query);
      setResults(res.results);
      res.results.forEach((p) =>
        window.localStorage.setItem(`studex-paper-${p.id}`, JSON.stringify(p)),
      );
    } catch {
      setError(t("search.error"));
      setResults(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <PageShell>
      <PageHead eyebrow={t("v2.eyebrow.search")} title={t("tool.journal")} lead={t("search.lead")} />

      <form
        className="flex flex-col gap-2 min-[600px]:flex-row"
        onSubmit={(e) => {
          e.preventDefault();
          run();
        }}
      >
        <label className="v2-label min-[600px]:flex-1">
          <span className="sr-only">{t("search.placeholder")}</span>
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("search.placeholder")}
            className="v2-input"
          />
        </label>
        <button type="submit" disabled={loading} className="v2-btn">
          {t("search.button")}
        </button>
      </form>

      {loading && <SkeletonRows n={3} label={t("search.loading")} />}

      {error && !loading && <ErrorBlock message={error} onRetry={run} retryLabel={t("search.retry")} />}

      {results && results.length === 0 && !error && (
        <div className="v2-empty p-6">
          <p className="text-[14px] text-[#3F3E38]">{t("search.empty")}</p>
        </div>
      )}

      {results && results.length > 0 && (
        <div className="flex flex-col gap-4">
          <p className="v2-meta">
            {t("search.results")} &ldquo;{lastQuery}&rdquo;
          </p>
          <div className="v2-card v2-rows overflow-hidden">
            {results.map((paper) => (
              <article key={paper.id} className="flex flex-col gap-3 px-5 py-4">
                <a
                  href={`/search/${encodeURIComponent(paper.id)}`}
                  className="v2-focus font-serif text-[20px] leading-tight text-[#1A1A18] hover:underline"
                >
                  {paper.title}
                </a>
                <p className="v2-meta">
                  {paper.authors.join(", ")} · {paper.year} · {paper.citation_count} {t("paper.citations")}
                </p>
                <CredibilityBadge paper={paper} />
                <button
                  type="button"
                  onClick={() => { setSaved(null); setSaveError(null); setPickerFor(pickerFor?.id === paper.id ? null : paper); }}
                  aria-expanded={pickerFor?.id === paper.id}
                  className="v2-btn-secondary w-fit"
                >
                  {t("search.save")}
                </button>
                {pickerFor?.id === paper.id && (
                  <div className="v2-empty p-4" role="group" aria-label={t("search.chooseProject")}>
                    {projectList.length === 0 ? (
                      <p className="text-[14px] text-[#3F3E38]">
                        {t("search.noProjects")}{" "}
                        <Link href="/workspace" className="v2-link">
                          {t("search.createInWs")}
                        </Link>
                      </p>
                    ) : (
                      <ul className="flex flex-col gap-1">
                        {projectList.map((p) => (
                          <li key={p.id}>
                            <button
                              type="button"
                              disabled={savingId !== null}
                              onClick={() => { const w = wsList.find((w) => w.id === (p as WsProject & { workspace: string }).workspace); if (w) void saveTo(p.id, w.id); }}
                              className="v2-focus w-full cursor-pointer rounded-[4px] px-2 py-1.5 text-left text-[14px] transition-colors duration-[120ms] hover:bg-[#ECEBE4] disabled:cursor-not-allowed disabled:opacity-50"
                            >
                              {p.name}{" "}
                              <span className="v2-meta">
                                (
                                {wsList.find((w) => w.id === (p as WsProject & { workspace: string }).workspace)?.name ??
                                  t("search.wsFallback")}
                                )
                              </span>
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>
          {saved && (
            <p role="status" className="v2-ok px-4 py-3 text-[14px]">
              {fmt(t("search.savedMsg"), { title: saved.title })}{" "}
              <Link href={`/workspace/${saved.wid}/project/${saved.pid}`} className="v2-link">
                {t("search.openProject")}
              </Link>
            </p>
          )}
          {saveError && (
            <p role="alert" className="v2-error px-4 py-3 text-[14px]">
              {saveError}
            </p>
          )}
        </div>
      )}
    </PageShell>
  );
}
