"use client";

// W13 F4: results list for a research run. Sort/filter/paginate client-side over TopicDetail.journals.
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { fmt, useLang } from "@/i18n";
import type { TopicJournal } from "@/lib/types";
import {
  EMPTY_FILTERS, PAGE_SIZES, applyFilters, citeApa, distinct, isRetracted, oaLink,
  paginate, scoreOf, tierOf,
} from "@/lib/results";
import type { Filters, Tier } from "@/lib/results";
import { ApiError, getProjects, getWorkspaces, savePaperToProject } from "@/lib/workspace";
import type { WsProject } from "@/lib/workspace";
import { useAutoDismiss } from "@/lib/notice";

const TIER_STYLE: Record<Tier, string> = {
  High: "v2-badge-ok",
  Medium: "v2-badge-warn",
  Low: "v2-badge-bad",
};

const COMPONENT_KEY: Record<string, string> = {
  citation_impact: "res.cmp.citation_impact",
  venue: "res.cmp.venue",
  doc_type: "res.cmp.doc_type",
  author: "res.cmp.author",
  recency: "res.cmp.recency",
  integrity: "res.cmp.integrity",
};

type PickerProject = WsProject & { wid: string; wname: string };

function paperText(j: TopicJournal): string {
  return [
    `Title: ${j.title}`,
    j.authors.length ? `Authors: ${j.authors.join(", ")}` : null,
    j.year ? `Year: ${j.year}` : null,
    j.doi ? `DOI: ${j.doi}` : null,
    j.source_url ? `URL: ${j.source_url}` : null,
  ].filter(Boolean).join("\n");
}

