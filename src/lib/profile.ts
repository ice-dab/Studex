"use client";
/* W17: klien API profil/avatar/onboarding + store kecil bersama (sidebar, settings, kuis).
   ponytail: store modul 1 profil; upgrade ke context/SWR bila ada >1 konsumen data user lain. */

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { API_BASE as BASE } from "@/lib/api";
export const AVATAR_MAX_BYTES = 2 * 1024 * 1024;
export const AVATAR_TYPES = ["image/jpeg", "image/png", "image/webp"];

export interface MyProfile {
  email: string;
  display_name: string | null;
  nickname: string | null;
  use_nickname: boolean;
  birth_date: string | null;
  age: number | null;
  education_level: string | null;
  field_of_study: string | null;
  has_avatar: boolean;
  avatar_url: string | null;
  personalize_ai: boolean;
  onboarding_done: boolean;
}
export type ProfilePatch = Partial<Pick<MyProfile, "display_name" | "nickname" | "use_nickname" | "birth_date" | "education_level" | "field_of_study" | "personalize_ai">>;
export const QUIZ_KEYS = ["display_name", "nickname", "avatar", "birth_date", "education_level", "field_of_study"] as const;
export interface OnboardingState { done: boolean; blocking: boolean; personalize_ai: boolean }

function token(): string | null {
  return typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
}
function auth(json = true): Record<string, string> {
  const h: Record<string, string> = {};
  const tk = token();
  if (tk) h.Authorization = `Bearer ${tk}`;
  if (json) h["Content-Type"] = "application/json";
  return h;
}
async function call<T>(path: string, init: RequestInit = {}, json = true): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { ...init, headers: { ...auth(json), ...(init.headers as Record<string, string> | undefined) } });
  if (!res.ok) throw new ApiError(res.status, `API ${res.status}`);
  return res.json() as Promise<T>;
}

export const getMyProfile = () => call<MyProfile>("/api/me/profile");
export const patchMyProfile = (p: ProfilePatch) => call<MyProfile>("/api/me/profile", { method: "PATCH", body: JSON.stringify(p) });
export const getOnboarding = () => call<OnboardingState>("/api/me/onboarding");
export const postOnboarding = (skipped: string[], answers: ProfilePatch) =>
  call<MyProfile>("/api/me/onboarding", { method: "POST", body: JSON.stringify({ skipped, answers }) });
export const deleteAvatar = () => call<MyProfile>("/api/me/avatar", { method: "DELETE" });
/** FormData: jangan set Content-Type manual (boundary dari browser). */
export const uploadAvatar = (file: File) => {
  const fd = new FormData();
  fd.append("file", file);
  return call<MyProfile>("/api/me/avatar", { method: "POST", body: fd }, false);
};

/** null = valid; else kunci i18n error. Dipanggil SEBELUM upload. */
export function validateAvatarFile(f: File): "av.errType" | "av.errSize" | null {
  if (!AVATAR_TYPES.includes(f.type)) return "av.errType";
  if (f.size > AVATAR_MAX_BYTES) return "av.errSize";
  return null;
}
/** status API -> kunci i18n */
export function avatarErrorKey(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 413) return "av.errSize";
    if (e.status === 415) return "av.errType";
    if (e.status === 429) return "av.errRate";
  }
  return "err.generic";
}

// ---- store ----
let current: MyProfile | null = null;
let rev = 0;
let inflight: Promise<void> | null = null;
const subs = new Set<() => void>();
const emit = () => subs.forEach((f) => f());

export function setSharedProfile(p: MyProfile) {
  current = p;
  rev += 1;
  emit();
}
export function refreshSharedProfile(force = false): Promise<void> {
  if (!force && (current || inflight)) return inflight ?? Promise.resolve();
  inflight = getMyProfile()
    .then((p) => setSharedProfile(p))
    .catch(() => {})
    .finally(() => { inflight = null; });
  return inflight;
}
export function useSharedProfile(): { profile: MyProfile | null; rev: number } {
  const [, tick] = useState(0);
  useEffect(() => {
    const f = () => tick((n) => n + 1);
    subs.add(f);
    refreshSharedProfile();
    return () => { subs.delete(f); };
  }, []);
  return { profile: current, rev };
}

// ---- avatar blob: 1 fetch per rev (cache promise), objectURL per konsumen, revoke saat unmount ----
let blobCache: { rev: number; p: Promise<Blob | null> } | null = null;
function fetchAvatarBlob(r: number): Promise<Blob | null> {
  if (blobCache && blobCache.rev === r) return blobCache.p;
  const p = fetch(`${BASE}/api/me/avatar`, { headers: auth(false) })
    .then((res) => (res.ok ? res.blob() : null))
    .catch(() => null);
  blobCache = { rev: r, p };
  return p;
}
export function useAvatarUrl(hasAvatar: boolean, r: number): string | null {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!hasAvatar) { setUrl(null); return; }
    let alive = true;
    let made: string | null = null;
    fetchAvatarBlob(r).then((b) => {
      if (!alive || !b) return;
      made = URL.createObjectURL(b);
      setUrl(made);
    });
    return () => {
      alive = false;
      if (made) URL.revokeObjectURL(made);
    };
  }, [hasAvatar, r]);
  return hasAvatar ? url : null;
}

export function initialsFor(displayName: string | null | undefined, name: string | null | undefined, email: string | null | undefined): string {
  const src = (displayName ?? "").trim() || (name ?? "").trim() || (email ?? "").trim().split("@")[0] || "?";
  const parts = src.split(/[\s._-]+/).filter(Boolean);
  return (parts.slice(0, 2).map((w) => Array.from(w)[0]!.toUpperCase()).join("") || "?");
}
