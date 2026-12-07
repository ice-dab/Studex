"use client";

import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, patchDraft } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { useAutoDismiss } from "@/lib/notice";
import type { Draft, DraftSectionName, TopicJournal } from "@/lib/types";

const SECTIONS: DraftSectionName[] = [
  "abstract",
  "introduction",
  "related_work",
  "methodology",
  "results",
  "discussion",
  "references",
];

const SECTION_LABELS: Record<DraftSectionName, string> = {
  abstract: "Abstract",
  introduction: "Introduction",
  related_work: "Related Work",
  methodology: "Methodology",
  results: "Results",
  discussion: "Discussion",
  references: "References",
};

export function DraftEditor({ draft, journals }: { draft: Draft; journals: TopicJournal[] }) {
  const { t } = useLang();
  const [sections, setSections] = useState<Record<DraftSectionName, string>>(draft.sections);
  const [style, setStyle] = useState<"ieee" | "apa">(draft.style);
  const [editing, setEditing] = useState<DraftSectionName | null>(null);
  const [buffer, setBuffer] = useState("");
  const [busy, setBusy] = useState(false);
  // S1 B3-UI: "Saved" tidak lagi persist — auto-dismiss 4 dtk.
  const saved = useAutoDismiss(4000);
  const [error, setError] = useState<string | null>(null);

  const citations = draft.citations;
  const [nMarkerMap, setNMarkerMap] = useState<Map<number, TopicJournal>>(new Map());
  useEffect(() => {
    // [n] indexes the citations array; map once per draft/citations set.
    const m = new Map<number, TopicJournal>();
    citations.forEach((jid, i) => {
      const j = journals.find((x) => x.id === jid);
      if (j) m.set(i + 1, j);
    });
    setNMarkerMap(m);
  }, [draft.id, citations, journals]);

  const renderAnchors = (text: string) => {
    const parts = text.split(/(\[\d+\])/g);
    return parts.map((part, i) => {
      const m = part.match(/^\[(\d+)\]$/);
      if (m) {
        const j = nMarkerMap.get(Number(m[1]));
        if (j) {
          return (
            <a
              key={i}
              href={`#journal-${j.id}`}
              title={j.title}
              className="v2-marker"
            >
              {part}
            </a>
          );
        }
      }
      return <span key={i}>{part}</span>;
    });
  };

  const save = async (name: DraftSectionName) => {
    setBusy(true);
    setError(null);
    saved.hide();
    try {
      const updated = await patchDraft(draft.id, { sections: { [name]: buffer } });
      setSections(updated.sections);
      setEditing(null);
      saved.show(t("draft.saved"));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setError(t("draft.errGeneric"));
    } finally {
      setBusy(false);
    }
  };

  const switchStyle = async (s: "ieee" | "apa") => {
    if (s === style) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await patchDraft(draft.id, { style: s });
      setSections(updated.sections);
      setStyle(updated.style);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setError(t("draft.errGeneric"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <p className="v2-body max-w-[560px]">{t("draft.markers")}</p>
        <label className="v2-label">
          {t("draft.style")}
          <select
            value={style}
            onChange={(e) => switchStyle(e.target.value as "ieee" | "apa")}
            disabled={busy}
            className="v2-input w-auto"
          >
            <option value="ieee">IEEE</option>
            <option value="apa">APA</option>
          </select>
        </label>
      </div>

      {saved.notice && (
        <p role="status" className="v2-ok px-4 py-3 text-[14px]">
          {saved.notice}
        </p>
      )}
      {error && (
        <p role="alert" className="v2-error px-4 py-3 text-[14px]">
          {error}
        </p>
      )}

      <div className="flex flex-col gap-4">
        {SECTIONS.map((name) => {
          const hasAnchor = name === "related_work" || name === "discussion" || name === "references";
          return (
            <section key={name} className="v2-card p-5" aria-labelledby={`sec-${name}`}>
              <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                <h2 id={`sec-${name}`} className="v2-h3">
                  {SECTION_LABELS[name]}
                </h2>
                {name !== "references" && (
                  <>
                    {editing === name ? (
                      <span className="flex gap-2">
                        <button className="v2-btn-secondary" onClick={() => setEditing(null)} disabled={busy}>
                          {t("draft.cancel")}
                        </button>
                        <button className="v2-btn" onClick={() => save(name)} disabled={busy}>
                          {busy ? t("draft.saving") : t("draft.save")}
                        </button>
                      </span>
                    ) : (
                      <button
                        className="v2-btn-secondary"
                        onClick={() => {
                          setEditing(name);
                          setBuffer(sections[name] ?? "");
                        }}
                      >
                        {t("draft.edit")}
                      </button>
                    )}
                  </>
                )}
              </div>
              {editing === name ? (
                <textarea
                  className="v2-input font-[family-name:var(--font-serif-v2)] text-[16px]"
                  value={buffer}
                  onChange={(e) => setBuffer(e.target.value)}
                  aria-label={SECTION_LABELS[name]}
                />
              ) : (
                <div className="v2-body">
                  {hasAnchor ? (
                    renderAnchors(sections[name] ?? "")
                  ) : (
                    <p className="whitespace-pre-wrap">{sections[name] ?? ""}</p>
                  )}
                </div>
              )}
            </section>
          );
        })}
      </div>

      <section aria-labelledby="cited-heading" className="flex flex-col gap-3">
        <h2 id="cited-heading" className="v2-h2">
          {t("draft.citation")}
        </h2>
        <ol className="flex flex-col gap-2">
          {citations.map((jid, i) => {
            const j = journals.find((x) => x.id === jid);
            return (
              <li key={jid} id={`journal-${jid}`} className="v2-card min-w-0 scroll-mt-24 p-4 [overflow-wrap:anywhere] target:border-[var(--accent)]">
                <span className="v2-marker mr-2">
                  [{i + 1}]
                </span>
                <span className="font-[family-name:var(--font-serif-v2)] text-[17px]">{j?.title ?? jid}</span>
                {j && (
                  <p className="v2-meta mt-1.5">
                    {j.authors.slice(0, 4).join(", ")}
                    {j.authors.length > 4 ? " et al." : ""} · {j.year ?? "—"}
                    {j.doi ? ` · DOI: ${j.doi}` : ""}
                  </p>
                )}
              </li>
            );
          })}
        </ol>
      </section>
    </div>
  );
}
