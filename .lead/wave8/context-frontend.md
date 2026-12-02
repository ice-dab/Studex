CONTEXT untuk goal-frontend.md (Wave 8, frontend-engineer).

REPO: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex. HEAD 8cc171a. Branch main. NO push, NO commit (lead yang commit).

Fakta repo yang sudah diverifikasi lead:
- src/components/dashboard-v2/ = DashboardApp.tsx (komposisi shell), Hero.tsx, PaperDetail.tsx, SearchResults.tsx, Sidebar.tsx, TopBar.tsx, data.tsx (NAV 5 item + PAPERS dummy), icons.tsx (V2Icon, V2LogoMark). Route sekarang: src/app/dashboard2/page.tsx render <DashboardApp/>.
- Nav lama ke /dashboard: AppShell.tsx:34, AuthPanel.tsx:92 (login sukses -> /dashboard), Header.tsx:35, onboarding/page.tsx:60. Semua tetap menunjuk /dashboard — cukup ganti isi src/app/dashboard/page.tsx.
- .v2-shell CSS ada di src/app/globals.css:38 (negate root layout main constraints). Header.tsx:15-16 punya guard isDashboardV2 = pathname === "/dashboard2" — WAJIB disesuaikan ke pathname "/dashboard" (grep isDashboardV2 di Header.tsx).
- Dashboard lama (src/app/dashboard/page.tsx): pola autentikasi client — getProfile() 401 -> clearSession + router.replace("/login"); getHistory({recent:true}) -> items; 404 profile -> tampilkan link /onboarding. SALIN pola ini ke v2.
- getHistory: src/lib/api.ts:102 -> { items: HistoryItem[], total, page, size, pages }. HistoryItem (src/lib/types.ts:70): id, title, purpose, derived_query, status, created_at. PURPOSE_LABEL (src/lib/types.ts:80). StatusPill komponen lama ada di src/components/StatusPill.tsx — boleh dipakai, atau pill v2 sendiri.
- getProfile: src/lib/api.ts:89 -> Profile (src/lib/types.ts:49: field, department, research_topic, level, study_year, preferred_language).
- Media Transcriber F2 SUDAH ADA: src/app/transcriber/page.tsx (upload, whisper, diarization, summarize, export) + backend/app/media.py. Jangan buat stub coming-soon untuk Media Transcriber — link sidebar ke /transcriber. OCR F3 belum ada (catat di laporan saja).
- Referensi v2 probe lokal: docs/reconstruction/dashboard/ (interaction-notes.md, ref-*.png, ref-views-text.json, ref-styles.json). Nav reference TIDAK berpindah view (dekorasi); kita sekarang mengubahnya jadi nav nyata — itu disengaja sesuai brief Wave 8, catat sebagai penyimpangan.
- Build: SELALU NEXT_DIST_DIR=.next-wave8 npm run build (memori: next build tanpa ini menabrak .next milik next dev). Tambahkan .next-wave8 ke .gitignore bila belum.
- E2E pola: scripts/tmp-probe-ref-dashboard.py (playwright sync, chromium, .nav-item locator).
- AppShell lama dipakai halaman lain (/library, /history, dst) — JANGAN diubah; v2 self-contained shell sendiri.
- RUN_ID resmi: abad514f-3c4d-4f0e-976b-caa006c4a438 — wajib literal di .lead/wave8/REPORT-WAVE8.md.
- Backup rule: bila menulis file sementara di /tmp, pakai nama unik bertimestamp (mis. /tmp/wave8-fe.<epoch>.tmp); jangan menulis ke backup milik tugas lain.

Urutan kerja yang disarankan: (a) pindahkan render v2 ke src/app/dashboard/page.tsx + redirect /dashboard2 -> /dashboard + fix Header guard; (b) sidebar 10 item + link router; (c) recent research nyata + profile; (d) coming-soon Literature Search state; (e) lint/typecheck/build; (f) E2E + screenshot; (g) tulis REPORT-WAVE8.md. Laporan dalam Bahasa Indonesia.
