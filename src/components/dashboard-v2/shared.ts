/* Shared primitives — hook data GET /api/dashboard + tipe kontrak (W9-F1).
   RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3 */

"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/api";
import type { Lang } from "./i18n";

// ---- kontrak /api/dashboard (locked) ----
export interface DashUser {
  user_id: string;
  email: string;
  name: string | null;
}
export interface DashWorkspace {
  id: string;
  name: string;
  type: string | null;
  project_count: number;
  created_at: string | null;
  updated_at: string | null;
}
export interface DashProject {
  id: string;
  workspace_id: string;
  workspace_name: string;
  name: string;
  purpose: string | null;
  status: string | null;
  created_at: string | null;
  updated_at: string | null;
  last_opened_at: string | null;
}
export interface DashData {
  user: DashUser;
  workspaces: DashWorkspace[];
  recent_projects: DashProject[];
}

export type LoadState = "loading" | "ok" | "error";

/** Satu fetch + refetch untuk GET /api/dashboard. 401 -> null (caller redirect). */
export function useDashboard(): { state: LoadState; data: DashData | null; unauthorized: boolean; refetch: () => void } {
  const [state, setState] = useState<LoadState>("loading");
  const [data, setData] = useState<DashData | null>(null);
  const [unauthorized, setUnauthorized] = useState(false);
  const [nonce, setNonce] = useState(0);

  const refetch = useCallback(() => setNonce((n) => n + 1), []);

  useEffect(() => {
    const token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
    if (!token) { setUnauthorized(true); return; }
    const ctrl = new AbortController();
    // w20 race fix (dbg3): "mounted" ref lintas-mount salah di React 18
    // StrictMode (double-mount dev) — cleanup mount pertama mematikan flag
    // permanen sehingga fetch ke-2 yang 200 tidak pernah setState → dashboard
    // stuck "Loading". Guard per-eksekusi effect: hanya abaikan setState bila
    // EFEK INI yang dibatalkan (abort fetch, unmount, atau refetch baru).
    let cancelled = false;
    (async () => {
      setState("loading");
      try {
        const res = await fetch(`${BASE}/api/dashboard`, {
          headers: { Authorization: `Bearer ${token}` },
          signal: ctrl.signal,
        });
        if (!res.ok) {
          if (res.status === 401) { setUnauthorized(true); return; }
          throw new ApiError(res.status, `API ${res.status}`);
        }
        const json = (await res.json()) as DashData;
        if (!cancelled) { setData(json); setState("ok"); }
      } catch (e) {
        if ((e as Error).name === "AbortError") return;
        if (!cancelled) setState("error");
      }
    })();
    return () => { cancelled = true; ctrl.abort(); };
  }, [nonce]);

  return { state, data, unauthorized, refetch };
}

const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

// ---- util tanggal ----
const MONTHS: Record<"en" | "ms", string[]> = {
  en: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
  ms: ["Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos", "September", "Oktober", "November", "Disember"],
};
const DAYS: Record<"en" | "ms", string[]> = {
  en: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
  ms: ["Ahad", "Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu"],
};

export function eyebrowDate(d: Date, lang: Lang): string {
  const l = lang === "en" ? "en" : "ms";
  return `${DAYS[l][d.getDay()]} · ${d.getDate()} ${MONTHS[l][d.getMonth()]} ${d.getFullYear()}`;
}

/** "today" bila tanggal sama hari ini, else tanggal pendek — dipakai meta kartu & baris. */
export function relDate(iso: string | null, lang: Lang): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const now = new Date();
  const sameDay = d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate();
  const l = lang === "en" ? "en" : "ms";
  if (sameDay) return l === "en" ? "today" : "hari ini";
  return `${d.getDate()} ${MONTHS[l][d.getMonth()].slice(0, 3)} ${d.getFullYear()}`;
}

// ---- status badge mapping (§5.7) ----
export type BadgeKind = "ok" | "warn" | "bad" | "idle";
export function statusKind(status: string | null): BadgeKind {
  switch (status) {
    case "verified":
    case "completed":
      return "ok";
    case "in_review":
      return "warn";
    case "needs_check":
      return "bad";
    default: // "draft" | null -> tampil "Draft" idle
      return "idle";
  }
}

// ---- scroll-reveal 8px 300ms sekali, off reduced-motion (§7) ----
export function useReveal(): { ref: (el: HTMLElement | null) => void } {
  const els = useRef<HTMLElement[]>([]);
  useEffect(() => {
    const targets = els.current;
    if (!targets.length || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver(
      (entries) => {
        for (const en of entries) {
          if (en.isIntersecting) {
            (en.target as HTMLElement).dataset.revealed = "1";
            io.unobserve(en.target);
          }
        }
      },
      { rootMargin: "0px 0px -8px 0px", threshold: 0.01 },
    );
    targets.forEach((t) => io.observe(t));
    return () => io.disconnect();
  }, []);
  return {
    ref: (el: HTMLElement | null) => {
      if (el) els.current.push(el);
    },
  };
}
