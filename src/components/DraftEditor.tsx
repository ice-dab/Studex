"use client";

import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, patchDraft } from "@/lib/api";
import { clearSession } from "@/lib/auth";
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
  const [saved, setSaved] = useState(false);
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
              className="mx-0.5 rounded bg-teal-soft px-1 text-xs font-semibold text-teal-hover hover:underline"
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
    setSaved(false);
    try {
      const updated = await patchDraft(draft.id, { sections: { [name]: buffer } });
      setSections(updated.sections);
      setEditing(null);
      setSaved(true);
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
      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="text-sm text-ink/70">{t("draft.markers")}</p>
        <label className="flex items-center gap-2 text-sm">
          {t("draft.style")}
          <select
            value={style}
            onChange={(e) => switchStyle(e.target.value as "ieee" | "apa")}
            disabled={busy}
            className="min-h-[44px] rounded border border-ink/30 bg-white px-2"
          >
            <option value="ieee">IEEE</option>
            <option value="apa">APA</option>
          </select>
        </label>
      </div>

      {saved && (
        <p role="status" className="rounded border border-good/40 bg-goodsoft px-3 py-2 text-sm text-good">
          {t("draft.saved")}
        </p>
      )}
      {error && (
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-3 py-2 text-bad">
          {error}
        </p>
      )}

      <div className="flex flex-col gap-4">
        {SECTIONS.map((name) => {
          const hasAnchor = name === "related_work" || name === "discussion" || name === "references";
          return (
            <section key={name} className="card p-4" aria-labelledby={`sec-${name}`}>
              <div className="mb-2 flex items-center justify-between gap-4">
                <h2 id={`sec-${name}`} className="font-serif font-semibold">
                  {SECTION_LABELS[name]}
                </h2>
                {name !== "references" && (
                  <>
                    {editing === name ? (
                      <span className="flex gap-2">
                        <button className="btn-secondary" onClick={() => setEditing(null)} disabled={busy}>
                          {t("draft.cancel")}
                        </button>
                        <button className="btn-primary" onClick={() => save(name)} disabled={busy}>
                          {busy ? t("draft.saving") : t("draft.save")}
                        </button>
                      </span>
                    ) : (
                      <button
                        className="btn-secondary"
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
                  className="field-input min-h-[160px] w-full font-serif"
                  value={buffer}
                  onChange={(e) => setBuffer(e.target.value)}
                  aria-label={SECTION_LABELS[name]}
                />
              ) : (
                <div className="text-sm leading-relaxed">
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

      <section aria-labelledby="cited-heading" className="flex flex-col gap-2">
        <h2 id="cited-heading" className="font-semibold">
          {t("draft.citation")}
        </h2>
        <ol className="flex flex-col gap-2">
          {citations.map((jid, i) => {
            const j = journals.find((x) => x.id === jid);
            return (
              <li key={jid} id={`journal-${jid}`} className="card p-4">
                <span className="mr-2 rounded bg-teal-soft px-2 py-1 text-xs font-semibold text-teal-hover">
                  [{i + 1}]
                </span>
                <span className="font-serif text-sm font-semibold">{j?.title ?? jid}</span>
                {j && (
                  <p className="mt-1 text-xs text-ink/70">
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
