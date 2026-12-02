"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { searchPapers } from "@/services/search";
import type { Paper, SearchResponse } from "@/lib/types";
import { CredibilityBadge } from "@/components/CredibilityBadge";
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
      .catch((e) => setSaveError(e instanceof ApiError ? e.message : "Could not load your projects."));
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
      setSaveError(e instanceof ApiError ? e.message : "Save failed. Please try again.");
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
    <section className="flex flex-col gap-6 py-8">
      <h1 className="text-2xl font-bold">{t("tool.journal")}</h1>
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          run();
        }}
      >
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t("search.placeholder")}
          className="flex-1 rounded border p-2"
          aria-label={t("search.placeholder")}
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded bg-blue-600 px-4 py-2 font-medium text-white disabled:opacity-50"
        >
          {t("search.button")}
        </button>
      </form>

      {loading && <p role="status">{t("search.loading")}</p>}

      {error && (
        <div role="alert" className="rounded border border-red-300 bg-red-50 p-4 text-red-700">
          <p>{error}</p>
          <button onClick={run} className="mt-2 rounded border p-2">
            {t("search.retry")}
          </button>
        </div>
      )}

      {results && results.length === 0 && !error && (
        <p role="status">{t("search.empty")}</p>
      )}

      {results && results.length > 0 && (
        <div className="flex flex-col gap-4">
          <p className="text-sm text-gray-600">
            {t("search.results")} &ldquo;{lastQuery}&rdquo;
          </p>
          {results.map((paper) => (
            <article key={paper.id} className="rounded border p-4">
              <a href={`/search/${encodeURIComponent(paper.id)}`} className="font-semibold hover:underline">
                {paper.title}
              </a>
              <p className="text-sm text-gray-600">
                {paper.authors.join(", ")} · {paper.year} · {paper.citation_count} {t("paper.citations")}
              </p>
              <CredibilityBadge paper={paper} />
              <button
                type="button"
                onClick={() => { setSaved(null); setSaveError(null); setPickerFor(pickerFor?.id === paper.id ? null : paper); }}
                aria-expanded={pickerFor?.id === paper.id}
                className="mt-2 rounded border border-teal/40 px-3 py-1.5 text-sm font-medium text-teal-hover hover:bg-teal-soft"
              >
                Save to workspace
              </button>
              {pickerFor?.id === paper.id && (
                <div className="mt-2 rounded border border-ink/20 bg-ink/5 p-3 text-sm" role="group" aria-label="Choose a project">
                  {projectList.length === 0 ? (
                    <p className="text-ink/70">
                      No projects yet. <Link href="/workspace" className="font-medium text-teal-hover hover:underline">Create one in Workspace</Link>
                    </p>
                  ) : (
                    <ul className="flex flex-col gap-1">
                      {projectList.map((p) => (
                        <li key={p.id}>
                          <button
                            type="button"
                            disabled={savingId !== null}
                            onClick={() => { const w = wsList.find((w) => w.id === (p as WsProject & { workspace: string }).workspace); if (w) void saveTo(p.id, w.id); }}
                            className="w-full rounded px-2 py-1.5 text-left hover:bg-teal-soft disabled:opacity-50"
                          >
                            {p.name} <span className="text-xs text-ink/60">({wsList.find((w) => w.id === (p as WsProject & { workspace: string }).workspace)?.name ?? "workspace"})</span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </article>
          ))}
          {saved && (
            <p role="status" className="rounded border border-teal/40 bg-teal-soft px-4 py-3 text-sm text-teal-hover">
              Saved “{saved.title}” to your project.{" "}
              <Link href={`/workspace/${saved.wid}/project/${saved.pid}`} className="font-medium hover:underline">
                Open project →
              </Link>
            </p>
          )}
          {saveError && (
            <p role="alert" className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
              {saveError}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