function WhyScore({ j }: { j: TopicJournal }) {
  const { t } = useLang();
  const sb = j.score_breakdown;
  if (!sb) return <p className="v2-body">{t("res.whyNone")}</p>;
  return (
    <div className="flex flex-col gap-3 text-sm">
      {isRetracted(j) && <p className="font-semibold text-[var(--bad-fg)]">{t("res.whyRetracted")}</p>}
      <ul className="flex flex-col gap-3">
        {sb.breakdown.map((c) => (
          <li key={c.name} className="flex flex-col gap-1">
            <div className="flex items-baseline justify-between gap-2">
              <span className="font-medium">{COMPONENT_KEY[c.name] ? t(COMPONENT_KEY[c.name]) : c.name}</span>
              <span className="v2-meta">
                {Math.round((c.points * c.weight) / 100)} / {c.weight}
              </span>
            </div>
            <div className="h-1 w-full bg-[var(--line-soft)]" role="presentation">
              <div className="h-1 bg-[var(--accent)]" style={{ width: `${Math.max(0, Math.min(100, c.points))}%` }} />
            </div>
            <ul className="v2-meta list-disc pl-5">
              {c.reasons.map((r, i) => <li key={i}>{r}</li>)}
            </ul>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ResultsList({ journals }: { journals: TopicJournal[] }) {
  const { t } = useLang();
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [size, setSize] = useState<number>(25);
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [open, setOpen] = useState<string | null>(null); // "Why this score?" panel
  // S1 B3-UI: notice auto-dismiss 4 dtk (tidak persist).
  const notice = useAutoDismiss(4000);
  const [noticeTone, setNoticeTone] = useState<"ok" | "bad">("ok");

  // Add to Library picker. target = ids to save once a project is chosen.
  const [pickTarget, setPickTarget] = useState<string[] | null>(null);
  const [projects, setProjects] = useState<PickerProject[] | null>(null);
  const [saving, setSaving] = useState(false);

  // discovery list: drop relevance-screened rows (not relevant to profile) unless retracted.
  const pool = useMemo(
    () => journals.filter((j) => j.prisma_stage !== "screened" || isRetracted(j)),
    [journals],
  );
  const hiddenCount = useMemo(() => pool.filter(isRetracted).length, [pool]);
  const filtered = useMemo(() => applyFilters(pool, filters), [pool, filters]);
  const paged = paginate(filtered, page, size);
  const docTypes = useMemo(() => distinct(pool, "doc_type"), [pool]);
  const languages = useMemo(() => distinct(pool, "language"), [pool]);
  const byId = useMemo(() => new Map(pool.map((j) => [j.id, j])), [pool]);

  const setF = (patch: Partial<Filters>) => {
    setFilters((f) => ({ ...f, ...patch }));
    setPage(1);
  };

  useEffect(() => {
    if (!pickTarget || projects) return;
    getWorkspaces()
      .then(async (r) => {
        const all: PickerProject[] = [];
        for (const w of r.workspaces) {
          const pr = await getProjects(w.id);
          all.push(...pr.projects.map((p) => ({ ...p, wid: w.id, wname: w.name })));
        }
        setProjects(all);
      })
      .catch((e) => {
        setProjects([]);
        setNoticeTone("bad");
        notice.show(e instanceof ApiError ? e.message : t("res.loadProjectsFail"));
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pickTarget]);

  const saveTo = async (p: PickerProject) => {
    if (!pickTarget) return;
    setSaving(true);
    let ok = 0;
    let fail = 0;
    for (const id of pickTarget) {
      const j = byId.get(id);
      if (!j) continue;
      try {
        await savePaperToProject(p.id, {
          title: j.title,
          text: paperText(j),
          authors: j.authors,
          year: j.year,
          venue: j.journal,
          url: j.source_url ?? (j.doi ? `https://doi.org/${j.doi}` : undefined),
        });
        ok++;
      } catch {
        fail++;
      }
    }
    setSaving(false);
    setPickTarget(null);
    setNoticeTone(fail ? "bad" : "ok");
    notice.show(fmt(t(fail ? "res.savedPartial" : "res.saved"), { ok, fail, project: p.name }));
    if (!fail) setSelected(new Set());
  };

  const copy = async (text: string, msg: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setNoticeTone("ok");
      notice.show(msg);
    } catch {
      // fallback for insecure context / unfocused document
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand("copy");
      document.body.removeChild(ta);
      setNoticeTone(ok ? "ok" : "bad");
      notice.show(ok ? msg : t("res.copyFail"));
    }
  };

  const toggle = (id: string) =>
    setSelected((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id); else n.add(id);
      return n;
    });
  const pageIds = paged.items.map((j) => j.id);
  const allOnPage = pageIds.length > 0 && pageIds.every((id) => selected.has(id));
  const selIds = Array.from(selected).filter((id) => byId.has(id));

  const sel = "v2-input";

  return (
    <div className="flex flex-col gap-4">
      {/* Filters */}
      <form
        className="v2-card grid grid-cols-2 gap-3 p-4 md:grid-cols-4 xl:grid-cols-7"
        aria-label={t("res.filters")}
        onSubmit={(e) => e.preventDefault()}
      >
        <label className="v2-label">
          {t("res.yearFrom")}
          <input type="number" inputMode="numeric" className={sel} value={filters.yearMin ?? ""}
            onChange={(e) => setF({ yearMin: e.target.value ? Number(e.target.value) : null })} />
        </label>
        <label className="v2-label">
          {t("res.yearTo")}
          <input type="number" inputMode="numeric" className={sel} value={filters.yearMax ?? ""}
            onChange={(e) => setF({ yearMax: e.target.value ? Number(e.target.value) : null })} />
        </label>
        <label className="v2-label">
          {t("res.tier")}
          <select className={sel} value={filters.tier} onChange={(e) => setF({ tier: e.target.value as Filters["tier"] })}>
            <option value="">{t("res.all")}</option>
            <option value="High">{t("res.tier.High")}</option>
            <option value="Medium">{t("res.tier.Medium")}</option>
            <option value="Low">{t("res.tier.Low")}</option>
          </select>
        </label>
        <label className="v2-label">
          {t("res.docType")}
          <select className={sel} value={filters.docType} onChange={(e) => setF({ docType: e.target.value })}>
            <option value="">{t("res.all")}</option>
            {docTypes.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <label className="v2-label">
          {t("res.language")}
          <select className={sel} value={filters.language} onChange={(e) => setF({ language: e.target.value })}>
            <option value="">{t("res.all")}</option>
            {languages.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <div className="flex flex-col justify-end gap-2 text-sm">
          <label className="flex min-h-[44px] items-center gap-2">
            <input type="checkbox" checked={filters.openAccess} onChange={(e) => setF({ openAccess: e.target.checked })} />
            {t("res.openAccess")}
          </label>
        </div>
        <div className="flex flex-col justify-end gap-2 text-sm">
          <label className="flex min-h-[44px] items-center gap-2">
            <input type="checkbox" checked={filters.showRetracted} onChange={(e) => setF({ showRetracted: e.target.checked })} />
            {fmt(t("res.showRetracted"), { n: hiddenCount })}
          </label>
        </div>
      </form>

      {/* Toolbar: count, page size, bulk */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p role="status" aria-live="polite" className="v2-meta">
          {fmt(t("res.count"), { n: filtered.length, total: pool.length })} · {t("res.sortedBy")}
        </p>
        <label className="v2-label !flex-row !items-center">
          {t("res.pageSize")}
          <select className={sel} value={size} onChange={(e) => { setSize(Number(e.target.value)); setPage(1); }}>
            {PAGE_SIZES.map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
      </div>

      <div className="v2-card flex flex-wrap items-center gap-3 px-4 py-2 text-[14px]">
        <label className="flex min-h-[44px] items-center gap-2">
          <input
            type="checkbox"
            checked={allOnPage}
            onChange={() =>
              setSelected((s) => {
                const n = new Set(s);
                pageIds.forEach((id) => (allOnPage ? n.delete(id) : n.add(id)));
                return n;
              })
            }
          />
          {t("res.selectPage")}
        </label>
        <span className="v2-meta">{fmt(t("res.selected"), { n: selIds.length })}</span>
        <button type="button" className="v2-btn-secondary" disabled={selIds.length === 0}
          onClick={() => { notice.hide(); setPickTarget(selIds); }}>
          {t("res.bulkAdd")}
        </button>
        <button type="button" className="v2-btn-secondary" disabled={selIds.length === 0}
          onClick={() => copy(selIds.map((id) => citeApa(byId.get(id)!)).join("\n\n"), fmt(t("res.copied"), { n: selIds.length }))}>
          {t("res.bulkCite")}
        </button>
        <button type="button" className="v2-btn-secondary" disabled={selIds.length === 0}
          onClick={() => setSelected(new Set())}>
          {t("res.clear")}
        </button>
      </div>

      {notice.notice && (
        <p
          role={noticeTone === "bad" ? "alert" : "status"}
          className={`px-4 py-3 text-[14px] ${noticeTone === "bad" ? "v2-error" : "v2-ok"}`}
        >
          {notice.notice}
        </p>
      )}

      {pickTarget && (
        <div role="group" aria-label={t("res.pickProject")} className="v2-card p-4 text-[14px]">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="v2-h3 !text-[18px]">{fmt(t("res.pickProjectN"), { n: pickTarget.length })}</h3>
            <button type="button" className="v2-link min-h-[44px]" onClick={() => setPickTarget(null)}>{t("res.cancel")}</button>
          </div>
          {projects === null ? (
            <p role="status">{t("common.loading")}</p>
          ) : projects.length === 0 ? (
            <p className="v2-body">
              {t("res.noProjects")}{" "}
              <Link href="/workspace" className="v2-link">{t("res.createInWorkspace")}</Link>
            </p>
          ) : (
            <ul className="flex flex-col gap-1">
              {projects.map((p) => (
                <li key={p.id}>
                  <button type="button" disabled={saving} onClick={() => void saveTo(p)}
                    className="min-h-[44px] w-full rounded-[8px] px-2 py-1.5 text-left transition-colors hover:bg-[var(--hover)] disabled:opacity-50">
                    {p.name} <span className="v2-meta">({p.wname})</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          {saving && <p role="status" className="mt-2">{t("res.saving")}</p>}
        </div>
      )}

      {/* Cards */}
      {paged.items.length === 0 ? (
        <p className="v2-empty p-6 v2-body">{t("res.empty")}</p>
      ) : (
        <ol className="flex flex-col gap-3">
          {paged.items.map((j) => {
            const tier = tierOf(j);
            const retracted = isRetracted(j);
            const oa = oaLink(j);
            const panelId = `why-${j.id}`;
            return (
              <li key={j.id} id={`journal-${j.id}`}
                className={`v2-card flex gap-3 p-5 ${retracted ? "!border-[var(--bad-border)]" : ""}`}>
                <span className="v2-hit mt-0"><input type="checkbox" className="v2-check" checked={selected.has(j.id)}
                  onChange={() => toggle(j.id)} aria-label={fmt(t("res.select"), { title: j.title })} /></span>
                <div className="flex min-w-0 flex-1 flex-col gap-2">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <h3 className={`min-w-0 break-words font-[family-name:var(--font-serif-v2)] text-[20px] font-normal leading-[1.25] ${retracted ? "line-through decoration-[var(--bad-fg)]" : ""}`}>
                      {j.source_url ? (
                        <a href={j.source_url} target="_blank" rel="noopener noreferrer" className="hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]">{j.title}</a>
                      ) : j.title}
                    </h3>
                    <div className="flex flex-wrap items-center gap-2">
                      {retracted && (
                        <span className="v2-badge v2-badge-bad">{t("paper.retracted")}</span>
                      )}
                      <span className={`v2-badge ${TIER_STYLE[tier]}`}>
                        {t(`res.tier.${tier}`)} · {scoreOf(j)}
                      </span>
                    </div>
                  </div>
                  <p className="v2-meta">
                    {j.authors.slice(0, 4).join(", ")}{j.authors.length > 4 ? " et al." : ""}
                    {j.journal ? ` · ${j.journal}` : ""} · {j.year ?? "—"} · {j.citation_count} {t("paper.citations")}
                    {j.doc_type ? ` · ${j.doc_type}` : ""}
                  </p>
                  <div className="flex flex-wrap items-center gap-2 text-[14px]">
                    {oa ? (
                      <a href={oa} target="_blank" rel="noopener noreferrer"
                        className="v2-btn-secondary !border-[var(--accent)] !text-[var(--accent)]">
                        {t("res.oaPdf")}
                      </a>
                    ) : (
                      <span className="v2-meta">{t("res.noOa")}</span>
                    )}
                    <button type="button" className="v2-btn-secondary"
                      onClick={() => { notice.hide(); setPickTarget([j.id]); }}>
                      {t("res.addLibrary")}
                    </button>
                    <button type="button" className="v2-btn-secondary"
                      onClick={() => copy(citeApa(j), t("res.copied1"))}>
                      {t("res.cite")}
                    </button>
                    <button type="button" className="v2-link min-h-[44px] px-2 underline"
                      aria-expanded={open === j.id} aria-controls={panelId}
                      onClick={() => setOpen(open === j.id ? null : j.id)}>
                      {t("res.why")}
                    </button>
                  </div>
                  {open === j.id && (
                    <div id={panelId} role="region" aria-label={t("res.why")} className="border-t border-[var(--line-soft)] pt-3">
                      <WhyScore j={j} />
                    </div>
                  )}
                </div>
              </li>
            );
          })}
        </ol>
      )}

      {/* Pagination */}
      {paged.pages > 1 && (
        <nav aria-label={t("res.pagination")} className="flex items-center justify-between gap-3 text-[14px]">
          <button type="button" className="v2-btn-secondary" disabled={paged.page <= 1} onClick={() => setPage(paged.page - 1)}>
            {t("res.prev")}
          </button>
          <span className="v2-meta">{fmt(t("res.pageOf"), { p: paged.page, n: paged.pages })}</span>
          <button type="button" className="v2-btn-secondary" disabled={paged.page >= paged.pages} onClick={() => setPage(paged.page + 1)}>
            {t("res.next")}
          </button>
        </nav>
      )}
    </div>
  );
}
