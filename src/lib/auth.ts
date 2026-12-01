"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";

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
}

export function clearSession() {
  window.localStorage.removeItem("studex-token");
}

export function isAuthError(e: unknown): boolean {
  return e instanceof ApiError && e.status === 401;
}
