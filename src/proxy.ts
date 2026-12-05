// RUN_ID=fde6527f-a806-4213-816e-fc33f7de7f84
// RUN_ID=5b204e3a-201a-4f6c-9e5d-ee6aedd80cac
//
// proxy.ts (Next 16 menggantikan middleware.ts) — gabungan dua guard:
//
// 1. LOGIN-HOST (eks src/proxy.ts): host login.situdex.space melayani
//    /login dan /signup persis seperti host utama (trusted domain Neon
//    untuk OAuth). Path lain di host itu jatuh ke /login. Host lain tidak
//    diubah — landing, halaman publik, /_next, /api tetap normal.
//
// 2. QA-005 FE (eks src/middleware.ts): redirect 307 rute protected ->
//    /login bila tidak ada sesi (cookie mirror `studex-session`; token
//    tetap di localStorage — cookie hanya penanda "ada sesi", bukan bukti
//    keamanan; backend tetap 401 semua rute).
//
// QA-006 fase 1 (report-only): set header report-only di proxy.
// Enforce (fase 2): generate nonce crypto per-request, set CSP penuh
// sebagai 'Content-Security-Policy', hapus CSP lama next.config.mjs.
// Detail + checklist: docs/csp-migration.md.
import { NextResponse, type NextRequest } from "next/server";

const isProd = process.env.NODE_ENV === "production";

// ponytail: nonce statis fase-1; fase-2: crypto.randomUUID() per-request
// (ke sini FE routes harus lulus report-only dulu, lihat docs/csp-migration.md).
const NONCE_PLACEHOLDER = "dev-nonce-placeholder";

const LOGIN_HOST = "login.situdex.space";
const AUTH_PATHS = new Set(["/login", "/signup"]);

const PROTECTED_PREFIXES = [
  "/dashboard",
  "/dashboard2",
  "/settings",
  "/history",
  "/library",
  "/workspace",
  "/search",
  "/research",
  "/drafts",
  "/tools",
  "/transcriber",
  "/rubric",
  "/onboarding",
];

export default function proxy(request: NextRequest) {
  // --- Guard 1: QA-005 FE (protected routes, semua host) ---
  const { pathname } = request.nextUrl;
  const isProtected = PROTECTED_PREFIXES.some(
    (p) => pathname === p || pathname.startsWith(p + "/"),
  );
  if (isProtected && !request.cookies.get("studex-session")) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.search = "";
    return NextResponse.redirect(url, 307);
  }

  const res = NextResponse.next();

  // QA-006 fase 1: CSP report-only (prod saja)
  if (isProd) {
    res.headers.set(
      "Content-Security-Policy-Report-Only",
      `default-src 'self'; script-src 'self' 'nonce-${NONCE_PLACEHOLDER}' 'strict-dynamic'; report-uri /api/csp-report; report-to csp-endpoint`,
    );
    res.headers.set(
      "Reporting-Endpoints",
      `csp-endpoint="https://situdex.space/api/csp-report"`,
    );
  }

  // --- Guard 2: login-host rewrite (host khusus login) ---
  const host = request.headers.get("host")?.split(":")[0] ?? "";
  if (host === LOGIN_HOST && !AUTH_PATHS.has(pathname)) {
    // host khusus login: apapun selain /login /signup -> /login
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.search = "";
    return NextResponse.rewrite(url);
  }

  return res;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
