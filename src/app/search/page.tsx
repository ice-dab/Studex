"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { searchPapers } from "@/services/search";
import { sortByCredibility, classifySaveError, looksIndonesianOrMalay } from "@/lib/saveResult";
import { useAutoDismiss } from "@/lib/notice";
import { ApiError } from "@/lib/api";
import type { Paper, SearchResponse } from "@/lib/types";
import { CredibilityBadge } from "@/components/CredibilityBadge";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { getWorkspaces, getProjects, savePaperToProject } from "@/lib/workspace";
import type { WsWorkspace, WsProject, PaperSaveResult } from "@/lib/workspace";

/* S1 W3 R3: deep-link ?q= dari bubble lit kosong (ChatPane /ask) → prefill
   input + auto-run. window.location dibaca sekali (halaman "use client" tanpa
   Suspense, useSearchParams perlu wrapper — overkill untuk satu param). */
function qFromLocation(): string {
  if (typeof window === "undefined") return "";
  return new URLSearchParams(window.location.search).get("q") ?? "";
}

const PAGE_SIZES = [25, 50, 100] as const;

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
  const [query, setQuery] = useState(qFromLocation);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<Paper[] | null>(null);
  const [lastQuery, setLastQuery] = useState("");

  // S1 F2: paging + urutan
  const [limit, setLimit] = useState<number>(25);
  const [sortBy, setSortBy] = useState<"relevance" | "credibility">("relevance");
  const [translatedQuery, setTranslatedQuery] = useState<string | null>(null);

  const shown = useMemo(
    () => (sortBy === "credibility" && results ? sortByCredibility(results) : results),
    [results, sortBy],
  );

  // Save-to-workspace state (wave10) + S1 B3-UI: notice auto-dismiss 4 dtk.
  const [savingId, setSavingId] = useState<string | null>(null);
  const [pickerFor, setPickerFor] = useState<Paper | null>(null);
  const [wsList, setWsList] = useState<WsWorkspace[]>([]);
  const [projectList, setProjectList] = useState<WsProject[]>([]);
  const saveNotice = useAutoDismiss(4000);
  const [savedProjectHref, setSavedProjectHref] = useState<string | null>(null);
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
      saveNotice.show(fmt(t("search.savedMsg"), { title: r.paper.title }));
      setSavedProjectHref(`/workspace/${wid}/project/${pid}`);
      setPickerFor(null);
    } catch (e) {
      // S1 B3-UI: 409 = sudah tersimpan → sukses di UI, BUKAN error.
      const out = e instanceof ApiError ? classifySaveError(e.status) : "error";
      if (out === "saved") {
        saveNotice.show(fmt(t("search.savedMsg"), { title: pickerFor.title }));
        setSavedProjectHref(`/workspace/${wid}/project/${pid}`);
        setPickerFor(null);
        return;
      }
      setSaveError(e instanceof ApiError ? e.message : t("search.saveErr"));
    } finally {
      setSavingId(null);
    }
  };

  const run = async (q?: string) => {
    const term = (q ?? query).trim();
    if (!term) return;
    setLoading(true);
    setError(null);
    setLastQuery(term);
    try {
      const res: SearchResponse = await searchPapers(term, limit);
      setResults(res.results);
      // S1 (kontrak): translated_query != query → chip "Dicari sebagai: …"
      setTranslatedQuery(res.translated_query && res.translated_query !== res.query ? res.translated_query : null);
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

  const loadingLabel = looksIndonesianOrMalay(query)
    ? t("search.loadingTranslate")
    : t("search.loading");

  // S1 W3 R3: deep-link ?q= → auto-run sekali setelah mount.
  const autoRan = useRef(false);
  useEffect(() => {
    if (autoRan.current) return;
    const q0 = qFromLocation();
    if (!q0) return;
    autoRan.current = true;
    run(q0);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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

      {/* S1 F2: selector paging 25/50/100 + toggle urutan Relevansi/Kredibilitas */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3" role="group" aria-label={t("search.sortLabel")}>
          <label className="v2-label !flex-row !items-center gap-2">
            <span className="v2-meta">{t("search.sortLabel")}</span>
            <select
              className="v2-input w-auto"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as "relevance" | "credibility")}
              aria-label={t("search.sortLabel")}
            >
              <option value="relevance">{t("search.sortRelevance")}</option>
              <option value="credibility">{t("search.sortCredibility")}</option>
            </select>
          </label>
        </div>
        <label className="v2-label !flex-row !items-center gap-2">
          <span className="v2-meta">{t("search.perPage")}</span>
          <select
            className="v2-input w-auto"
            value={limit}
            onChange={(e) => setLimit(Number(e.target.value))}
            aria-label={t("search.perPage")}
          >
            {PAGE_SIZES.map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
      </div>

      {loading && <SkeletonRows n={3} label={loadingLabel} />}

      {error && !loading && <ErrorBlock message={error} onRetry={() => run()} retryLabel={t("search.retry")} />}

      {results && results.length === 0 && !error && (
        <div className="v2-empty p-6">
          <p className="text-[14px] text-[#3F3E38]">{t("search.empty")}</p>
        </div>
      )}

      {shown && shown.length > 0 && (
        <div className="flex flex-col gap-4">
          <p className="v2-meta">
            {t("search.results")} &ldquo;{lastQuery}&rdquo;
            {/* S1 (kontrak): chip query hasil terjemahan BE. */}
            {translatedQuery && (
              <span className="v2-badge v2-badge-warn ml-2 align-middle" data-testid="translated-chip">
                {t("search.searchedAs")}: {translatedQuery}
              </span>
            )}
          </p>
          <div className="v2-card v2-rows overflow-hidden">
            {shown.map((paper) => (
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
                  onClick={() => { saveNotice.hide(); setSaveError(null); setPickerFor(pickerFor?.id === paper.id ? null : paper); }}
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
          {/* S1 B3-UI: banner save auto-dismiss 4 dtk. */}
          {saveNotice.notice && (
            <p role="status" data-testid="save-notice" className="v2-ok px-4 py-3 text-[14px]">
              {saveNotice.notice}{" "}
              {savedProjectHref && (
                <Link href={savedProjectHref} className="v2-link">
                  {t("search.openProject")}
                </Link>
              )}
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
