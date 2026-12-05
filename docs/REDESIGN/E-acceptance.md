RUN_ID=ba5426b6-d989-4328-a30c-e2f7492f5231

# E — Acceptance Criteria (seluruh redesign, setelah M1..Mn)

Format: diberikan X, ketika Y, maka Z. Ukur = cara ukur / bukti wajib dilampirkan di laporan milestone.
Viewport uji: 390, 768, 1440 px, browser nyata, https://situdex.space.
Catatan: ADDENDUM menyebut nav global 6 item (Dashboard, My Library, Literature Search, Research Assistant, Media Transcribe, File Converter) + History di paling bawah = 7 entri total. Brief menulis "7 item + History"; E-01 mengunci 6 + History = 7 entri dan dikonfirmasi ke lead (lihat laporan).

## 1. Navigasi

E-01
- Diberikan: user login, buka /dashboard.
- Ketika: sidebar global dirender.
- Maka: urutan persis Dashboard, My Library, Literature Search, Research Assistant, Media Transcribe, File Converter, lalu History di paling bawah (terpisah di bawah grup). Tanpa dropdown "Research", tanpa "New Workspace".
- Ukur: Playwright `getByRole('navigation')` -> daftar link = 7 entri urutan itu; `count("New Workspace")=0`; `count([aria-haspopup])` di sidebar = 0; screenshot 3 viewport.

E-02
- Diberikan: viewport 390 px.
- Ketika: user buka menu (drawer).
- Maka: 7 entri sama, tap target >= 44 px, History tetap terakhir.
- Ukur: Playwright cek `boundingBox().height >= 44` per item.

E-03
- Diberikan: route tiap item nav.
- Ketika: diklik.
- Maka: tujuan sesuai, item aktif bertanda `aria-current`, status 200.
- Ukur: Playwright klik 7 item, assert URL + `aria-current="page"`.

## 2. Halaman proyek 3 panel

E-04
- Diberikan: project dengan >= 1 file.
- Ketika: buka halaman project di 1440 px.
- Maka: 3 panel: kiri daftar session, tengah chat role sessions (Literature Search, Research Assistant, Research Advisor), kanan Project Files + Project Instructions + Research Assets.
- Ukur: Playwright assert 3 region berlabel (`role=region`/aria-label); screenshot.

E-05
- Diberikan: viewport 390 / 768.
- Ketika: buka project page.
- Maka: panel tidak overflow; panel kiri/kanan jadi drawer/tab; chat tetap bisa dipakai.
- Ukur: `document.documentElement.scrollWidth - clientWidth = 0` (lihat E-18); tombol toggle panel ada.

E-06
- Diberikan: project tanpa dokumen instruksi.
- Ketika: user mulai session Literature Search.
- Maka: agent bertanya klarifikasi (topic, research question, field, level, year range, publication types, language); default hasil 25 atau jumlah yang diminta user.
- Ukur: tes E2E: respons pertama memuat >= 5 dari 7 pertanyaan; hasil search `len == 25` bila tak ada angka; `len == N` bila user minta N.

E-07
- Diberikan: project dengan file instruksi/rubric.
- Ketika: session Literature Search dimulai.
- Maka: kriteria diturunkan dari instruksi, pertanyaan klarifikasi lebih sedikit dari kasus E-06.
- Ukur: jumlah pertanyaan klarifikasi E-07 < E-06 pada tes yang sama.

E-08
- Diberikan: project dengan file dan instruksi.
- Ketika: Research Assistant / Research Advisor dipakai di project.
- Maka: konteks = file + instruksi project; jawaban beranotasi sitasi dari file project.
- Ukur: tes API: `citations` non-kosong dengan `file_id` milik project; pertanyaan tanpa dukungan dokumen tak menghasilkan sitasi palsu.

E-09
- Diberikan: project dengan run autopilot.
- Ketika: user start run dari project page.
- Maka: 8 stage (plan, search, read, outline, draft, verify, revise, export) tampil sebagai timeline, pause/resume/stop berfungsi, disclosure bisa dibuka; memakai endpoint existing `autopilot_routes.py`.
- Ukur: E2E: panggilan jaringan hanya ke `/api/projects/{pid}/autopilot/runs`, `/api/runs/{id}*`; 8 stage tampil.

## 3. Merge Scope + Advisor dan redirect

E-10
- Diberikan: fungsi Project Scope + Proposal Advisor.
- Ketika: M merge selesai.
- Maka: semua fungsinya tersedia di project page; halaman terpisah dihapus dari `src/app` (tidak ada `page.tsx` untuk `/workspace/[id]` scope lama dan `/research/advisor`).
- Ukur: `find src/app -name page.tsx` tidak memuat dua route itu; checklist fungsi lama vs baru (tabel di laporan) 100% tercentang.

