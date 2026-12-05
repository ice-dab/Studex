"use client";
// M8: pop-up pilihan target setelah upload (File Converter + Media Transcribe).
// Semua jenis target tampil dengan penjelasan; jenis sama dengan file DIBLOKIR (disabled + alasan).
// Server (GET /api/{convert|transcribe}/targets) mempersempit daftar; endpoint belum ada -> katalog FE.
import { useEffect, useId, useRef, useState } from "react";
import { useLang } from "@/i18n";
import { ApiError } from "@/lib/api";
import { getTargets } from "@/lib/workspace";
import { M, tr } from "./copy";
import { buildRows, extOf, firstOpen, type Kind, type TargetRow } from "./targets";

export function TargetDialog({
  open, kind, fileName, onPick, onCancel,
}: {
  open: boolean; kind: Kind; fileName: string; onPick: (ext: string) => void; onCancel: () => void;
}) {
  const { lang } = useLang();
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  const src = extOf(fileName);
  const [serverExts, setServerExts] = useState<string[] | null>(null);
  const [state, setState] = useState<"loading" | "ok" | "error">("loading");
  const [sel, setSel] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);

  useEffect(() => {
    if (!open || !src) return;
    let alive = true;
    setState("loading");
    getTargets(kind, src)
      .then((r) => { if (alive) { setServerExts(r ? r.targets.map((t) => t.ext) : null); setState("ok"); } })
      .catch((e) => { if (alive) { if (e instanceof ApiError && e.status === 422) { setServerExts([]); setState("ok"); } else setState("error"); } });
    return () => { alive = false; };
  }, [open, kind, src, nonce]);

  const rows: TargetRow[] = buildRows(kind, src, serverExts);
  useEffect(() => { if (state === "ok") setSel(firstOpen(rows)); }, [state, serverExts, src]); // eslint-disable-line react-hooks/exhaustive-deps

  const title = tr(lang, kind === "convert" ? M.convT : M.trT);
  const sub = tr(lang, kind === "convert" ? M.convSub : M.trSub);
  const go = tr(lang, kind === "convert" ? M.convert : M.transcribe);

  return (
    <dialog
      ref={ref} aria-labelledby={`${id}-t`} aria-describedby={`${id}-s`}
      onCancel={(e) => { e.preventDefault(); onCancel(); }}
      onClick={(e) => { if (e.target === ref.current) onCancel(); }}
      className="m-auto w-[min(520px,calc(100vw-32px))] rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-0 text-[var(--ink)] backdrop:bg-[#1A1A18]/40"
    >
      {open && (
        <div className="flex max-h-[calc(100dvh-48px)] flex-col gap-4 overflow-y-auto p-5">
          <div>
            <h2 id={`${id}-t`} className="font-[family-name:var(--font-serif-v2)] text-[22px] font-normal leading-tight">{title}</h2>
            <p id={`${id}-s`} className="mt-1 text-[16px] text-[var(--ink-2)] [overflow-wrap:anywhere]">{sub} <strong className="font-medium text-[var(--ink)]">{fileName}</strong></p>
          </div>

          {state === "loading" && (
            <div role="status" aria-busy="true" className="flex flex-col gap-2">
              {Array.from({ length: 4 }, (_, i) => <span key={i} className="v2-skeleton block h-[60px] w-full" />)}
              <span className="sr-only">{tr(lang, M.loadingTargets)}</span>
            </div>
          )}

          {state === "error" && (
            <div role="alert" className="v2-error flex flex-col items-start gap-3 px-4 py-3 text-[16px]">
              {tr(lang, M.targetsErr)}
              <button type="button" className="v2-btn-secondary" onClick={() => setNonce((n) => n + 1)}>{tr(lang, M.retry)}</button>
            </div>
          )}

          {state === "ok" && (
            <>
              {firstOpen(rows) === null && <p role="status" className="v2-empty px-4 py-3 text-[16px] text-[var(--ink-2)]">{tr(lang, M.targetsEmpty)}</p>}
              <fieldset className="flex flex-col gap-2">
                <legend className="sr-only">{title}</legend>
                {rows.map((r) => {
                  const blocked = r.reason !== null;
                  const on = sel === r.ext;
                  return (
                    <label
                      key={r.ext} data-blocked={blocked || undefined}
                      className={`flex min-h-[56px] items-start gap-3 rounded-[var(--radius-sm)] border px-3 py-2.5 ${blocked ? "cursor-not-allowed border-[var(--line-soft)] bg-[var(--bg)] opacity-70" : on ? "cursor-pointer border-[var(--accent)] bg-[var(--ok-bg)]" : "cursor-pointer border-[var(--line)] hover:border-[var(--ink)]"} focus-within:outline focus-within:outline-2 focus-within:outline-[var(--accent)]`}
                    >
                      <input type="radio" name={`${id}-target`} value={r.ext} checked={on} disabled={blocked} onChange={() => setSel(r.ext)} aria-label={r.label} className="mt-1.5 h-4 w-4 shrink-0 accent-[var(--accent)]" />
                      <span className="min-w-0 flex-1">
                        <span className="block text-[16px] font-medium text-[var(--ink)]">{r.label} <span className="font-mono text-[14px] font-normal text-[var(--muted)]">.{r.ext === "images" ? "png" : r.ext}</span></span>
                        <span className="block text-[16px] text-[var(--ink-2)]">{lang === "en" ? r.en : r.ms}</span>
                        {blocked && <span className="mt-0.5 block text-[14px] text-[var(--bad-fg)]">{tr(lang, r.reason === "same" ? M.sameType : M.noFrom)}</span>}
                      </span>
                    </label>
                  );
                })}
              </fieldset>
            </>
          )}

          <div className="flex flex-wrap justify-end gap-2">
            <button type="button" onClick={onCancel} className="v2-btn-secondary">{tr(lang, M.cancel)}</button>
            <button type="button" disabled={state !== "ok" || !sel} onClick={() => sel && onPick(sel)} className="v2-btn">{go}</button>
          </div>
        </div>
      )}
    </dialog>
  );
}
