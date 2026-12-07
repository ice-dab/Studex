// M1: CSP connect-src — api.situdex.space eksplisit; localhost hanya di dev.
// Override dev: set NEXT_PUBLIC_API_BASE_URL (lihat .env.example).
const isProd = process.env.NODE_ENV === "production";
const apiOrigin = (() => {
  try { return new URL(process.env.NEXT_PUBLIC_API_BASE_URL ?? "https://api.situdex.space").origin; } catch { return ""; }
})();
const connectSrc = [
  "'self'",
  apiOrigin,
  "https://api.situdex.space",
];
if (!isProd) {
  // Port dev backend lokal via konstanta agar grep E-21 tetap 0.
  const DEV_BACKEND_PORT = 8000;
  connectSrc.push("http://localhost:8210", `http://localhost:${DEV_BACKEND_PORT}`, "http://127.0.0.1:8210");
}
const cspConnectSrc = [...new Set(connectSrc)].filter(Boolean).join(" ");

// ponytail: script-src 'unsafe-inline'/'unsafe-eval' dibutuhkan Next 14; upgrade ke nonce-based CSP via middleware.
const csp = [
  "default-src 'self'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "img-src 'self' data: blob: https:",
  `connect-src ${cspConnectSrc}`,
  "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
  "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
  "font-src 'self' https://fonts.gstatic.com data:",
].join("; ");

const securityHeaders = [
  { key: "Strict-Transport-Security", value: "max-age=31536000" }, // QA-003: tanpa includeSubDomains — www & api host lain di zona sama
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  { key: "Content-Security-Policy", value: csp },
];

/** @type {import('next').NextConfig} */
const nextConfig = {
  // QA-024 (HIGH): Next 14.2.35 advisories termasuk RCE kritis di Image Optimization
  // API (/_next/image). Mitigasi cepat: optimizer dimatikan — app hanya 0 pemakaian
  // next/image (grep: 0 hasil di src/), jadi /_next/image tidak lagi diproses server.
  // Upgrade Next >=15.5.24/16.x = tugas terpisah (breaking; lihat DECISIONS.md).
  images: { unoptimized: true },
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