E-11
- Diberikan: daftar URL lama: `/dashboard2`, `/workspace`, `/workspace/{id}`, `/workspace/{id}/project/{pid}`, `/research/advisor`, `/research/new`, `/tools/research`, `/tools/pdf`, `/transcriber`, `/rubric`.
- Ketika: tiap URL di-request di produksi.
- Maka: tak ada 404; redirect (307/308) ke halaman setara, atau 200.
- Ukur: `curl -sI -o /dev/null -w "%{http_code}"` per URL; assert tidak 404/5xx; tabel hasil di laporan.

## 4. Allow-list file tunggal

E-12
- Diberikan: backend jalan.
- Ketika: `GET` endpoint allow-list (path final ditetapkan di Deliverable B; harus publik-aman, tanpa rahasia).
- Maka: 200 + daftar ext per kategori (dokumen, media) memuat `pptx` dan `xlsx`.
- Ukur: tes pytest assert `pptx` dan `xlsx` ada di respons; `curl` produksi.

E-13
- Diberikan: file `.pptx` valid dan `.xlsx` valid.
- Ketika: upload ke project dan ke Library, lalu diajukan pertanyaan.
- Maka: kedua diterima (201), teks/tabel terekstrak, ask menghasilkan sitasi dari file itu. `.xlsx` malformed tidak menyebabkan 500 (file dilewati, nama tercatat di `skipped_files`).
- Ukur: tes pytest fixture pptx + xlsx; fixture malformed -> 200 + `skipped_files`.

E-14
- Diberikan: kode repo.
- Ketika: grep literal ekstensi.
- Maka: allow-list ext hanya didefinisikan di satu tempat BE (modul `backend/app/filetypes.py`, diimpor `workspace.py`/`media.py`; keputusan lead, konsisten D); FE tidak punya array ext hardcoded (membaca endpoint E-12).
- Ukur: `grep -rnE '"mp3".*"wav"|ACCEPTED_EXTS =|MEDIA_EXTS =' src backend/app` -> maks 1 definisi BE, 0 definisi FE kecuali fallback offline bertanda komentar.

## 5. Q&A 0 dokumen

E-15
- Diberikan: project tanpa dokumen.
- Ketika: user bertanya.
- Maka: 200; jawaban umum (ILMU) + hasil literature search; ditandai jelas "not document-grounded"; `citations` tidak mengklaim berasal dari dokumen.
- Ukur: pytest (extend pola `test_w21_ask_zero_docs*.py` tanpa mengubah tes existing -> tes baru terpisah); Playwright cek badge label terlihat.

E-16
- Diberikan: 4 kondisi: tanpa dokumen, LLM tak tersedia, timeout, input tidak valid.
- Ketika: Q&A dipanggil.
- Maka: FE menampilkan pesan berbeda per jenis: no-documents, LLM-unavailable, timeout, validation (masing-masing teks + kode error unik; bukan satu pesan generik). Jawaban fallback deterministik ditandai sebagai fallback.
- Ukur: 4 tes FE/E2E dengan mock status/kode; assert 4 string berbeda; pytest 422 -> validation, simulasi `ilmu_chat` raise -> LLM-unavailable.

## 6. Backend modul tunggal

E-17
- Diberikan: Research Assistant, Research Advisor, Literature Search dipakai global dan di project.
- Ketika: audit routing BE.
- Maka: tiap kapabilitas diimplementasi di satu modul (`research_assistant.py`, `advisor.py`, search existing); versi global dan project memanggil fungsi yang sama; tidak ada file/modul baru yang menduplikasi.
- Ukur: `git diff --stat production..HEAD -- backend/app` tak menambah modul paralel; review: `grep -rn "def ask_question\|def evaluate\|def bm25_rank" backend/app` = 1 definisi masing-masing.

## 7. Gerbang kualitas dan regresi

E-18
- Diberikan: setiap milestone.
- Ketika: gerbang dijalankan.
- Maka: `npm run build` (`next build`) exit 0; typecheck (`npx tsc --noEmit`) 0 error; lint sesuai konfigurasi repo exit 0; pytest backend semua lulus.
- Ukur: log perintah + exit code di laporan. Jumlah tes setelah >= sebelum.

E-19
- Diberikan: tes existing scoring, credibility, advisor, BM25 grounding, autopilot, w19.
- Ketika: full suite dijalankan setelah semua milestone.
- Maka: 100% lulus; file tes `test_w13_*`, `test_w14_f6_grounding.py`, `test_wave6.py`, `test_w19_*`, `test_w21_*` tidak dimodifikasi; `scoring.py`, `credibility.py` byte-identik.
- Ukur: `git diff production..HEAD --stat -- backend/tests/test_w13_* backend/tests/test_w19_* backend/app/scoring.py backend/app/credibility.py` kosong; `git diff` pada `advisor.py` hanya menyentuh jalur non-kriteria (kriteria/probes tidak berubah, review manual); pytest `-q` 0 failed.

E-20
- Diberikan: advisor dan research assistant dengan fixture existing.
- Ketika: dijalankan setelah redesign.
- Maka: output checklist advisor dan ranking BM25 identik dengan sebelum redesign.
- Ukur: golden compare pada fixture tes existing (lulus tanpa edit ekspektasi).

