"use client";
/* Settings > Profile (W17). PATCH partial: hanya field yang berubah. Umur read-only dari server. */
import { useEffect, useState } from "react";
import { useT17, LEVEL_KEYS } from "@/i18n/w17";
import { ApiError } from "@/lib/api";
import { AvatarField } from "./AvatarField";
import { getMyProfile, patchMyProfile, setSharedProfile, useSharedProfile, type MyProfile, type ProfilePatch } from "@/lib/profile";
import { openQuiz } from "./quiz-bus";

interface Form { display_name: string; nickname: string; use_nickname: boolean; birth_date: string; education_level: string; field_of_study: string; personalize_ai: boolean }
const toForm = (p: MyProfile): Form => ({
  display_name: p.display_name ?? "",
  nickname: p.nickname ?? "",
  // BE: use_nickname None -> True (default tercentang).
  use_nickname: p.use_nickname !== false,
  birth_date: p.birth_date ?? "",
  education_level: p.education_level ?? "",
  field_of_study: p.field_of_study ?? "",
  personalize_ai: p.personalize_ai,
});
const today = () => new Date().toISOString().slice(0, 10);

export function ProfileSection() {
  const { t } = useT17();
  const { profile } = useSharedProfile();
  const [base, setBase] = useState<MyProfile | null>(null);
  const [form, setForm] = useState<Form | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [nonce, setNonce] = useState(0);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [birthErr, setBirthErr] = useState(false);

  useEffect(() => {
    setState("loading");
    getMyProfile()
      .then((p) => { setBase(p); setForm(toForm(p)); setSharedProfile(p); setState("ready"); })
      .catch(() => setState("error"));
  }, [nonce]);
  // profil bersama berubah dari luar (kuis/avatar): sinkron. Form yang sedang diedit (dirty) tidak ditimpa.
  useEffect(() => {
    if (!profile || !base || profile === base) return;
    const dirty = form ? JSON.stringify(form) !== JSON.stringify(toForm(base)) : false;
    setBase(profile);
    if (!dirty) setForm(toForm(profile));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile]);

  if (state === "loading")
    return (
      <div className="v2-card flex max-w-xl flex-col gap-4 p-5 min-[600px]:p-6" aria-hidden="true" data-testid="profile-skeleton">
        <h2 className="v2-h3">{t("p.title")}</h2>
        <span className="v2-skeleton block h-[64px] w-[64px] rounded-full" />
        {Array.from({ length: 5 }, (_, i) => (
          <span key={i} className="flex flex-col gap-2">
            <span className="v2-skeleton block h-[11px] w-[120px]" />
            <span className="v2-skeleton block h-[44px] w-full" />
          </span>
        ))}
        <span className="sr-only" role="status">{t("common.loading")}</span>
      </div>
    );
  if (state === "error" || !form || !base)
    return (
      <div role="alert" className="v2-error max-w-xl px-5 py-4">
        <p className="text-[14px]">{t("p.loadErr")}</p>
        <button type="button" className="v2-btn-secondary mt-3" onClick={() => setNonce((n) => n + 1)}>{t("v2.retry")}</button>
      </div>
    );

  const set = <K extends keyof Form>(k: K, v: Form[K]) => { setSaved(false); setForm((f) => (f ? { ...f, [k]: v } : f)); };

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false); setErr(null); setBirthErr(false);
    if (form.birth_date && (form.birth_date < "1900-01-01" || form.birth_date > today())) { setBirthErr(true); return; }
    const b = toForm(base);
    const patch: ProfilePatch = {};
    if (form.display_name !== b.display_name) patch.display_name = form.display_name.trim() || null;
    // S1b #6: nickname maks 60, kosong -> null (validator BE strip -> None).
    if (form.nickname.trim() !== b.nickname) patch.nickname = form.nickname.trim() || null;
    if (form.use_nickname !== b.use_nickname) patch.use_nickname = form.use_nickname;
    if (form.birth_date !== b.birth_date) patch.birth_date = form.birth_date || null;
    if (form.education_level !== b.education_level) patch.education_level = form.education_level || null;
    if (form.field_of_study !== b.field_of_study) patch.field_of_study = form.field_of_study.trim() || null;
    if (form.personalize_ai !== b.personalize_ai) patch.personalize_ai = form.personalize_ai;
    if (!Object.keys(patch).length) { setSaved(true); return; }
    setBusy(true);
    try {
      const p = await patchMyProfile(patch);
      setBase(p); setForm(toForm(p)); setSharedProfile(p); setSaved(true);
    } catch (x) {
      setErr(x instanceof ApiError && x.status === 422 ? t("p.errSave") : t("err.generic"));
    } finally {
      setBusy(false);
    }
  };

  const knownLevel = (LEVEL_KEYS as readonly string[]).includes(form.education_level);
  return (
    <>
      <form onSubmit={save} className="v2-card flex max-w-xl flex-col gap-4 p-5 min-[600px]:p-6" data-testid="profile-form" noValidate>
        <div>
          <h2 className="v2-h3">{t("p.title")}</h2>
          <p className="mt-1 text-[14px] text-[#5C5B53]">{t("p.lead")}</p>
        </div>
        <AvatarField idPrefix="set" />
        <label className="v2-label">
          {t("p.name")}
          <input className="v2-input" data-testid="p-name" maxLength={60} autoComplete="nickname" value={form.display_name} onChange={(e) => set("display_name", e.target.value)} />
        </label>
        {/* S1b #6: nickname (maks 60) + kotak centang default tercentang
            (BE None -> True). Label PERSIS kontrak. */}
        <label className="v2-label">
          {t("p.nickname")}
          <input
            className="v2-input" data-testid="p-nickname" maxLength={60}
            autoComplete="nickname" value={form.nickname}
            aria-describedby="p-nickname-help p-use-nickname"
            onChange={(e) => set("nickname", e.target.value)}
          />
        </label>
        <p id="p-nickname-help" className="-mt-2 text-[14px] text-[#5C5B53]">{t("p.nicknameHelp")}</p>
        <div className="flex items-start gap-3">
          <input
            id="p-use-nickname" data-testid="p-use-nickname" type="checkbox" role="switch"
            className="mt-[12px] h-5 w-5 shrink-0 cursor-pointer accent-[#0E6F59]"
            checked={form.use_nickname} onChange={(e) => set("use_nickname", e.target.checked)}
          />
          <label htmlFor="p-use-nickname" className="flex min-h-[44px] cursor-pointer items-center">
            <span id="p-use-nickname" className="text-[16px] font-medium text-[#1A1A18]">{t("p.useNickname")}</span>
          </label>
        </div>
        <label className="v2-label">
          {t("p.birth")}
          <input
            className="v2-input" data-testid="p-birth" type="date" min="1900-01-01" max={today()}
            aria-invalid={birthErr || undefined} aria-describedby="p-birth-msg"
            value={form.birth_date} onChange={(e) => set("birth_date", e.target.value)}
          />
        </label>
        <p id="p-birth-msg" className="-mt-2 text-[14px] text-[#3F3E38]" data-testid="p-age">
          {base.age !== null ? <><span className="font-semibold">{t("p.age")}:</span> {base.age}</> : t("p.ageNone")}
        </p>
        {birthErr && <p role="alert" className="v2-error px-3 py-2 text-[14px]">{t("p.errBirth")}</p>}
        <label className="v2-label">
          {t("p.level")}
          <select className="v2-input" data-testid="p-level" value={form.education_level} onChange={(e) => set("education_level", e.target.value)}>
            <option value="">{t("p.levelNone")}</option>
            {!knownLevel && form.education_level && <option value={form.education_level}>{form.education_level}</option>}
            {LEVEL_KEYS.map((k) => <option key={k} value={k}>{t(`lvl.${k}`)}</option>)}
          </select>
        </label>
        <label className="v2-label">
          {t("p.field")}
          <input className="v2-input" data-testid="p-field" maxLength={80} value={form.field_of_study} onChange={(e) => set("field_of_study", e.target.value)} />
        </label>
        <div className="flex items-start gap-3">
          <input
            id="p-personalize" data-testid="p-personalize" type="checkbox" role="switch"
            className="mt-[12px] h-5 w-5 shrink-0 cursor-pointer accent-[#0E6F59]"
            checked={form.personalize_ai} onChange={(e) => set("personalize_ai", e.target.checked)}
            aria-describedby="p-personalize-help"
          />
          <label htmlFor="p-personalize" className="flex min-h-[44px] cursor-pointer flex-col justify-center">
            <span className="text-[16px] font-medium text-[#1A1A18]">{t("p.personalize")}</span>
            <span id="p-personalize-help" className="text-[14px] text-[#5C5B53]">{t("p.personalizeHelp")}</span>
          </label>
        </div>
        <div aria-live="polite">
          {saved && <p role="status" data-testid="p-saved" className="v2-ok px-3 py-2 text-[14px]">{t("p.saved")}</p>}
          {err && <p role="alert" data-testid="p-error" className="v2-error px-3 py-2 text-[14px]">{err}</p>}
        </div>
        <button type="submit" className="v2-btn w-fit" disabled={busy} data-testid="p-save">
          {busy ? t("p.saving") : t("p.save")}
        </button>
      </form>

      <section className="v2-card flex max-w-xl flex-wrap items-center justify-between gap-4 p-5 min-[600px]:p-6" aria-labelledby="set-quiz-h">
        <div className="min-w-0 flex-1">
          <h2 id="set-quiz-h" className="v2-h3">{t("p.quiz")}</h2>
          <p className="mt-1 text-[14px] text-[#5C5B53]">{t("p.quizHelp")}</p>
        </div>
        <button type="button" className="v2-btn-secondary" data-testid="open-quiz" onClick={openQuiz}>{t("p.quizOpen")}</button>
      </section>
    </>
  );
}
