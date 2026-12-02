"use client";
// W14 F7 — synthesis & export: bulk select papers Library, generate thematic
// literature review + comparison table + research-gap, export citations
// (APA 7/IEEE/Harvard/BibTeX/RIS) via blob download. Draf berlabel AI-assisted.
// RUN_ID=3a54f0c2-e66d-4a65-a4a2-9de45c846b3b

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, getFiles } from "@/lib/api";
import type { WorkspaceFile } from "@/lib/api";
import {
  postLibraryCompare,
  postLibraryExport,
  postLibraryReview,
  postReferencesCheck,
} from "@/lib/research-ai";
import type { CompareResponse, RefCheckResult, ReviewResponse } from "@/lib/research-ai";
import { clearSession } from "@/lib/auth";
import { PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";

const STYLE_EXT: Record<string, string> = {
  apa7: "txt",
  ieee: "txt",
  harvard: "txt",
  bibtex: "bib",
  ris: "ris",
};

function downloadBlob(content: string, filename: string) {
  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

type Phase = "idle" | "loading" | "ok" | "error";
type CmpStyle = "apa7" | "ieee" | "harvard";

const DOI_RE = /10\.\d{4,9}\/[^\s"<>]+/i;
const BADGE_TONE = { verified: "ok", missing: "bad", error: "warn" } as const;

export default function SynthesisPage() {
  const { t } = useLang();
  const [papers, setPapers] = useState<WorkspaceFile[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [topic, setTopic] = useState("");
  const [phase, setPhase] = useState<Phase>("idle");
  const [result, setResult] = useState<ReviewResponse | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // F7b compare
  const [cmpStyle, setCmpStyle] = useState<CmpStyle>("apa7");
  const [cmpPhase, setCmpPhase] = useState<Phase>("idle");
  const [cmp, setCmp] = useState<CompareResponse | null>(null);
  // F7d DOI check
  const [doiPhase, setDoiPhase] = useState<Phase>("idle");
  const [doiRes, setDoiRes] = useState<RefCheckResult[] | null>(null);
  const [doiNone, setDoiNone] = useState(0);

  const load = useCallback(() => {
    setLoadError(null);
    getFiles()
      .then((r) => setPapers(r.files.filter((f) => f.source === "search_saved")))
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          window.location.href = "/login";
          return;
        }
        setLoadError(t("lib.errLoad"));
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(load, [load]);

  const toggle = (id: string) =>
    setSelected((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });

  const allIds = (papers ?? []).map((p) => p.id);
  const allSel = papers && allIds.length > 0 && allIds.every((id) => selected.has(id));

  const selList = (papers ?? []).filter((p) => selected.has(p.id));
  const canRun = selected.size >= 2 && topic.trim().length > 0 && phase !== "loading";

  const generate = async () => {
    if (!canRun) return;
    setPhase("loading");
    setRunError(null);
    setResult(null);
    setNotice(null);
    try {
      const r = await postLibraryReview(Array.from(selected), topic.trim(), "apa7");
      setResult(r);
      setPhase("ok");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setRunError(t("w14.f7.err"));
      setPhase("error");
    }
  };

  const compare = async () => {
    if (selected.size < 2 || cmpPhase === "loading") return;
    setCmpPhase("loading");
    setCmp(null);
    try {
      setCmp(await postLibraryCompare(Array.from(selected), cmpStyle));
      setCmpPhase("ok");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setCmpPhase("error");
    }
  };

  const checkDois = async () => {
    if (selected.size < 1 || doiPhase === "loading") return;
    setDoiPhase("loading");
    setDoiRes(null);
    try {
      // DOI diambil dari referensi apa7 backend (paper_url tidak diekspos di /files)
      const ex = await postLibraryExport(Array.from(selected), "apa7");
      const all = ex.references.map((r) => DOI_RE.exec(r)?.[0].replace(/[.,;]+$/, "").toLowerCase());
      const dois = Array.from(new Set(all.filter((d): d is string => !!d))).slice(0, 50);
      setDoiNone(all.length - all.filter(Boolean).length);
      if (dois.length === 0) {
        setDoiRes([]);
      } else {
        setDoiRes((await postReferencesCheck(dois)).results);
      }
      setDoiPhase("ok");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setDoiPhase("error");
    }
  };

  const exportCitations = async (style: string) => {
    if (selected.size < 1) return;
    setNotice(null);
    try {
      const r = await postLibraryExport(Array.from(selected), style as "apa7");
      const text = r.references.join(style === "bibtex" || style === "ris" ? "\n\n" : "\n");
      downloadBlob(text, `studex-citations-${style}.${STYLE_EXT[style] ?? "txt"}`);
      setNotice(fmt(t("w14.f7.exported"), { n: r.references.length }));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setRunError(t("w14.f7.errExport"));
    }
  };

  return (
    <PageShell>
      <PageHead eyebrow={t("w14.f7.eyebrow")} title={t("w14.f7.title")} lead={t("w14.f7.lead")} />

      {papers === null && !loadError && <SkeletonRows n={3} label={t("lib.loading")} />}

      {loadError && (
        <div role="alert" className="v2-error px-5 py-4">
          <p className="text-[14px]">{loadError}</p>
          <button type="button" onClick={load} className="v2-btn-secondary mt-3">
            {t("v2.retry")}
          </button>
        </div>
      )}

      {papers && papers.length === 0 && (
        <div className="v2-empty flex flex-col items-start gap-3 p-6">
          <p className="v2-h3">{t("w14.f7.empty")}</p>
          <p className="max-w-[560px] text-[14px] text-[#3F3E38]">{t("w14.f7.emptyHint")}</p>
          <Link href="/search" className="v2-btn">
            {t("lib.searchLit")}
          </Link>
        </div>
      )}

      {papers && papers.length > 0 && (
        <>
          <section aria-labelledby="w14-f7-papers">
            <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
              <h2 id="w14-f7-papers" className="v2-eyebrow">
                {fmt(t("w14.f7.pick"), { n: selected.size })}
              </h2>
              <button
                type="button"
                className="v2-link"
                onClick={() =>
                  setSelected(allSel ? new Set() : new Set(allIds))
                }
              >
                {allSel ? t("w14.f7.deselectAll") : t("w14.f7.selectAll")}
              </button>
            </div>
            <ul className="v2-card v2-rows overflow-hidden">
              {papers.map((p) => (
                <li key={p.id} className="flex min-h-[56px] items-center gap-3 px-5 py-3">
                  <label className="flex min-h-[44px] flex-1 cursor-pointer items-center gap-3">
                    <input
                      type="checkbox"
                      checked={selected.has(p.id)}
                      onChange={() => toggle(p.id)}
                      aria-label={p.name}
                      className="h-[18px] w-[18px] accent-[#0E6F59]"
                    />
                    <span className="min-w-0">
                      <span className="block truncate font-serif text-[18px] leading-tight text-[#1A1A18]">
                        {p.name}
                      </span>
                      <span className="v2-meta">{t("lib.src.search_saved")}</span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="w14-f7-gen" className="v2-card flex flex-col gap-4 p-5">
            <h2 id="w14-f7-gen" className="v2-eyebrow">
              {t("w14.f7.generate")}
            </h2>
            <label htmlFor="w14-topic" className="v2-label">
              {t("w14.f7.topic")}
            </label>
            <input
              id="w14-topic"
              className="v2-input"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder={t("w14.f7.topicPlaceholder")}
            />
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                className="v2-btn"
                onClick={() => void generate()}
                disabled={!canRun}
              >
                {phase === "loading" ? t("w14.f7.generating") : t("w14.f7.generateBtn")}
              </button>
              <span className="v2-meta">
                {selected.size < 2 ? t("w14.f7.needTwo") : t("w14.f7.ready")}
              </span>
            </div>
            {runError && (
              <div role="alert" className="v2-error px-4 py-3">
                <p className="text-[14px]">{runError}</p>
              </div>
            )}
          </section>

          <section aria-labelledby="w14-f7-export" className="v2-card flex flex-col gap-4 p-5">
            <h2 id="w14-f7-export" className="v2-eyebrow">
              {t("w14.f7.exportEyebrow")}
            </h2>
            <div className="flex flex-wrap gap-2">
              {(["apa7", "ieee", "harvard", "bibtex", "ris"] as const).map((s) => (
                <button
                  key={s}
                  type="button"
                  className="v2-btn-secondary"
                  disabled={selected.size < 1}
                  onClick={() => void exportCitations(s)}
                >
                  {s.toUpperCase() === "APA7" ? "APA 7" : s.toUpperCase()}
                </button>
              ))}
            </div>
            {notice && <p className="v2-meta">{notice}</p>}
            {selected.size < 1 && <p className="v2-meta">{t("w14.f7.needOne")}</p>}
          </section>

          <section aria-labelledby="w14-f7-cmp" className="v2-card flex flex-col gap-4 p-5">
            <h2 id="w14-f7-cmp" className="v2-eyebrow">
              {t("w14.f7b.eyebrow")}
            </h2>
            <div className="flex flex-wrap items-center gap-3">
              <label htmlFor="w14-cmp-style" className="v2-label">
                {t("w14.f7b.style")}
              </label>
              <select
                id="w14-cmp-style"
                className="v2-input w-auto"
                value={cmpStyle}
                onChange={(e) => setCmpStyle(e.target.value as CmpStyle)}
              >
                <option value="apa7">APA 7</option>
                <option value="ieee">IEEE</option>
                <option value="harvard">Harvard</option>
              </select>
              <button
                type="button"
                className="v2-btn"
                disabled={selected.size < 2 || cmpPhase === "loading"}
                onClick={() => void compare()}
              >
                {cmpPhase === "loading" ? t("w14.f7b.loading") : t("w14.f7b.btn")}
              </button>
              {selected.size < 2 && <span className="v2-meta">{t("w14.f7b.needTwo")}</span>}
            </div>
            {cmpPhase === "loading" && (
              <div role="status" aria-busy="true" className="flex flex-col gap-2">
                <span className="v2-skeleton block h-[16px] w-[85%]" />
                <span className="v2-skeleton block h-[16px] w-[60%]" />
                <span className="sr-only">{t("w14.f7b.loading")}</span>
              </div>
            )}
            {cmpPhase === "error" && (
              <div role="alert" className="v2-error px-4 py-3">
                <p className="text-[14px]">{t("w14.f7b.err")}</p>
              </div>
            )}
            {cmpPhase === "ok" && cmp && cmp.rows.length === 0 && (
              <p className="v2-meta">{t("w14.f7b.empty")}</p>
            )}
            {cmpPhase === "ok" && cmp && cmp.rows.length > 0 && (
              <div
                className="max-w-full overflow-x-auto rounded border border-[#E5E3DA]"
                tabIndex={0}
                role="region"
                aria-label={t("w14.f7b.eyebrow")}
              >
                <table className="w-full min-w-[960px] border-collapse text-left text-[13px] leading-[1.5] text-[#3F3E38]">
                  <thead>
                    <tr>
                      {cmp.columns.map((c) => (
                        <th key={c} scope="col" className="v2-eyebrow whitespace-nowrap border-b border-[#E5E3DA] px-3 py-2">
                          {t(`w14.f7b.col.${c}`)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {cmp.rows.map((r) => (
                      <tr key={r.paper_id ?? r.n} className="align-top">
                        {cmp.columns.map((c) => {
                          const v = (r as unknown as Record<string, unknown>)[c];
                          return (
                            <td key={c} className="border-b border-[#E5E3DA] px-3 py-3">
                              {v === null || v === undefined || v === "" ? "—" : String(v)}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section aria-labelledby="w14-f7-doi" className="v2-card flex flex-col gap-4 p-5">
            <h2 id="w14-f7-doi" className="v2-eyebrow">
              {t("w14.f7d.eyebrow")}
            </h2>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                className="v2-btn-secondary"
                disabled={selected.size < 1 || doiPhase === "loading"}
                onClick={() => void checkDois()}
              >
                {doiPhase === "loading" ? t("w14.f7d.loading") : t("w14.f7d.btn")}
              </button>
              {selected.size < 1 && <span className="v2-meta">{t("w14.f7.needOne")}</span>}
            </div>
            {doiPhase === "loading" && (
              <div role="status" aria-busy="true">
                <span className="v2-skeleton block h-[16px] w-[70%]" />
                <span className="sr-only">{t("w14.f7d.loading")}</span>
              </div>
            )}
            {doiPhase === "error" && (
              <div role="alert" className="v2-error px-4 py-3">
                <p className="text-[14px]">{t("w14.f7d.err")}</p>
              </div>
            )}
            {doiPhase === "ok" && doiRes && doiRes.length === 0 && (
              <p className="v2-meta">{t("w14.f7d.empty")}</p>
            )}
            {doiPhase === "ok" && doiRes && doiRes.length > 0 && (
              <ul className="v2-rows overflow-hidden rounded border border-[#E5E3DA]">
                {doiRes.map((d) => (
                  <li key={d.doi} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3">
                    <span className={`v2-badge v2-badge-${BADGE_TONE[d.status] ?? "warn"}`}>
                      {t(`w14.f7d.${d.status}`)}
                    </span>
                    <span className="min-w-0 break-all font-mono text-[13px] text-[#1A1A18]">{d.doi}</span>
                    {d.title && <span className="v2-meta min-w-0 basis-full">{d.title}</span>}
                  </li>
                ))}
              </ul>
            )}
            {doiPhase === "ok" && doiNone > 0 && (
              <p className="v2-meta">{fmt(t("w14.f7d.noDoi"), { n: doiNone })}</p>
            )}
          </section>

          {phase === "loading" && (
            <div role="status" aria-busy="true" className="v2-card v2-rows overflow-hidden">
              {Array.from({ length: 4 }, (_, i) => (
                <div key={i} className="flex flex-col gap-2 px-5 py-4">
                  <span className="v2-skeleton block h-[11px] w-[30%]" />
                  <span className="v2-skeleton block h-[16px] w-[85%]" />
                </div>
              ))}
              <span className="sr-only">{t("w14.f7.generating")}</span>
            </div>
          )}

          {result && phase === "ok" && (
            <div className="flex flex-col gap-8">
              <section aria-labelledby="w14-f7-review">
                <h2 id="w14-f7-review" className="v2-eyebrow mb-3">
                  {t("w14.f7.reviewEyebrow")}
                </h2>
                <div className="v2-card px-5 py-4">
                  <p className="whitespace-pre-wrap text-[14px] leading-[1.65] text-[#3F3E38]">
                    {result.review.replace(/\s*AI-assisted draft - review before use\s*/gi, "\n")}
                  </p>
                  <p className="v2-meta mt-4">{t("w14.f6.aiLabel")}</p>
                </div>
              </section>

              <section aria-labelledby="w14-f7-gap">
                <h2 id="w14-f7-gap" className="v2-eyebrow mb-3">
                  {t("w14.f7.gapEyebrow")}
                </h2>
                <div className="v2-card v2-rows overflow-hidden">
                  <div className="flex flex-wrap gap-4 px-5 py-4">
                    <span className="v2-meta">
                      {fmt(t("w14.f7.gapMeta"), {
                        n: result.research_gap.n_papers,
                        min: result.research_gap.year_min ?? "—",
                        max: result.research_gap.year_max ?? "—",
                      })}
                    </span>
                  </div>
                  {result.research_gap.stated_limitations.map((l) => (
                    <div key={l.n} className="flex flex-col gap-1 px-5 py-4">
                      <p className="font-serif text-[18px] leading-tight text-[#1A1A18]">
                        [{l.n}] {l.title}
                      </p>
                      <p className="text-[14px] leading-[1.5] text-[#3F3E38]">{l.limitation}</p>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          )}

          {selList.length > 0 && phase === "ok" && result && (
            <p className="v2-meta">{result.disclaimer}</p>
          )}
        </>
      )}
    </PageShell>
  );
}
