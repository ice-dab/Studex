"use client";
// RUN_ID=s1b-20261207-owl
// S1b #2: form riset terpandu (langkah pendek). POST research/run; type terkunci
// "full_scope_project". Validasi title di klien; error ramah tanpa pesan mentah BE.
import { useState } from "react";
import { useLang } from "@/i18n";
import { runProjectResearch, type SourcesPaper } from "@/lib/sourcesAdapter";
import { C, tr } from "./copy";

const FOCUS =
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";

export function GuidedResearchForm({
  wid,
  pid,
  onClose,
  onDone,
}: {
  wid: string;
  pid: string;
  onClose: () => void;
  onDone: (r: { count: number; papers: SourcesPaper[] }) => void;
}) {
  const { lang } = useLang();
  const t = (p: Parameters<typeof tr>[1]) => tr(lang, p);
  const [title, setTitle] = useState("");
  const [detail, setDetail] = useState("");
  const [method, setMethod] = useState("");
  const [fieldErr, setFieldErr] = useState(false);
  const [busy, setBusy] = useState(false);
  const [submitErr, setSubmitErr] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setFieldErr(true);
      return;
    }
    setFieldErr(false);
    setSubmitErr(false);
    setBusy(true);
    try {
      const r = await runProjectResearch(wid, pid, {
        title: title.trim(),
        detail_question: detail.trim() || undefined,
        method: method.trim() || undefined,
        type: "full_scope_project",
      });
      onDone({ count: r.count, papers: r.papers });
      setTitle("");
      setDetail("");
      setMethod("");
      onClose();
    } catch {
      setSubmitErr(true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form
      onSubmit={submit}
      noValidate
      data-testid="guided-research-form"
      className="flex flex-col gap-4 rounded-[var(--radius-md)] border border-[var(--line)] bg-[var(--surface)] p-4"
    >
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-[family-name:var(--font-serif-v2)] text-[20px] font-normal text-[var(--ink)]">
          {t(C.researchFormTitle)}
        </h3>
        <button
          type="button"
          onClick={onClose}
          aria-label={t(C.researchClose)}
          className={`flex min-h-[44px] min-w-[44px] items-center justify-center rounded-[var(--radius-sm)] px-2 text-[14px] text-[var(--muted)] hover:text-[var(--ink)] ${FOCUS}`}
        >
          {t(C.cancel)}
        </button>
      </div>

      <label className="v2-label">
        {t(C.researchTitle)}
        <input
          className="v2-input"
          data-testid="research-title"
          value={title}
          aria-invalid={fieldErr || undefined}
          aria-describedby={fieldErr ? "research-title-err" : undefined}
          maxLength={300}
          placeholder={t(C.researchTitlePh)}
          onChange={(e) => {
            setTitle(e.target.value);
            if (fieldErr) setFieldErr(false);
          }}
          autoFocus
        />
      </label>
      {fieldErr && (
        <p id="research-title-err" role="alert" className="v2-error -mt-2 px-3 py-2 text-[14px]">
          {t(C.researchTitleRequired)}
        </p>
      )}

      <label className="v2-label">
        {t(C.researchDetail)}
        <textarea
          className="v2-input min-h-[88px]"
          data-testid="research-detail"
          value={detail}
          maxLength={2000}
          placeholder={t(C.researchDetailPh)}
          onChange={(e) => setDetail(e.target.value)}
        />
      </label>

      <label className="v2-label">
        {t(C.researchMethod)}
        <input
          className="v2-input"
          data-testid="research-method"
          value={method}
          maxLength={2000}
          placeholder={t(C.researchMethodPh)}
          onChange={(e) => setMethod(e.target.value)}
        />
      </label>

      <fieldset className="flex flex-col gap-2">
        <legend className="v2-label mb-1">{t(C.researchType)}</legend>
        <label className="flex min-h-[44px] cursor-pointer items-center gap-3 rounded-[var(--radius-sm)] border border-[var(--accent)] bg-[var(--ok-bg)] px-3 py-2 text-[16px] text-[var(--ink)]">
          <input
            type="radio"
            name="research-type"
            value="full_scope_project"
            checked
            readOnly
            className="accent-[var(--accent)]"
          />
          {t(C.researchTypeFull)}
        </label>
      </fieldset>

      {submitErr && (
        <p role="alert" data-testid="research-error" className="v2-error px-3 py-2 text-[14px]">
          {t(C.researchFail)}
        </p>
      )}

      <button type="submit" className="v2-btn w-fit" disabled={busy} data-testid="research-submit">
        {busy ? t(C.researchRunning) : t(C.researchRun)}
      </button>
      {busy && (
        <p role="status" aria-live="polite" className="sr-only">
          {t(C.researchRunning)}
        </p>
      )}
    </form>
  );
}
