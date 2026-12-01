"use client";

import { useState } from "react";
import { useLang } from "@/i18n";
import { searchPapers } from "@/services/search";
import type { Paper, SearchResponse } from "@/lib/types";
import { CredibilityBadge } from "@/components/CredibilityBadge";

export default function SearchPage() {
  const { t } = useLang();
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<Paper[] | null>(null);
  const [lastQuery, setLastQuery] = useState("");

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
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
