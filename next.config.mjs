// origin backend dari env (dipakai src/lib/api.ts dkk) + prod + dev lokal
const apiOrigin = (() => {
  try { return new URL(process.env.NEXT_PUBLIC_API_BASE_URL ?? "").origin; } catch { return ""; }
})();
const connectSrc = [
  "'self'",
  apiOrigin,
  "http://localhost:8210",
  "http://localhost:8000",
  "http://127.0.0.1:8210",
].filter(Boolean);

// ponytail: script-src 'unsafe-inline'/'unsafe-eval' dibutuhkan Next 14; upgrade ke nonce-based CSP via middleware.
const csp = [
  "default-src 'self'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "img-src 'self' data: blob: https:",
  `connect-src ${[...new Set(connectSrc)].join(" ")}`,
  "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
  "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
  "font-src 'self' https://fonts.gstatic.com data:",
].join("; ");

const securityHeaders = [
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  { key: "Content-Security-Policy", value: csp },
];

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone", // image Docker: .next/standalone
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
