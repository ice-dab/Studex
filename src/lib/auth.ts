"use client";

import { useEffect, useState } from "react";
import { API_BASE, ApiError } from "@/lib/api";

export interface AuthState {
  token: string | null;
  ready: boolean;
}

function readToken(): string | null {
  return typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
}

export function useAuth(): AuthState {
  const [state, setState] = useState<AuthState>({ token: null, ready: false });
  useEffect(() => {
    setState({ token: readToken(), ready: true });
  }, []);
  return state;
}

export function saveSession(token: string) {
  window.localStorage.setItem("studex-token", token);
  // QA-005 FE: cookie mirror (hanya flag "ada sesi", tanpa token) supaya
  // middleware Edge bisa 307 rute protected -> /login sebelum render.
  document.cookie = "studex-session=1; path=/; max-age=2592000; samesite=lax";
}

export async function clearSession() {
  // D1 (design-review 2026-12-05): revoke sesi server-side dulu supaya token
  // lama ditolak backend (SESSION_TTL_DAYS=7). Best-effort fire-and-forget:
  // gagal (offline/401) tetap lanjut clear lokal — logout UI tidak pernah blok.
  const token = window.localStorage.getItem("studex-token");
  if (token) {
    void fetch(`${API_BASE}/api/auth/logout`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      keepalive: true,
    }).catch(() => {}); // best-effort: jangan blok clear lokal
  }
  window.localStorage.removeItem("studex-token");
  document.cookie = "studex-session=; path=/; max-age=0; samesite=lax";
}

export function isAuthError(e: unknown): boolean {
  return e instanceof ApiError && e.status === 401;
}
