# Project Audit — STEP 01

RUN_ID=274a6336-7503-428d-888c-d123909a1c0d

## Arsitektur
- Next.js 14.2.5 (App Router), React 18.3.1, TypeScript 5.4.5, Tailwind CSS 3.4.4.
- `src/app/page.tsx` — root `/` me-render `LandingPage` (import `./landing/page`), tanpa redirect (comment ponytail).
- `src/app/landing/page.tsx` — landing saat ini: generik (bg `paper`, aksen `teal #0F6E5D`, serif headings), section: hero + DemoCard, how-it-works 3 step, credibility rubric, FAQ, footer CTA.
- `src/components/LandingHeader.tsx` — sticky header, Logo (SVG book, teal square), nav anchor, LangToggle EN/BM, CTA `/login`, mobile menu.
- `src/components/DemoCard.tsx` — mock search result card (filter pills, tier badge) — data sample statis.
- `src/app/layout.tsx` — font Inter + Source Serif 4 + Poppins via next/font; `<Header />` global + `<main>` wrapper max-w-6xl; LangProvider (en/ms).
- `src/i18n/index.tsx` — dictionary flat key `landing.*`, dll. Tidak ada library i18n.

## Teknologi terpasang
- Deps: next, react, react-dom, @neon/config, @neon/env, @upstash/redis, shadcn-ui (unused di landing).
- DevDeps: typescript, tailwind, postcss, autoprefixer. Tanpa framer-motion, tanpa testing framework.
- `tailwind.config.ts` — tokens lama: paper/ink/teal/badge-*; fontFamily sans=Inter, serif=Source Serif 4.
- `globals.css` — base + components (field/btn) + blok `.auth-*` untuk sliding login/signup (DILINDUNGI — jangan dibongkar).
- `backend/` — python backend (deploy Render). Tidak dipakai landing.

## Routing existing
- `/` `/landing` `/login` `/signup` `/onboarding` `/dashboard` `/search` `/search/[id]` `/library` `/history` `/research/*` `/drafts/[id]` `/settings` `/transcriber`.
- Tidak ada folder `public/` — asset landing harus inline SVG/CSS atau baru dibuat.

## Status implementasi landing
- Ada & berfungsi (nav anchor, CTA `/login`, filter DemoCard), tapi visual generik — tugas ini merekonstruksi ulang sesuai reference emergentagent.

## Yang harus dijaga
- `src/app/globals.css` blok `.auth-*` (login/signup sliding panel hasil commit 6ca66b6/0a0ad57).
- `src/components/AuthPanel.tsx`, `src/app/login|signup/page.tsx`, semua route app.
- `Header.tsx` global dipakai route app (bukan landing — landing pakai `LandingHeader`).
- i18n `LangProvider` — landing baru harus tetap render dalam provider (layout sudah bungkus).

## Risiko kompatibilitas
- Root layout membungkus `children` dalam `<main class="mx-auto max-w-6xl px-4 py-6">` + `Header` global → landing full-bleed butuh negasi margin seperti `.auth-shell`, ATAU landing dibiarkan dalam container. Perlu cek visual reference dulu (full-bleed vs boxed).
- `useLang` di landing client component — rekonstruksi tetap client component untuk konsistensi i18n.

## Pendekatan yang direkomendasikan
- Ganti isi `src/app/landing/page.tsx` + `LandingHeader` + `DemoCard` (atau komponen baru per section reference), pertahankan arsitektur file & i18n.
- Tambah token baru di `tailwind.config.ts` sesuai design system reference (STEP 03), jangan buang token lama (dipakai route app).
- Tanpa dependency baru kecuali reference butuh (mis. animasi — cek dulu, CSS/transisi mungkin cukup).