## 8. Nama/domain lama

E-21
- Diberikan: kode FE aktif (`src/`, `next.config.mjs`, `amplify.yml`).
- Ketika: grep.
- Maka: `studex-app.vercel.app`, `onrender.com`, `localhost:8000` = 0 hasil.
- Ukur: `grep -rnE "studex-app\.vercel\.app|onrender\.com|localhost:8000" src next.config.mjs amplify.yml | wc -l` = 0. Dikecualikan: `.env.example`, README, `scripts/`, `docs/`, `.lead/` (bukan kode FE aktif).

E-22
- Diberikan: build produksi di Amplify.
- Ketika: bundle diperiksa.
- Maka: semua request API menuju `https://api.situdex.space`; tidak ada request ke domain lama.
- Ukur: Playwright rekam network di situdex.space: semua host API = `api.situdex.space`.

E-23
- Diberikan: UI tampil.
- Ketika: user melihat brand.
- Maka: teks tampil menyebut "Situdex" (title, sidebar, login/signup, landing); nama di greeting dashboard = nama di kartu sidebar.
- Ukur: `grep -rn "Studex" src` pada string tampil = 0 (kecuali storage key internal yang didokumentasikan di DECISIONS.md); Playwright bandingkan teks greeting vs kartu sidebar.

## 9. Responsif

E-24
- Diberikan: halaman landing, login, dashboard, library, search, assistant, transcribe, converter, project, history, settings.
- Ketika: dibuka di 390, 768, 1440 px.
- Maka: horizontal overflow 0 px di semua.
- Ukur: Playwright `document.documentElement.scrollWidth - document.documentElement.clientWidth === 0` per halaman per viewport; tabel hasil 11x3.

## 10. Transcriber dan converter

E-25
- Diberikan: kunci STT belum dikonfigurasi.
- Ketika: user buka Media Transcribe.
- Maka: UI menampilkan "transcription not configured", upload dinonaktifkan atau ditolak jelas; tidak ada job menggantung.
- Ukur: Playwright + pytest (tanpa env key -> status "not configured").

E-26
- Diberikan: kunci STT tersedia (bila BLOCKERS dipenuhi).
- Ketika: upload mp3 dan mp4 pendek.
- Maka: transkrip non-kosong; mp4 diekstrak audionya via ffmpeg.
- Ukur: E2E produksi dengan sampel; `ffmpeg -version` di EC2 tercatat. Bila kunci belum ada: status BLOCKED di laporan, bukan lulus.

E-27
- Diberikan: file PDF.
- Ketika: konversi di https://situdex.space/ (File Converter).
- Maka: sukses tanpa "Failed to fetch".
- Ukur: E2E produksi, screenshot hasil + status HTTP 200 `/api/pdf/convert`.

## 11. Migrasi database

E-28
- Diberikan: revision Alembic baru (mis. kolom `role` pada `ask_sessions`).
- Ketika: di-review.
- Maka: punya `upgrade()` dan `downgrade()` berfungsi; tidak drop data user (kolom dideprecate, bukan dihapus).
- Ukur: baca revision; tes `upgrade head` -> `downgrade -1` -> `upgrade head` pada DB uji, tanpa error.

E-29
- Diberikan: Neon branch dari Studex-Sydney.
- Ketika: migrasi dijalankan sebelum produksi.
- Maka: `upgrade` dan `downgrade` sukses di branch dulu; baru diterapkan ke produksi; row count tabel user sebelum = sesudah.
- Ukur: log perintah branch (id branch, tanpa secret), `SELECT count(*)` tabel utama sebelum/sesudah.

## 12. Deploy dan keamanan

E-30
- Diberikan: gerbang lulus, push ke `production`.
- Ketika: Amplify build + update server selesai.
- Maka: situdex.space 200; `GET https://api.situdex.space/api/health` 200; log backend tanpa error baru; verifikasi browser nyata di 390/768/1440.
- Ukur: `curl` status, tail log, screenshot. Regresi -> git revert + redeploy, dicatat.

E-31
- Diberikan: seluruh dokumen dan kode redesign.
- Ketika: scan rahasia.
- Maka: tidak ada key/token/credential di repo atau laporan; Vercel/Render tidak diubah; DNS/MX/SPF tidak disentuh.
- Ukur: `grep -rnEi "(api[_-]?key|secret|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}" docs src backend/app` = 0; git diff tak memuat file deploy Vercel/Render.

E-32
- Diberikan: keputusan, blocker, rekomendasi.
- Ketika: tiap milestone selesai.
- Maka: `docs/DECISIONS.md`, `BLOCKERS.md`, `docs/RECOMMENDATIONS.md` diperbarui (pilihan provider STT, key name, kelemahan scoring/advisor ke RECOMMENDATIONS, bukan diubah).
- Ukur: diff dokumen per milestone memuat entri tanggal.

Jumlah kriteria: 32 (E-01..E-32).
