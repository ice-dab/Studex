import { createNeonAuth } from "@neon/auth/next/server";

const cookieDomain = process.env.NEON_AUTH_COOKIE_DOMAIN?.trim();

export const auth = createNeonAuth({
  baseUrl: process.env.NEON_AUTH_BASE_URL!,
  cookies: {
    secret: process.env.NEON_AUTH_COOKIE_SECRET!,
    // kosong utk lokal: cookie tanpa domain (host-only); produksi isi via env.
    ...(cookieDomain ? { domain: cookieDomain } : {}),
  },
});
