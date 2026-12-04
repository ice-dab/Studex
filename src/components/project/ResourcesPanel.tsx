"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7c: panel kanan collapsible. Tab "Project Resources" (upload, Quick Resources, dokumen, info)
// | "Settings" (info workspace/proyek, read-only). Dropzone teks dari GET /api/filetypes.
import { useRef, useState } from "react";
import { V2Icon } from "@/components/dashboard-v2/icons";
import { useProject } from "./ProjectShell";
import { ASK_KINDS, formatSize, isInstructionDoc, lastUpdated, typesLabel, type Mode } from "./logic";
import type { useUploads } from "./useUploads";
import { C, tr, type Pair } from "./copy";

type Uploads = ReturnType<typeof useUploads>;
const FOCUS = "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";

export function ResourcesPanel({
  uploads, onClose, onQuick, inDialog,
}: {
  uploads: Uploads; onClose: () => void; onQuick: (p: { mode: Mode; text: string; docId?: string }) => void; inDialog?: boolean;
}) {
  const { lang, workspace, project, documents, error, reload } = useProject();
  const t = (p: Pair) => tr(lang, p);
  const [tab, setTab] = useState<"res" | "set">("res");
  const [drag, setDrag] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const { exts, maxMb, ready, busy, error: upErr, removingId, upload, remove } = uploads;
  const updated = lastUpdated(project?.created_at, (documents ?? []).map((d) => d.created_at));
  const when = updated ? new Date(updated).toLocaleDateString(lang === "en" ? "en-GB" : "ms-MY", { day: "numeric", month: "short", year: "numeric" }) : "-";

  const instr = (documents ?? []).filter(isInstructionDoc);
  const quick: { title: Pair; desc: Pair; run: () => void }[] = [
    { title: C.qRubric, desc: C.qRubricD, run: () => onQuick({ mode: "advisor", text: "" }) },
    { title: C.qGuide, desc: C.qGuideD, run: () => onQuick({ mode: "chat", text: t(C.qGuideQ) }) },
    { title: C.qOutline, desc: C.qOutlineD, run: () => onQuick({ mode: "chat", text: t(C.qOutlineQ) }) },
  ];

  return (
    <div className="flex h-full min-h-0 flex-col bg-[var(--bg)]">
      <div className="flex items-center gap-1 border-b border-[var(--line)] px-3 pt-3">
        <div role="tablist" aria-label={t(C.tabRes)} className="flex flex-1 gap-1">
          {([["res", C.tabRes], ["set", C.tabSet]] as ["res" | "set", Pair][]).map(([k, label]) => (
            <button
              key={k} role="tab" id={`pj-tab-${k}`} aria-selected={tab === k} aria-controls={`pj-tabpanel-${k}`} tabIndex={tab === k ? 0 : -1}
              onClick={() => setTab(k)}
              onKeyDown={(e) => { if (e.key === "ArrowRight" || e.key === "ArrowLeft") setTab(tab === "res" ? "set" : "res"); }}
              className={`min-h-[44px] flex-1 border-b-2 px-2 text-[16px] ${tab === k ? "border-[var(--accent)] font-medium text-[var(--ink)]" : "border-transparent text-[var(--muted)] hover:text-[var(--ink)]"} ${FOCUS}`}
            >{t(label)}</button>
          ))}
        </div>
        <button type="button" onClick={onClose} aria-label={t(C.closePanel)} className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-sm)] text-[var(--ink)] hover:bg-[var(--hover)] ${FOCUS}`}>
          <V2Icon name="x" size={18} strokeWidth={1.8} />
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto">
        {tab === "res" ? (
          <div role="tabpanel" id="pj-tabpanel-res" aria-labelledby="pj-tab-res" className="flex flex-col gap-6 p-4">
            <section aria-labelledby="pj-up-h" className="flex flex-col gap-2">
              <h2 id="pj-up-h" className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">{t(C.upload)}</h2>
              <p className="text-[16px] text-[var(--ink-2)]">{t(C.uploadSub)}</p>
              <button
                type="button" disabled={busy} aria-describedby="pj-up-hint" onClick={() => inputRef.current?.click()}
                onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
                onDragLeave={() => setDrag(false)}
                onDrop={(e) => { e.preventDefault(); setDrag(false); void upload(e.dataTransfer.files); }}
                className={`flex min-h-[132px] w-full flex-col items-center justify-center gap-1 rounded-[var(--radius-md)] border border-dashed px-4 py-5 text-center transition-colors disabled:opacity-60 ${drag ? "border-[var(--accent)] bg-[var(--ok-bg)]" : "border-[var(--dashed)] bg-[var(--surface)] hover:border-[var(--ink)]"} ${FOCUS}`}
              >
                <span aria-hidden="true" className="text-[var(--accent)]"><V2Icon name="download" size={22} className="rotate-180" /></span>
                {busy ? (
                  <span role="status" className="text-[16px] font-medium text-[var(--ink)]">{t(C.uploading)}</span>
                ) : (
                  <>
                    <span className="text-[16px] font-medium text-[var(--ink)]">{t(C.drop1)}</span>
                    <span className="text-[16px] text-[var(--ink-2)]">{t(C.drop2)}</span>
                  </>
                )}
                {ready ? <span id="pj-up-hint" className="text-[14px] text-[var(--muted)]">{typesLabel(exts, maxMb)}</span> : <span id="pj-up-hint" className="v2-skeleton block h-4 w-40" />}
              </button>
              <input ref={inputRef} type="file" multiple accept={exts.map((e) => `.${e}`).join(",")} className="sr-only" tabIndex={-1} aria-hidden="true" onChange={(e) => { void upload(e.target.files); e.target.value = ""; }} />
              {upErr && <p role="alert" className="v2-error px-3 py-2 text-[16px]">{upErr}</p>}
            </section>

            <section aria-labelledby="pj-q-h" className="flex flex-col gap-2">
              <div>
                <h2 id="pj-q-h" className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">{t(C.quick)}</h2>
                <p className="text-[16px] text-[var(--ink-2)]">{t(C.quickSub)}</p>
              </div>
              {documents === null && !error && <span className="v2-skeleton block h-14 w-full" />}
              {documents !== null && instr.length > 0 && (
                <ul className="flex flex-col gap-2">
                  {instr.map((d) => (
                    <li key={d.id}>
                      <button
                        type="button"
                        onClick={() => onQuick(ASK_KINDS.some((k) => k === d.kind)
                          ? { mode: "assistant", text: t(C.qInstrQ), docId: d.id }
                          : { mode: "chat", text: t(C.qInstrQ) })}
                        className={`flex min-h-[56px] w-full items-center gap-3 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-left transition-colors hover:border-[var(--ink)] ${FOCUS}`}
                      >
                        <V2Icon name="book" size={18} strokeWidth={1.6} className="shrink-0 text-[var(--accent)]" />
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-[16px] font-medium text-[var(--ink)]">{d.name}</span>
                          <span className="block text-[14px] text-[var(--muted)]">{d.kind.toUpperCase()} · {formatSize(d.size_bytes)}</span>
                        </span>
                        <V2Icon name="arrowUpRight" size={16} className="shrink-0 text-[var(--muted)]" />
                        <span className="sr-only">{t(C.open)}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              {documents !== null && instr.length === 0 && (
                <>
                  <p className="text-[16px] text-[var(--ink-2)]">{t(C.quickSuggest)}</p>
                  <ul className="flex flex-col gap-2">
                    {quick.map((q) => (
                      <li key={q.title[0]}>
                        <button type="button" onClick={q.run} className={`flex min-h-[56px] w-full items-center gap-3 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-left transition-colors hover:border-[var(--ink)] ${FOCUS}`}>
                          <span className="min-w-0 flex-1">
                            <span className="block text-[16px] font-medium text-[var(--ink)]">{t(q.title)}</span>
                            <span className="block text-[14px] text-[var(--muted)]">{t(q.desc)}</span>
                          </span>
                          <V2Icon name="arrowUpRight" size={16} className="shrink-0 text-[var(--muted)]" />
                          <span className="sr-only">{t(C.open)}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </section>

            <section aria-labelledby="pj-d-h" className="flex flex-col gap-2">
              <h2 id="pj-d-h" className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">{t(C.docs)}{documents ? ` (${documents.length})` : ""}</h2>
              {documents === null && !error && (
                <div role="status" aria-busy="true" className="flex flex-col gap-2">
                  <span className="v2-skeleton block h-12 w-full" /><span className="v2-skeleton block h-12 w-full" />
                  <span className="sr-only">{t(C.loading)}</span>
                </div>
              )}
              {error && (
                <div role="alert" className="v2-error flex flex-col gap-2 px-3 py-3 text-[16px]">
                  {t(error === "notFound" ? C.notFound : C.loadErr)}
                  <button type="button" className="v2-btn-secondary w-fit" onClick={() => void reload()}>{t(C.retry)}</button>
                </div>
              )}
              {documents?.length === 0 && (
                <div className="v2-empty flex flex-col items-center gap-2 px-4 py-6 text-center">
                  <V2Icon name="book" size={28} strokeWidth={1.5} className="text-[var(--accent)]" />
                  <p className="text-[16px] font-medium text-[var(--ink)]">{t(C.docsEmptyT)}</p>
                  <p className="text-[16px] text-[var(--ink-2)]">{t(C.docsEmptyB)}</p>
                </div>
              )}
              {!!documents?.length && (
                <ul className="flex flex-col gap-2">
                  {documents.map((d) => (
                    <li key={d.id} className="flex items-center gap-2 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] py-1 pl-3 pr-1">
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[16px] font-medium text-[var(--ink)]">{d.name}</span>
                        <span className="block text-[14px] text-[var(--muted)]">{d.kind.toUpperCase()} · {formatSize(d.size_bytes)}</span>
                      </span>
                      <button type="button" disabled={removingId === d.id} onClick={() => void remove(d)} aria-label={`${t(C.remove)} ${d.name}`} className={`flex h-11 min-w-[44px] shrink-0 items-center justify-center rounded-[var(--radius-sm)] px-2 text-[16px] text-[var(--bad-fg)] hover:bg-[var(--bad-bg)] disabled:opacity-50 ${FOCUS}`}>
                        {removingId === d.id ? t(C.removing) : t(C.remove)}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <InfoBlock lang={lang} wsName={workspace?.name} projName={project?.name} when={when} />
          </div>
        ) : (
          <div role="tabpanel" id="pj-tabpanel-set" aria-labelledby="pj-tab-set" className="flex flex-col gap-6 p-4">
            <section aria-labelledby="pj-s-h" className="flex flex-col gap-3">
              <h2 id="pj-s-h" className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">{t(C.wsDefaults)}</h2>
              {!workspace ? (
                <div role="status" aria-busy="true" className="flex flex-col gap-2"><span className="v2-skeleton block h-6 w-full" /><span className="v2-skeleton block h-6 w-[70%]" /><span className="sr-only">{t(C.loading)}</span></div>
              ) : (
                <dl className="flex flex-col gap-3 text-[16px]">
                  {([[C.citeStyle, workspace.citation_style], [C.outLang, workspace.output_language], [C.level, workspace.level], [C.field, workspace.field_of_study]] as [Pair, string | null][]).map(([k, v]) => (
                    <div key={k[0]} className="flex flex-col"><dt className="text-[14px] text-[var(--muted)]">{t(k)}</dt><dd className="text-[var(--ink)]">{v || t(C.none)}</dd></div>
                  ))}
                </dl>
              )}
            </section>
            <InfoBlock lang={lang} wsName={workspace?.name} projName={project?.name} when={when} />
            {project && (
              <p className="text-[14px] text-[var(--muted)]">{project.document_count} {t(C.docCount)} · {project.ask_session_count} {t(C.sessionCount)}</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function InfoBlock({ lang, wsName, projName, when }: { lang: "en" | "ms"; wsName?: string; projName?: string; when: string }) {
  const t = (p: Pair) => tr(lang, p);
  return (
    <section aria-labelledby="pj-i-h" className="flex flex-col gap-2">
      <h2 id="pj-i-h" className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">{t(C.info)}</h2>
      <dl className="flex flex-col gap-2 text-[16px]">
        {([[C.workspace, wsName], [C.project, projName], [C.lastUpdated, when]] as [Pair, string | undefined][]).map(([k, v]) => (
          <div key={k[0]} className="flex items-baseline justify-between gap-3">
            <dt className="shrink-0 text-[var(--muted)]">{t(k)}</dt>
            <dd className="min-w-0 truncate text-right text-[var(--ink)]">{v ?? "…"}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
