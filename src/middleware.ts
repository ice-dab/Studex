// RUN_ID=34f672ef-04a4-4920-81e9-1e160d5d5ef2
// QA-006 fase 1 (report-only): set header report-only di middleware.
// Enforce (fase 2): generate nonce crypto per-request, set CSP penuh
// sebagai 'Content-Security-Policy', hapus CSP lama next.config.mjs.
// Detail + checklist: docs/csp-migration.md.
import { NextRequest, NextResponse } from "next/server";

const isProd = process.env.NODE_ENV === "production";

// ponytail: nonce statis fase-1; fase-2: crypto.randomUUID() per-request
// (ke sini FE routes harus lulus report-only dulu, lihat docs/csp-migration.md).
const NONCE_PLACEHOLDER = "dev-nonce-placeholder";

export function middleware(req: NextRequest) {
  const res = NextResponse.next();
  if (isProd) {
    res.headers.set(
      "Content-Security-Policy-Report-Only",
      `default-src 'self'; script-src 'self' 'nonce-${NONCE_PLACEHOLDER}' 'strict-dynamic'; report-uri /api/csp-report; report-to csp-endpoint`,
    );
    res.headers.set(
      "Reporting-Endpoints",
      "csp-endpoint=\"https://situdex.space/api/csp-report\"",
    );
  }
  return res;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
