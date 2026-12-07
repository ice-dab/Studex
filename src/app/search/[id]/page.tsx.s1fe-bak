"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { checkCredibility } from "@/services/credibility";
import { exportResults } from "@/services/export";
import type { CredibilityResult } from "@/lib/types";
import { CredibilityBadge } from "@/components/CredibilityBadge";

// ponytail: fetch detail by re-searching the last query from localStorage; real GET /paper/{id} comes with backend work.
export default function PaperDetailPage() {
  const { t } = useLang();
  const params = useParams<{ id: string }>();
  const id = decodeURIComponent(Array.isArray(params?.id) ? params.id[0] : (params?.id ?? ""));

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cred, setCred] = useState<CredibilityResult | null>(null);
  const [title, setTitle] = useState<string>("");
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    const paperJson = window.localStorage.getItem(`studex-paper-${id}`);
    if (!paperJson) {
      setLoading(false);
      setError(t("search.error"));
      return;
    }
    const paper = JSON.parse(paperJson) as {
      id: string;
      title: string;
      authors: string[];
      year: number;
      citation_count: number;
      is_retracted: boolean;
      doi: string | null;
      source_url: string | null;
    };
    setTitle(paper.title);
    checkCredibility(paper)
      .then(setCred)
      .catch(() => setError(t("search.error")))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const doExport = async (format: "md" | "pdf") => {
    setExporting(true);
    try {
      const res = await exportResults(format);
      if (format === "md") {
        const blob = new Blob([res.content], { type: "text/markdown" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = res.filename.endsWith(".md") ? res.filename : `${res.filename}.md`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch {
      setError(t("search.error"));
    } finally {
      setExporting(false);
    }
  };

  if (loading) {
    return (
      <section className="py-8">
        <p role="status">{t("common.loading")}</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="flex flex-col gap-4 py-8" role="alert">
        <p className="rounded border border-red-300 bg-red-50 p-4 text-red-700">{error}</p>
        <Link href="/search" className="rounded border p-2">
          {t("paper.back")}
        </Link>
      </section>
    );
  }

  return (
    <article className="flex flex-col gap-4 py-8">
      <Link href="/search" className="text-sm text-gray-600 hover:underline">
        &larr; {t("paper.back")}
      </Link>
      <h1 className="text-2xl font-bold">{title}</h1>

      {cred && (
        <div className="flex flex-col gap-2 rounded border p-4">
          <h2 className="font-semibold">{t("tool.credibility")}</h2>
          <CredibilityBadge
            paper={{
              id,
              title,
              authors: [],
              year: 0,
              citation_count: 0,
              is_retracted: false,
              doi: null,
              source_url: null,
              credibility: cred,
            }}
          />
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
            <dt className="font-medium">{t("paper.score")}</dt>
            <dd>{cred.score}</dd>
            <dt className="font-medium">{t("paper.citationBand")}</dt>
            <dd>{cred.citation_band}</dd>
            <dt className="font-medium">{t("paper.metadata")}</dt>
            <dd>{cred.metadata_complete ? "Yes" : "No"}</dd>
            <dt className="font-medium">{t("paper.predatoryFlags")}</dt>
            <dd>{cred.predatory_flags.length > 0 ? cred.predatory_flags.join(", ") : "—"}</dd>
          </dl>
          {cred.retracted && (
            <p className="rounded bg-red-600 p-2 font-bold text-white">{t("paper.retracted")}</p>
          )}
          <div>
            <h3 className="text-sm font-medium">{t("paper.narrative")}</h3>
            <p className="text-sm text-gray-700">{cred.narrative}</p>
          </div>
        </div>
      )}

      <div className="flex gap-2">
        <button
          onClick={() => doExport("md")}
          disabled={exporting}
          className="rounded bg-blue-600 px-4 py-2 font-medium text-white disabled:opacity-50"
        >
          {t("export.md")}
        </button>
        <button
          onClick={() => doExport("pdf")}
          disabled={exporting}
          className="rounded border px-4 py-2 font-medium disabled:opacity-50"
        >
          {t("export.pdf")}
        </button>
      </div>
      {exporting && <p role="status">{t("export.loading")}</p>}
    </article>
  );
}
