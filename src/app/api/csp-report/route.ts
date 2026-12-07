// RUN_ID=fde6527f-a806-4213-816e-fc33f7de7f84
// QA-012: hardening endpoint laporan CSP.
// (a) size cap: body > 64KB -> 413 (cek Content-Length dulu, lalu byte terbaca);
// (b) sanitise: strip control char + newline (log forging) + potong 512 char;
//     JSON-parse, log hanya field terpilih (documentURL, violatedDirective),
//     query string di-strip (privasi);
// (c) rate limit per-IP in-memory (window 60s, 20 req) -> 429.
// ponytail: in-memory Map OK utk 1 instansi Amplify SSR; fase berikutnya Redis.
import { NextRequest, NextResponse } from "next/server";

const MAX_BODY_BYTES = 64 * 1024;
const RATE_LIMIT = 20;
const RATE_WINDOW_MS = 60_000;

// strip kontrol + newline supaya baris log tidak bisa dipalsukan;
// ganti dgn karakter aman supaya konten tetap sedikit terbaca.
function sanitize(s: unknown): string {
  const str = typeof s === "string" ? s : String(s ?? "");
  const cleaned = str.replace(/[\u0000-\u001f\u007f]/g, " ");
  return cleaned.length > 200 ? cleaned.slice(0, 200) + "…" : cleaned;
}

function stripQuery(u: unknown): string {
  const s = typeof u === "string" ? u : "";
  try {
    const url = new URL(s, "https://situdex.space");
    url.search = "";
    return sanitize(url.pathname + url.hash);
  } catch {
    return sanitize(s.replace(/[?#].*$/, ""));
  }
}

// window slider sederhana per IP.
const hits = new Map<string, number[]>();
function rateLimited(ip: string): boolean {
  const now = Date.now();
  const arr = (hits.get(ip) ?? []).filter((t) => now - t < RATE_WINDOW_MS);
  if (arr.length >= RATE_LIMIT) {
    hits.set(ip, arr);
    return true;
  }
  arr.push(now);
  hits.set(ip, arr);
  // ponytail: bersihkan Map saat besar agar tidak bocor memori.
  if (hits.size > 10_000) {
    for (const [k, v] of hits) {
      if (v.every((t) => now - t >= RATE_WINDOW_MS)) hits.delete(k);
    }
  }
  return false;
}

export async function POST(req: NextRequest) {
  const ip =
    req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ||
    req.headers.get("x-real-ip") ||
    "unknown";
  if (rateLimited(ip)) {
    return new NextResponse(null, { status: 429, headers: { "Retry-After": "60" } });
  }

  const declared = Number(req.headers.get("content-length") ?? 0);
  if (declared > MAX_BODY_BYTES) {
    return new NextResponse(null, { status: 413 });
  }

  const raw = await req.text();
  if (raw.length > MAX_BODY_BYTES) {
    return new NextResponse(null, { status: 413 });
  }

  // log field terpilih saja; body mentah tidak pernah masuk log.
  try {
    const report = JSON.parse(raw);
    const r = report["csp-report"] ?? report;
    console.log(
      "[csp-report]",
      JSON.stringify({
        directive: sanitize(r?.["violated-directive"] ?? r?.effectiveDirective ?? null),
        blocked: stripQuery(r?.["blocked-uri"] ?? null),
        doc: stripQuery(r?.["document-uri"] ?? null),
      }),
    );
  } catch {
    console.log("[csp-report]", "unparseable", sanitize(raw).slice(0, 120));
  }
  // 204: browser tidak perlu body; menghindari retry.
  return new NextResponse(null, { status: 204 });
}
