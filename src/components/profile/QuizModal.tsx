"use client";
/* Kuis pasca-signup (W17). Modal NON-blocking: dashboard tetap di belakang, bisa ditutup/di-skip.
   6 pertanyaan (S1b #6: +nickname), semua skip-able (Skip per item + Skip all). Tutup (X/Esc) = Skip all.
   GET /api/me/onboarding saat mount; done=false -> buka. POST {skipped, answers} lalu tidak muncul lagi.
   Bisa dibuka lagi dari Settings via openQuiz(). Dipasang sekali di AppChrome. */
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { useT17, LEVEL_KEYS } from "@/i18n/w17";
import { AvatarField } from "./AvatarField";
import { QUIZ_EVENT } from "./quiz-bus";
import {
  QUIZ_KEYS, getMyProfile, getOnboarding, postOnboarding, setSharedProfile, useSharedProfile,
  type ProfilePatch,
} from "@/lib/profile";

type QKey = (typeof QUIZ_KEYS)[number];
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';
const today = () => new Date().toISOString().slice(0, 10);

export function QuizModal() {
  const { t } = useT17();
  const uid = useId();
  const { profile } = useSharedProfile();
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState(0);
  const [vals, setVals] = useState({ display_name: "", nickname: "", use_nickname: true, birth_date: "", education_level: "", field_of_study: "", personalize_ai: false });
  const [skipped, setSkipped] = useState<QKey[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const dlg = useRef<HTMLDivElement | null>(null);
  const checkedRef = useRef(false);

  const start = useCallback(async () => {
    try {
      const p = await getMyProfile();
      setSharedProfile(p);
      setVals({
        display_name: p.display_name ?? "", nickname: p.nickname ?? "",
        // BE: use_nickname None -> True (default tercentang).
        use_nickname: p.use_nickname !== false,
        birth_date: p.birth_date ?? "", education_level: p.education_level ?? "",
        field_of_study: p.field_of_study ?? "", personalize_ai: p.personalize_ai,
      });
    } catch { /* form kosong */ }
    setStep(0); setSkipped([]); setErr(null); setBusy(false); setOpen(true);
  }, []);

  // sekali per sesi chrome: done=false -> buka. Gagal fetch = diam (tidak memblokir apa pun).
  useEffect(() => {
    if (checkedRef.current) return;
    checkedRef.current = true;
    getOnboarding().then((o) => { if (!o.done) start(); }).catch(() => {});
  }, [start]);
  useEffect(() => {
    window.addEventListener(QUIZ_EVENT, start);
    return () => window.removeEventListener(QUIZ_EVENT, start);
  }, [start]);

  // fokus awal + trap + Esc
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    const id = window.setTimeout(() => dlg.current?.querySelector<HTMLElement>("[data-autofocus]")?.focus(), 30);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.preventDefault(); skipAllRef.current(); return; }
      if (e.key !== "Tab" || !dlg.current) return;
      const els = Array.from(dlg.current.querySelectorAll<HTMLElement>(FOCUSABLE));
      if (!els.length) return;
      const first = els[0], last = els[els.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    };
    window.addEventListener("keydown", onKey);
    return () => { window.clearTimeout(id); window.removeEventListener("keydown", onKey); prev?.focus?.(); };
  }, [open, step]);

  const current: QKey = QUIZ_KEYS[step];

  const answersFor = (skips: QKey[]): ProfilePatch => {
    const a: ProfilePatch = {};
    if (!skips.includes("display_name") && vals.display_name.trim()) a.display_name = vals.display_name.trim();
    // S1b #6: nickname dari kuis (maks 60, kosong -> tidak dikirim). Centang
    // "Mau AI ini memanggil nama ini?" = use_nickname true (default tercentang).
    if (!skips.includes("nickname") && vals.nickname.trim()) {
      a.nickname = vals.nickname.trim().slice(0, 60);
      if (vals.nickname.trim().length <= 60) a.use_nickname = vals.use_nickname;
    }
    if (!skips.includes("birth_date") && vals.birth_date) a.birth_date = vals.birth_date;
    if (!skips.includes("education_level") && vals.education_level) a.education_level = vals.education_level;
    if (!skips.includes("field_of_study") && vals.field_of_study.trim()) a.field_of_study = vals.field_of_study.trim();
    if (vals.personalize_ai) a.personalize_ai = true;
    return a;
  };

  const submit = async (skips: QKey[]) => {
    setBusy(true); setErr(null);
    try {
      const p = await postOnboarding(skips, answersFor(skips));
      setSharedProfile(p);
      setOpen(false);
    } catch {
      setErr(t("q.err"));
      setBusy(false);
    }
  };
  const skipAll = () => {
    if (busy) return;
    const rest = QUIZ_KEYS.slice(step).filter((k) => k !== "avatar" || !profile?.has_avatar) as QKey[];
    submit([...skipped, ...rest]);
  };
  const skipAllRef = useRef(skipAll);
  skipAllRef.current = skipAll;

  const empty = (k: QKey): boolean =>
    k === "avatar" ? !profile?.has_avatar
      : k === "display_name" ? !vals.display_name.trim()
        : k === "nickname" ? !vals.nickname.trim()
          : k === "birth_date" ? !vals.birth_date
            : k === "education_level" ? !vals.education_level
              : !vals.field_of_study.trim();

  const advance = (skipThis: boolean) => {
    if (busy) return;
    if (current === "birth_date" && !skipThis && vals.birth_date && (vals.birth_date < "1900-01-01" || vals.birth_date > today())) {
      setErr(t("p.errBirth")); return;
    }
    setErr(null);
    const skips = skipThis || empty(current) ? [...skipped, current] : skipped;
    // skip eksplisit membuang jawaban item ini
    if (skipThis) {
      if (current === "display_name") setVals((v) => ({ ...v, display_name: "" }));
      if (current === "nickname") setVals((v) => ({ ...v, nickname: "" }));
      if (current === "birth_date") setVals((v) => ({ ...v, birth_date: "" }));
      if (current === "education_level") setVals((v) => ({ ...v, education_level: "" }));
      if (current === "field_of_study") setVals((v) => ({ ...v, field_of_study: "" }));
    }
    setSkipped(skips);
    if (step < QUIZ_KEYS.length - 1) setStep(step + 1);
    else submit(skips);
  };

  if (!open) return null;
  const last = step === QUIZ_KEYS.length - 1;
  const qid = `${uid}-q`;
  const set = (k: keyof typeof vals, v: string | boolean) => setVals((x) => ({ ...x, [k]: v }));

  return (
    <div className="fixed inset-0 z-[70] flex items-end justify-center min-[600px]:items-center" data-testid="quiz">
      <div className="absolute inset-0 bg-[#1A1A18]/40" aria-hidden="true" onClick={skipAll} />
      <div
        ref={dlg} role="dialog" aria-modal="true" aria-labelledby={`${uid}-title`} aria-describedby={`${uid}-sub`}
        className="relative flex max-h-[92dvh] w-full flex-col overflow-y-auto rounded-t-[12px] border border-[#DCDAD0] bg-[#F6F5F0] p-5 min-[600px]:max-w-[480px] min-[600px]:rounded-[12px] min-[600px]:p-6"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="v2-eyebrow" data-testid="quiz-step">{t("q.step", { n: step + 1, total: QUIZ_KEYS.length })}</p>
            <h2 id={`${uid}-title`} className="v2-h3 mt-2">{t("q.title")}</h2>
            <p id={`${uid}-sub`} className="mt-1 text-[14px] text-[#5C5B53]">{t("q.sub")}</p>
          </div>
          <button type="button" onClick={skipAll} disabled={busy} aria-label={t("q.close")} data-testid="quiz-close"
            className="v2-focus -mr-2 -mt-2 flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-[8px] text-[#1A1A18] hover:bg-[#ECEBE4]">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
          </button>
        </div>

        <div className="mt-4 flex gap-1.5" aria-hidden="true">
          {QUIZ_KEYS.map((k, i) => (
            <span key={k} className={`h-1 flex-1 rounded-full ${i <= step ? "bg-[#0E6F59]" : "bg-[#DCDAD0]"}`} />
          ))}
        </div>

        <div className="mt-5 flex min-h-[132px] flex-col gap-3" data-testid={`quiz-q-${current}`}>
          <p id={qid} className="text-[16px] font-medium text-[#1A1A18]">
            {t(current === "display_name" ? "q.name.q" : current === "nickname" ? "q.nickname.q" : current === "avatar" ? "q.avatar.q" : current === "birth_date" ? "q.birth.q" : current === "education_level" ? "q.level.q" : "q.field.q")}
          </p>
          {current === "display_name" && (
            <input data-autofocus data-testid="q-name" aria-labelledby={qid} className="v2-input" maxLength={60} autoComplete="nickname" value={vals.display_name} onChange={(e) => set("display_name", e.target.value)} />
          )}
          {current === "nickname" && (
            <>
              <input data-autofocus data-testid="q-nickname" aria-labelledby={qid} className="v2-input" maxLength={60} autoComplete="nickname" value={vals.nickname} onChange={(e) => set("nickname", e.target.value)} />
              {/* Label checkbox PERSIS kontrak BE (default tercentang). */}
              <label className="flex min-h-[44px] cursor-pointer items-center gap-3 text-[16px] text-[#1A1A18]">
                <input type="checkbox" data-testid="q-use-nickname" className="h-5 w-5 shrink-0 cursor-pointer accent-[#0E6F59]" checked={vals.use_nickname} onChange={(e) => set("use_nickname", e.target.checked)} />
                {t("q.nickname.use")}
              </label>
            </>
          )}
          {current === "avatar" && <AvatarField idPrefix="quiz" />}
          {current === "birth_date" && (
            <input data-autofocus data-testid="q-birth" aria-labelledby={qid} type="date" min="1900-01-01" max={today()} className="v2-input" aria-invalid={err ? true : undefined} value={vals.birth_date} onChange={(e) => set("birth_date", e.target.value)} />
          )}
          {current === "education_level" && (
            <select data-autofocus data-testid="q-level" aria-labelledby={qid} className="v2-input" value={vals.education_level} onChange={(e) => set("education_level", e.target.value)}>
              <option value="">{t("p.levelNone")}</option>
              {LEVEL_KEYS.map((k) => <option key={k} value={k}>{t(`lvl.${k}`)}</option>)}
            </select>
          )}
          {current === "field_of_study" && (
            <>
              <input data-autofocus data-testid="q-field" aria-labelledby={qid} className="v2-input" maxLength={80} value={vals.field_of_study} onChange={(e) => set("field_of_study", e.target.value)} />
              <label className="flex min-h-[44px] cursor-pointer items-center gap-3 text-[16px] text-[#1A1A18]">
                <input type="checkbox" data-testid="q-personalize" className="h-5 w-5 shrink-0 cursor-pointer accent-[#0E6F59]" checked={vals.personalize_ai} onChange={(e) => set("personalize_ai", e.target.checked)} />
                {t("q.personalize")}
              </label>
            </>
          )}
        </div>

        <div aria-live="polite">
          {err && <p role="alert" data-testid="quiz-error" className="v2-error mt-3 px-3 py-2 text-[14px]">{err}</p>}
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-between gap-2">
          <button type="button" className="v2-btn-secondary" data-testid="quiz-skip-all" disabled={busy} onClick={skipAll}>{t("q.skipAll")}</button>
          <div className="flex gap-2">
            <button type="button" className="v2-btn-secondary" data-testid="quiz-skip" disabled={busy} onClick={() => advance(true)}>{t("q.skip")}</button>
            <button type="button" className="v2-btn" data-testid="quiz-next" disabled={busy} onClick={() => advance(false)}>
              {busy ? t("q.saving") : last ? t("q.finish") : t("q.next")}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
