"use client";
/* Avatar bulat: foto (blob via Authorization) atau fallback inisial. Kontras #fff di #0E6F59 = 5.9:1. */
import { initialsFor, useAvatarUrl, type MyProfile } from "@/lib/profile";

export function Avatar({ profile, rev, name, email, size, className = "", testId }: {
  profile: MyProfile | null; rev: number; name?: string | null; email?: string | null; size: number; className?: string; testId?: string;
}) {
  const url = useAvatarUrl(!!profile?.has_avatar, rev);
  const ini = initialsFor(profile?.display_name, name, profile?.email ?? email);
  const base = `flex shrink-0 items-center justify-center overflow-hidden rounded-full ${className}`;
  const st = { width: size, height: size };
  if (url) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img data-testid={testId} src={url} alt="" aria-hidden="true" style={st} className={`${base} object-cover`} />;
  }
  return (
    <span data-testid={testId} aria-hidden="true" style={{ ...st, fontSize: Math.max(12, Math.round(size * 0.36)) }} className={`${base} bg-[#0E6F59] font-mono font-medium text-white`}>
      {ini}
    </span>
  );
}
