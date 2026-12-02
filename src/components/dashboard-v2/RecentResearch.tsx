"use client";
/* Recent research — real data via getHistory({recent:true}). Wave 8.
   Auth pattern copied from legacy dashboard (src/app/dashboard/page.tsx pre-wave8):
   401 -> clearSession + redirect /login; skeleton; empty state; 404 profile -> /onboarding. */

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, getHistory, getProfile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { PURPOSE_LABEL, STATUS_LABEL, type HistoryItem, type Profile } from "@/lib/types";
import { V2Icon } from "./icons";

const STATUS_PILL: Record<string, string> = {
  completed: "bg-[#E3EFEA] text-[#0A6847]",
  running: "bg-[#F7EBDD] text-[#8A4513]",
  created: "bg-[#F7EBDD] text-[#8A4513]",
  failed: "bg-[#F8E5E3] text-[#B9382C]",
};

function initials(p: Profile): string {
  const src = (p.research_topic || p.field || "?").trim();
  const words = src.split(/\s+/).filter(Boolean);
  return words.slice(0, 2).map((w) => w[0]!.toUpperCase()).join("");
}

export function useProfileData() {
  const router = useRouter();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [profileMissing, setProfileMissing] = useState(false);

  useEffect(() => {
    getProfile()
      .then(setProfile)
      .catch((e) => {
        if (e instanceof ApiError && e.status === 404) setProfileMissing(true);
        else if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
        }
      });
  }, [router]);

  return { profile, profileMissing, initials: profile ? initials(profile) : null };
}

export function RecentResearch() {
  const router = useRouter();
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getHistory({ recent: true })
      .then((r) => setItems(r.items))
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
        } else setError(true);
      });
  }, [router]);

  return (
    <section aria-labelledby="recent-heading" className="border-b border-[#E2E0D8]">
      <div className="px-5 py-8 sm:px-7 lg:px-9">
        <div className="flex items-end justify-between gap-3">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#6E6E68]">Dashboard</p>
            <h2 id="recent-heading" className="mt-2 font-serif text-[24px] leading-tight text-[#1A1A18]">
              Recent research{" "}
              <span className="font-mono text-[12px] font-normal text-[#0A6847]">
                {items ? String(items.length).padStart(2, "0") : "··"}
              </span>
            </h2>
          </div>
          <Link
            href="/history"
            className="mb-1 flex items-center gap-1 font-mono text-[10px] uppercase tracking-[0.12em] text-[#5E5D58] transition-colors hover:text-[#1A1A18]"
          >
            View all
            <V2Icon name="arrowUpRight" size={12} />
          </Link>
        </div>

        <ul className="mt-6 flex flex-col gap-3.5">
          {items === null && !error && (
            <div role="status" aria-busy="true" className="flex flex-col gap-3.5">
              {Array.from({ length: 3 }, (_, i) => (
                <li key={i} className="h-[104px] animate-pulse border border-[#DFDDD4] bg-[#F1F1E9]" />
              ))}
              <span className="sr-only">Loading recent research</span>
            </div>
          )}
          {error && (
            <li role="alert" className="border border-[#E5B9B4] bg-[#F8EAE8] p-4 text-[13px] text-[#B9382C]">
              Could not load recent research. Please try again.
            </li>
          )}
          {items && items.length === 0 && (
            <li className="border border-[#DFDDD4] bg-[#F1F1E9] p-6">
              <p className="font-serif text-[16px] text-[#1A1A18]">No research yet</p>
              <p className="mt-1 text-[12px] leading-relaxed text-[#6E6E68]">
                Start your first research and it will appear here.
              </p>
              <Link
                href="/research/new"
                className="mt-4 flex h-11 w-fit cursor-pointer items-center justify-center gap-2 bg-[#1A1A18] px-5 text-[13px] font-medium text-[#F8F7F2] transition-colors hover:bg-[#2A2A26]"
              >
                New Research
              </Link>
            </li>
          )}
          {items &&
            items.map((item) => (
              <li key={item.id}>
                <Link
                  href={`/research/${item.id}`}
                  className="block border border-[#DFDDD4] bg-[#F1F1E9] p-[18px_20px] transition-colors hover:bg-[#FAF9F5] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[#0A6847]"
                  style={{ padding: "18px 19px 15px" }}
                >
                  <span className="flex items-center justify-between gap-2">
                    <span className="min-w-0 truncate font-serif text-[16px] leading-snug text-[#1A1A18]">
                      {item.title || item.derived_query}
                    </span>
                    <span className={`flex h-[24px] shrink-0 items-center justify-center rounded-full px-2.5 font-mono text-[10px] font-medium uppercase tracking-[0.08em] ${STATUS_PILL[item.status] ?? "bg-[#EAE9E2] text-[#5E5D58]"}`}>
                      {STATUS_LABEL[item.status]?.en ?? item.status}
                    </span>
                  </span>
                  <span className="mt-2 flex items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-[0.1em] text-[#6E6E68]">
                    <span className="truncate">{PURPOSE_LABEL[item.purpose]?.en ?? item.purpose ?? "—"}</span>
                    <span className="shrink-0">{item.created_at ? new Date(item.created_at).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }) : ""}</span>
                  </span>
                </Link>
              </li>
            ))}
        </ul>
      </div>
    </section>
  );
}
