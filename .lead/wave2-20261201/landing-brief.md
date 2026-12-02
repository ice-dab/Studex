# LANDING PAGE BRIEF — Wave 2 addendum (founder-approved, from Lovable reference)

Priority: AFTER Wave-2 core work completes, frontend (Harry) implements this on `ui/frontend-polish`.
Scope: redesign public landing at `/`; move app pages (login/signup/dashboard/search/paper) under `/app/*` (adjust Header links + middleware/redirects so old routes still resolve). Deploy plan later maps /app to a separate subdomain.

## Design spec (exact, from reference screenshot)
- Light theme, editorial academic SaaS, warm paper minimalism, centered column max-w ~840px.
- Colors: page bg #FAF9F6, cards #FFFFFF, input bg #F6F5F1, step icon badges #E8F3F0, primary teal #0F6E5D (hover #0C594B), ink #18181B, body #57534E, muted #78716C, borders #EAE8E3/#E5E3DD/#F0EEE9, active filter pill #141413 bg + white text.
- Badges: Credible (#EBF7F2 bg / #B8E2D0 border / #0F6E5D text), Check venue (#FEF6E7 / #F2D29B / #9A5B13), Retracted (#FDF0F0 / #F2C2C2 / #B42318).
- Typography: display serif (Source Serif 4 or Newsreader) hero h1 ~44-48px weight 400 lh 1.12, one italic teal word; Inter for UI. Eyebrow 11px/600/uppercase/tracking .08em teal.
- Header 64px hairline bottom: 28px teal rounded-square logo + "Studex" 16px semibold; center links How it works / Credibility rubric / FAQ; right segmented EN|BM toggle (existing i18n) + CTA "Get early access".
- Hero: eyebrow -> h1 -> subtitle (16px #57534E max-w 540px) -> demo card.
- DEMO CARD (key, must be functional): white rounded-xl border #E5E3DD soft shadow p-5; search box (#FAF9F6, 44px, icon + sample query); filter pills All(active dark)/Credible/Check/Flagged that actually filter; 3 sample paper rows (serif title + sans metadata "Year · Journal · Citations", right credibility badge); disclaimer 12px muted below.
- How-it-works: 3 equal columns gap-9, 28px #E8F3F0 icon badge + step number, bold title, short body.
- Rules: no gradients/glassmorphism/emoji; contrast >=4.5:1; mobile-first 360px (columns stack, nav collapses); EN default + BM toggle; update globals.css tokens to this palette; dashboard keeps current styling.
- Acceptance: tsc --noEmit clean; all routes 200 locally; filter pills functional; commit author Harry (harry555gunawan@gmail.com).
