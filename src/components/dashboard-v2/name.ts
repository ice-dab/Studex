// M4 helper: sumber tunggal nama tampil.
// RUN_ID=fc608c41-4f00-4671-b763-d774fb1bf333
// Prioritas: display_name (profil /api/me/profile) > name (signup, /api/dashboard)
// > email local-part. Distring trim; fallback "Student".
// Dipakai Sidebar (kartu akun) dan DashboardApp (greeting Welcome).

import type { DashUser } from "./shared";
import type { MyProfile } from "@/lib/profile";

export function displayUserName(profile: MyProfile | null, user: DashUser | null): string {
  const byProfile = (profile?.display_name ?? "").trim();
  if (byProfile) return byProfile;
  const byUser = (user?.name ?? "").trim();
  if (byUser) return byUser;
  return (user?.email ?? "").split("@")[0]?.trim() || "Student";
}

export function firstNameOf(profile: MyProfile | null, user: DashUser | null): string | null {
  return displayUserName(profile, user).split(/\s+/)[0] || null;
}

/** QA-030: true bila display_name & name kosong (nama tampil = email local-part). */
export function nameIsEmailDerived(profile: MyProfile | null, user: DashUser | null): boolean {
  return !(profile?.display_name ?? "").trim() && !(user?.name ?? "").trim();
}
