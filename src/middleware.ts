// RUN_ID=fde6527f-a806-4213-816e-fc33f7de7f84
// QA-006 fase 1 (report-only): set header report-only di middleware.
// QA-005 FE: redirect 307 rute protected -> /login bila tidak ada sesi
// (cookie mirror `studex-session`; token tetap di localStorage — cookie hanya
// penanda "ada sesi", bukan bukti keamanan; backend tetap 401 semua rute).
// Enforce (fase 2): generate nonce crypto per-request, set CSP penuh
// sebagai 'Content-Security-Policy', hapus CSP lama next.config.mjs.
// Detail + checklist: docs/csp-migration.md.
import { NextRequest, NextResponse } from "next/server";

const isProd = process.env.NODE_ENV === "production";

// ponytail: nonce statis fase-1; fase-2: crypto.randomUUID() per-request
// (ke sini FE routes harus lulus report-only dulu, lihat docs/csp-migration.md).
const NONCE_PLACEHOLDER = "dev-nonce-placeholder";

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

export function middleware(req: NextRequest) {
  const res = NextResponse.next();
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

  // QA-005 FE: UX redirect — tanpa cookie sesi, rute protected 307 ke /login.
  // Cookie hanya mirror ada/tidaknya token (tidak dikirim ke backend; bukan
  // kredensial). 401 backend tetap jadi kontrol keamanan sebenarnya.
  const { pathname } = req.nextUrl;
  const isProtected = PROTECTED_PREFIXES.some(
    (p) => pathname === p || pathname.startsWith(p + "/"),
  );
  if (isProtected && !req.cookies.get("studex-session")) {
    const url = req.nextUrl.clone();
    url.pathname = "/login";
    url.search = "";
    return NextResponse.redirect(url, 307);
  }
  return res;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
