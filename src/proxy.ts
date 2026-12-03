import { NextResponse, type NextRequest } from "next/server";

/**
 * proxy.ts (Next 16 menggantikan middleware.ts).
 * Host login.situdex.space melayani /login dan /signup persis seperti host utama
 * (trusted domain Neon untuk OAuth). Path lain di host itu jatuh ke /login.
 * Host lain: tidak diubah — landing, halaman publik, /_next, /api tetap normal.
 */
const LOGIN_HOST = "login.situdex.space";
const AUTH_PATHS = new Set(["/login", "/signup"]);

export default function proxy(request: NextRequest) {
  const host = request.headers.get("host")?.split(":")[0] ?? "";
  if (host !== LOGIN_HOST) return NextResponse.next();

  const { pathname } = request.nextUrl;
  if (AUTH_PATHS.has(pathname)) return NextResponse.next();

  // host khusus login: apapun selain /login /signup -> /login
  const url = request.nextUrl.clone();
  url.pathname = "/login";
  url.search = "";
  return NextResponse.rewrite(url);
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
