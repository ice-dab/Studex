"use client";
/* Upload/ganti/hapus avatar. Validasi klien tipe+2MB sebelum kirim; 413/415/429 -> pesan ramah. */
import { useRef, useState } from "react";
import { useT17 } from "@/i18n/w17";
import { Avatar } from "./Avatar";
import {
  avatarErrorKey, deleteAvatar, setSharedProfile, uploadAvatar, useSharedProfile, validateAvatarFile,
  type MyProfile,
} from "@/lib/profile";

export function AvatarField({ idPrefix, onChanged }: { idPrefix: string; onChanged?: (p: MyProfile) => void }) {
  const { t } = useT17();
  const { profile, rev } = useSharedProfile();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [busy, setBusy] = useState<"up" | "del" | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);

  const pick = async (f: File | undefined) => {
    if (!f) return;
    setOk(null);
    const bad = validateAvatarFile(f);
    if (bad) { setErr(t(bad)); if (inputRef.current) inputRef.current.value = ""; return; }
    setErr(null);
    setBusy("up");
    try {
      const p = await uploadAvatar(f);
      setSharedProfile(p);
      onChanged?.(p);
      setOk(t("av.done"));
    } catch (e) {
      setErr(t(avatarErrorKey(e)));
    } finally {
      setBusy(null);
      if (inputRef.current) inputRef.current.value = "";
    }
  };
  const remove = async () => {
    setErr(null); setOk(null); setBusy("del");
    try {
      const p = await deleteAvatar();
      setSharedProfile(p);
      onChanged?.(p);
      setOk(t("av.removed"));
    } catch (e) {
      setErr(t(avatarErrorKey(e)));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="flex flex-col gap-3" data-testid={`${idPrefix}-avatar-field`}>
      <div className="flex flex-wrap items-center gap-4">
        <Avatar profile={profile} rev={rev} size={64} testId={`${idPrefix}-avatar-preview`} />
        <div className="flex min-w-0 flex-col gap-2">
          <p className="font-mono text-[11px] uppercase tracking-[.12em] text-[#5C5B53]" id={`${idPrefix}-av-label`}>{t("av.label")}</p>
          <div className="flex flex-wrap gap-2">
            <input
              ref={inputRef}
              id={`${idPrefix}-av-file`}
              data-testid={`${idPrefix}-av-file`}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="sr-only"
              tabIndex={-1}
              aria-label={t("av.label")}
              aria-labelledby={`${idPrefix}-av-label`}
              aria-describedby={`${idPrefix}-av-hint`}
              onChange={(e) => pick(e.target.files?.[0])}
            />
            <button type="button" className="v2-btn-secondary" disabled={busy !== null} onClick={() => inputRef.current?.click()}>
              {busy === "up" ? t("av.uploading") : profile?.has_avatar ? t("av.change") : t("av.upload")}
            </button>
            {profile?.has_avatar && (
              <button type="button" className="v2-btn-secondary" disabled={busy !== null} onClick={remove}>
                {busy === "del" ? t("av.removing") : t("av.remove")}
              </button>
            )}
          </div>
        </div>
      </div>
      <p id={`${idPrefix}-av-hint`} className="text-[14px] text-[#5C5B53]">{t("av.optional")}</p>
      <div aria-live="polite" className="min-h-0">
        {err && <p role="alert" data-testid={`${idPrefix}-av-error`} className="v2-error px-3 py-2 text-[14px]">{err}</p>}
        {ok && !err && <p role="status" className="v2-ok px-3 py-2 text-[14px]">{ok}</p>}
      </div>
    </div>
  );
}
