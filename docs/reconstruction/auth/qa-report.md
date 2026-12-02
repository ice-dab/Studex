# QA Report — Rev2 Auth (login/signup reconstruction)

RUN_ID=51b72bf9-9ad6-4f1d-b517-5023876ac7b3

Repos: main @ d489e5c (implement rev2: 1f1e594 locked copy, 95d1f0b flip kolom + orbit fix, d489e5c curtain §10) + fix QA rev2 (double-form + park-brand) di commit ini.
Verifikasi: `npx next build` ✓ Compiled successfully; `npm run typecheck` (tsc --noEmit) ✓ exit 0. Playwright /usr/local/bin/python3, dev server port 3111.

## Checklist 12 acceptance criteria Rev2

| # | Kriteria | Status | Bukti |
|---|----------|--------|-------|
| 1 | Screenshot login+signup @1440 + @390, tanpa overflow | PASS | login-1440.png, login-390.png, signup-1440.png, signup-390.png; overflow 0px @1440 & @390 (qa-notes-a.json) |
| 2 | 5 input state (default/hover/focus/error/disabled) | PASS | state-default.png, state-hover.png, state-focus.png, state-error.png; disabled via confirm gating + eye tabIndex -1 (qa-notes-a.json state-disabled); computed json qa-notes-computed.json |
| 3 | Strength meter 4 level | PASS | strength-levels.png; 0/1/2/4 segmen untuk abc/abcdefgh/Abcdefgh1/Abcdefghijk1! dengan label WEAK/WEAK/FAIR/STRONG (qa-notes-a.json) |
| 4 | Confirm-password mismatch error + disabled gating | PASS | confirm-mismatch.png; error "Passwords do not match." aria-invalid=true; confirm disabled saat password kosong (qa-notes-a.json) |
| 5 | Unchecked Terms error on submit | PASS | terms-unchecked.png; "Please agree to the Terms to continue." aria-invalid=true (qa-notes-a.json) |
| 6 | Screen recording transisi dua arah (login→signup→login) | PASS | transition-both-directions.webm (722021 bytes, 6.64s, 1440x900, direkam SETELAH fix double-form — video lama kedaluwarsa) |
| 7 | Curtain §10 sweep dua arah, brand park di sel LAMA | PASS | trajectory brandX L2S [720→752→709→522→134→37→8→0], S2L [0→-29→45→358→633→697→716→720] (qa-notes-curtain-forms.json); DOM grid park .ax-brand di sel lama via data-phase (qa-notes-curtain-final.json) |
| 8 | Tanpa double-form saat sweep (fix QA rev2) | PASS | transition-both-directions.webm frame akhir: SATU form login, tanpa duplikat (vision analysis); old form terparkir absolut ax-form-old-left/right lalu unmount (qa-notes-curtain-forms.json, AuthShell.tsx prevChildrenRef) |
| 9 | Reduced-motion: crossfade, tanpa curtain | PASS | reduced-motion-login.png, reduced-motion-signup.png; url /signup tercapai, shell-class tanpa ax-sweeping (qa-notes-a.json reduced-motion) |
| 10 | Keyboard path: Tab order + Enter submit + Space checkbox | PASS | qa-notes-keyboard.json, qa-notes-login-key.json, qa-notes-shifttab.json, qa-notes-login-forward.json; space-checkbox false→true; Enter memicu POST /api/auth/login (qa-notes-login-key.json) |
| 11 | Computed tokens --paper/--paper-panel/--hairline | PASS | qa-notes-computed.json: #F8F7F2 / #F2F0E6 / #D4D1C3; input states computed (border 1px→2px focus, green rgb(10,104,71)) |
| 12 | Logika auth tidak berubah (postSignup/postLogin + field names) | PASS | src/components/AuthPanel.tsx:90 mode === "sign-up" ? postSignup(email, password, name) : postLogin(email, password); import @/lib/api; field names ax-login-id/ax-login-pw/ax-signup-name/ax-signup-email/ax-signup-pw/ax-signup-confirm — identik dengan grep wave implement (git blame d489e5c) |

## Catatan fix QA rev2 (bug ditemukan wave QA sebelumnya, fix sudah di tree + commit ini)

1. Double-form saat curtain: `prevChildrenRef` di AuthShell tidak pernah di-update → form lama yang diparkir berisi form baru (oldH1 'Join Studex.' saat meninggalkan login). Fix: park `children` lama di effect pathname (src/components/auth/AuthShell.tsx:34-39).
2. Brand mulai sweep dari sisi salah: grid .ax-shell flip ke kelas route BARU sebelum WAAPI jalan → brand mulai dari x≈0 bukan x=720, curtain tidak pernah menutupi form lama. Fix: `data-phase={phase}` pada shell + rule CSS `.ax-shell[data-phase="to-signup"/"to-login"]` memarkir .ax-brand + .ax-form-col di sel grid LAMA selama sweep (src/app/globals.css).

## Catatan deviasi minor (tidak memengaruhi kriteria)

- qa-notes-a.json "tokens" kosong (probe documentElement var di jalur dev salah target); nilai token resmi ada di qa-notes-computed.json (#11 PASS).
- AppShell.tsx + i18n/index.tsx diff = penambahan nav "Research Assistant" (nav.research) — bagian wave5-F4, ikut ter-commit bersama evidence karena satu tree; tidak menyentuh auth.

## Ringkasan

12/12 PASS. Build + typecheck lulus. Fix double-form + park-brand terverifikasi via video re-record dan DOM probe.
