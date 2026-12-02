RUN_ID=studex-skeleton-20261201

# Harry Gunawan — Frontend skeleton evidence (branch ui/frontend-polish)

## Git log

```
$ git log --oneline -2
05c9cb7 feat(frontend): i18n stub, layout header, landing/login/signup/dashboard pages
bc433de feat(backend): FastAPI app with health/search/credibility/export routes, F02 rubric, smoke tests

$ git log -1 --format="%H%n%an <%ae>"
05c9cb732ba9a0272ca2bf580f0eda0098a30eb8
Harry Gunawan <harry555gunawan@gmail.com>
```

## Verification

`npx tsc --noEmit` from repo root:

```
EXIT=0
```
(no output, exit code 0)

`next dev` (port 3123) — all routes HTTP 200, no compile errors:

```
GET / 200
GET /login 200
GET /signup 200
GET /dashboard 200
GET /search 200
GET /search/test-id 200
```

## Runtime QA (browser, live dev server)

- BM toggle works: landing hero switches to "Penyelidikan AI yang menyelesaikan kebanyakan masalah pelajar"; persisted via localStorage.
- Search error state verified live (backend not running): friendly message "Sesuatu tidak kena. Sila cuba lagi." + "Cuba semula" retry button, `role=alert`.
- Detail page fallback (unknown paper id): error + "Kembali ke hasil" back link.
- No horizontal overflow on any page at 360 / 768 / 1280 px (checked via scrollWidth > clientWidth across all 5 pages).
- Screenshots: `harry-360-landing.png`, `harry-768-dashboard.png`, `harry-1280-search-error.png` (this directory). Note: `vision_analyze` image-analysis backend returned 503 (model unavailable) during this session; screenshots captured and DOM-level layout assertions used instead.

## Files created / modified

Created:
- `src/i18n/index.tsx` — en/ms dict (~30 keys), `t()`, `LangProvider`/`useLang` (localStorage `studex-lang`)
- `src/components/Header.tsx` — nav + EN/BM `<select>` toggle
- `src/components/CredibilityBadge.tsx` — retracted/score/citation-band/predatory flags badge
- `src/app/login/page.tsx`, `src/app/signup/page.tsx` — placeholder email+password forms ("Not implemented yet" note)
- `src/app/dashboard/page.tsx` — Journal Search + Credibility Check tool cards, Transcription coming-soon (F04)
- `src/app/search/page.tsx` — search form -> `searchPapers` (POST /api/search), loading / error+retry / empty / results list (title, authors, year, citations, credibility badge), caches each paper to localStorage for detail page
- `src/app/search/[id]/page.tsx` — paper detail: credibility fields (score, citation band, retracted warning, predatory flags, metadata completeness, narrative), Export Markdown (downloads blob) / Export PDF buttons via `exportResults`

Modified:
- `src/app/layout.tsx` — LangProvider + Header + max-width main container
- `src/app/page.tsx` — landing hero + CTA to /login

Not touched: `/backend`, `/src/lib`, `/src/services`, `/docs`.

## Notes / risks

- Detail page reads the paper from localStorage (keyed `studex-paper-{id}`) written by the search page, because no GET-paper endpoint exists yet; flagged in code with a `ponytail:` comment — swap to a real endpoint when backend adds one.
- Export PDF button calls the endpoint but does not yet render a PDF client-side (backend returns stub content); Markdown download is fully wired (Blob + `studex-<filename>.md`).
- No new npm deps; shadcn/ui CLI not run (plain Tailwind buttons/inputs per brief).
- One local commit on `ui/frontend-polish` (branched from bc433de). No push, no remote ops.
