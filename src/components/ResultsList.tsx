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

const TIER_STYLE: Record<Tier, string> = {
  High: "border-good/40 bg-goodsoft text-good",
  Medium: "border-warn/40 bg-warnsoft text-warn",
  Low: "border-bad/40 bg-badsoft text-bad",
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
  if (!sb) return <p className="text-sm text-ink/70">{t("res.whyNone")}</p>;
  return (
    <div className="flex flex-col gap-3 text-sm">
      {isRetracted(j) && <p className="font-semibold text-bad">{t("res.whyRetracted")}</p>}
      <ul className="flex flex-col gap-3">
        {sb.breakdown.map((c) => (
          <li key={c.name} className="flex flex-col gap-1">
            <div className="flex items-baseline justify-between gap-2">
              <span className="font-medium">{COMPONENT_KEY[c.name] ? t(COMPONENT_KEY[c.name]) : c.name}</span>
              <span className="font-mono text-xs text-ink/70">
                {Math.round((c.points * c.weight) / 100)} / {c.weight}
              </span>
            </div>
            <div className="h-1 w-full bg-ink/10" role="presentation">
              <div className="h-1 bg-teal" style={{ width: `${Math.max(0, Math.min(100, c.points))}%` }} />
            </div>
            <ul className="list-disc pl-5 text-xs text-ink/70">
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
  const [notice, setNotice] = useState<{ tone: "ok" | "bad"; text: string } | null>(null);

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
        setNotice({ tone: "bad", text: e instanceof ApiError ? e.message : t("res.loadProjectsFail") });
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
    setNotice({
      tone: fail ? "bad" : "ok",
      text: fmt(t(fail ? "res.savedPartial" : "res.saved"), { ok, fail, project: p.name }),
    });
    if (!fail) setSelected(new Set());
  };

  const copy = async (text: string, msg: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setNotice({ tone: "ok", text: msg });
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
      setNotice({ tone: ok ? "ok" : "bad", text: ok ? msg : t("res.copyFail") });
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

  const sel = "field-input !min-h-[40px] !py-1 text-sm";

  return (
    <div className="flex flex-col gap-4">
      {/* Filters */}
      <form
        className="grid grid-cols-2 gap-3 border border-ink/10 bg-white p-4 md:grid-cols-4 xl:grid-cols-7"
        aria-label={t("res.filters")}
        onSubmit={(e) => e.preventDefault()}
      >
        <label className="field-label">
          {t("res.yearFrom")}
          <input type="number" inputMode="numeric" className={sel} value={filters.yearMin ?? ""}
            onChange={(e) => setF({ yearMin: e.target.value ? Number(e.target.value) : null })} />
        </label>
        <label className="field-label">
          {t("res.yearTo")}
          <input type="number" inputMode="numeric" className={sel} value={filters.yearMax ?? ""}
            onChange={(e) => setF({ yearMax: e.target.value ? Number(e.target.value) : null })} />
        </label>
        <label className="field-label">
          {t("res.tier")}
          <select className={sel} value={filters.tier} onChange={(e) => setF({ tier: e.target.value as Filters["tier"] })}>
            <option value="">{t("res.all")}</option>
            <option value="High">{t("res.tier.High")}</option>
            <option value="Medium">{t("res.tier.Medium")}</option>
            <option value="Low">{t("res.tier.Low")}</option>
          </select>
        </label>
        <label className="field-label">
          {t("res.docType")}
          <select className={sel} value={filters.docType} onChange={(e) => setF({ docType: e.target.value })}>
            <option value="">{t("res.all")}</option>
            {docTypes.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <label className="field-label">
          {t("res.language")}
          <select className={sel} value={filters.language} onChange={(e) => setF({ language: e.target.value })}>
            <option value="">{t("res.all")}</option>
            {languages.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <div className="flex flex-col justify-end gap-2 text-sm">
          <label className="flex min-h-[40px] items-center gap-2">
            <input type="checkbox" checked={filters.openAccess} onChange={(e) => setF({ openAccess: e.target.checked })} />
            {t("res.openAccess")}
          </label>
        </div>
        <div className="flex flex-col justify-end gap-2 text-sm">
          <label className="flex min-h-[40px] items-center gap-2">
            <input type="checkbox" checked={filters.showRetracted} onChange={(e) => setF({ showRetracted: e.target.checked })} />
            {fmt(t("res.showRetracted"), { n: hiddenCount })}
          </label>
        </div>
      </form>

      {/* Toolbar: count, page size, bulk */}
      <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
        <p role="status" aria-live="polite" className="text-ink/70">
          {fmt(t("res.count"), { n: filtered.length, total: pool.length })} · {t("res.sortedBy")}
        </p>
        <label className="flex items-center gap-2">
          {t("res.pageSize")}
          <select className={sel} value={size} onChange={(e) => { setSize(Number(e.target.value)); setPage(1); }}>
            {PAGE_SIZES.map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
      </div>

      <div className="flex flex-wrap items-center gap-3 border border-ink/10 bg-white px-4 py-2 text-sm">
        <label className="flex min-h-[40px] items-center gap-2">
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
        <span className="text-ink/70">{fmt(t("res.selected"), { n: selIds.length })}</span>
        <button type="button" className="btn-secondary !min-h-[40px]" disabled={selIds.length === 0}
          onClick={() => { setNotice(null); setPickTarget(selIds); }}>
          {t("res.bulkAdd")}
        </button>
        <button type="button" className="btn-secondary !min-h-[40px]" disabled={selIds.length === 0}
          onClick={() => copy(selIds.map((id) => citeApa(byId.get(id)!)).join("\n\n"), fmt(t("res.copied"), { n: selIds.length }))}>
          {t("res.bulkCite")}
        </button>
        <button type="button" className="btn-secondary !min-h-[40px]" disabled={selIds.length === 0}
          onClick={() => setSelected(new Set())}>
          {t("res.clear")}
        </button>
      </div>

      {notice && (
        <p
          role={notice.tone === "bad" ? "alert" : "status"}
          className={`border px-4 py-3 text-sm ${notice.tone === "bad" ? "border-bad/40 bg-badsoft text-bad" : "border-teal/40 bg-teal-soft text-teal-hover"}`}
        >
          {notice.text}
        </p>
      )}

      {pickTarget && (
        <div role="group" aria-label={t("res.pickProject")} className="border border-ink/20 bg-white p-4 text-sm">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="font-semibold">{fmt(t("res.pickProjectN"), { n: pickTarget.length })}</h3>
            <button type="button" className="text-ink/70 underline" onClick={() => setPickTarget(null)}>{t("res.cancel")}</button>
          </div>
          {projects === null ? (
            <p role="status">{t("common.loading")}</p>
          ) : projects.length === 0 ? (
            <p className="text-ink/70">
              {t("res.noProjects")}{" "}
              <Link href="/workspace" className="font-medium text-teal-hover hover:underline">{t("res.createInWorkspace")}</Link>
            </p>
          ) : (
            <ul className="flex flex-col gap-1">
              {projects.map((p) => (
                <li key={p.id}>
                  <button type="button" disabled={saving} onClick={() => void saveTo(p)}
                    className="min-h-[44px] w-full px-2 py-1.5 text-left hover:bg-teal-soft disabled:opacity-50">
                    {p.name} <span className="text-xs text-ink/60">({p.wname})</span>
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
        <p className="border border-ink/10 bg-white p-4 text-sm text-ink/70">{t("res.empty")}</p>
      ) : (
        <ol className="flex flex-col gap-3">
          {paged.items.map((j) => {
            const tier = tierOf(j);
            const retracted = isRetracted(j);
            const oa = oaLink(j);
            const panelId = `why-${j.id}`;
            return (
              <li key={j.id} id={`journal-${j.id}`}
                className={`flex gap-3 border bg-white p-4 ${retracted ? "border-bad/40" : "border-ink/10"}`}>
                <input type="checkbox" className="mt-1.5 h-4 w-4 shrink-0" checked={selected.has(j.id)}
                  onChange={() => toggle(j.id)} aria-label={fmt(t("res.select"), { title: j.title })} />
                <div className="flex min-w-0 flex-1 flex-col gap-2">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <h3 className={`min-w-0 break-words font-serif text-base font-semibold ${retracted ? "line-through decoration-bad/60" : ""}`}>
                      {j.source_url ? (
                        <a href={j.source_url} target="_blank" rel="noopener noreferrer" className="hover:underline">{j.title}</a>
                      ) : j.title}
                    </h3>
                    <div className="flex flex-wrap items-center gap-2">
                      {retracted && (
                        <span className="rounded bg-bad px-2 py-1 text-xs font-bold text-white">{t("paper.retracted")}</span>
                      )}
                      <span className={`inline-flex items-center rounded border px-2 py-1 text-xs font-semibold ${TIER_STYLE[tier]}`}>
                        {t(`res.tier.${tier}`)} · <span className="ml-1 font-mono">{scoreOf(j)}</span>
                      </span>
                    </div>
                  </div>
                  <p className="text-sm text-ink/70">
                    {j.authors.slice(0, 4).join(", ")}{j.authors.length > 4 ? " et al." : ""}
                    {j.journal ? ` · ${j.journal}` : ""} · {j.year ?? "—"} · {j.citation_count} {t("paper.citations")}
                    {j.doc_type ? ` · ${j.doc_type}` : ""}
                  </p>
                  <div className="flex flex-wrap items-center gap-2 text-sm">
                    {oa ? (
                      <a href={oa} target="_blank" rel="noopener noreferrer"
                        className="inline-flex min-h-[40px] items-center border border-teal/40 px-3 font-medium text-teal-hover hover:bg-teal-soft">
                        {t("res.oaPdf")}
                      </a>
                    ) : (
                      <span className="text-xs text-ink/60">{t("res.noOa")}</span>
                    )}
                    <button type="button" className="btn-secondary !min-h-[40px]"
                      onClick={() => { setNotice(null); setPickTarget([j.id]); }}>
                      {t("res.addLibrary")}
                    </button>
                    <button type="button" className="btn-secondary !min-h-[40px]"
                      onClick={() => copy(citeApa(j), t("res.copied1"))}>
                      {t("res.cite")}
                    </button>
                    <button type="button" className="min-h-[40px] px-2 font-medium text-teal-hover underline"
                      aria-expanded={open === j.id} aria-controls={panelId}
                      onClick={() => setOpen(open === j.id ? null : j.id)}>
                      {t("res.why")}
                    </button>
                  </div>
                  {open === j.id && (
                    <div id={panelId} role="region" aria-label={t("res.why")} className="border-t border-ink/10 pt-3">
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
        <nav aria-label={t("res.pagination")} className="flex items-center justify-between gap-3 text-sm">
          <button type="button" className="btn-secondary" disabled={paged.page <= 1} onClick={() => setPage(paged.page - 1)}>
            {t("res.prev")}
          </button>
          <span>{fmt(t("res.pageOf"), { p: paged.page, n: paged.pages })}</span>
          <button type="button" className="btn-secondary" disabled={paged.page >= paged.pages} onClick={() => setPage(paged.page + 1)}>
            {t("res.next")}
          </button>
        </nav>
      )}
    </div>
  );
}
