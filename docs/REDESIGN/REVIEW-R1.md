RUN_ID=ba5426b6-d989-4328-a30c-e2f7492f5231

# REVIEW KONSISTENSI DELIVERABLES A-E (Fase 1) — ROUND 2

Reviewer: Backend Engineer (Web Studio). Scope: A, B, C, E saja (D ditulis PM paralel — di-review lead).
Basis verifikasi: repo `~/Documents/project_tunedintech.com/Studex-prod`, branch `production`, HEAD `965effe` (2026-12-04). Semua bukti = `ls`/`grep`/`sed -n` nyata dijalankan ulang saat review ini (bukan dari ingatan).
D tidak di-review di file ini.

Ringkas angka temuan: OK = 21, SALAH = 2, INKONSISTEN = 3, GAP = 6.

---

## BAGIAN 1 — VERIFIKASI 10 KLAIM PATH/ENDPOINT/FAKTA TERPENTING (A & B)

Setiap klaim di bawah diverifikasi ulang dengan grep/sed nyata terhadap repo.

### T1. `autopilot_routes.py` = file, bukan direktori
- Klaim A (temuan koreksi, L9) & B (§12): `autopilot_routes.py` file; ADDENDUM menyebut `autopilot_routes/` (direktori) = keliru.
- Bukti: `ls backend/app/autopilot*` → `autopilot_export.py`, `autopilot_routes.py`, `autopilot_sources.py`, `autopilot_stages.py`, `autopilot_worker.py` (5 file, tidak ada direktori).
- Verdict: **OK**.

### T2. `projects.py` ask_general (A: L813-822; bug ADDENDUM ~L783/L799 = kondisi pra-fix)
- Klaim A L33 + B §12: fix 0 dokumen sudah ada di production (commit `e0ae7d5`), cabang `if not all_chunks` L813-822 → `ask_general`.
- Bukti: `grep -n ask_general backend/app/projects.py` → L34 (import) dan L816 (`result = ask_general(req.question)`); `sed -n '808,825p'` menunjukkan blok `if not all_chunks:` dengan komentar `BUG 2 (TASK-2026-12-03-BUGSITUDEX)`. `git show --stat e0ae7d5` → `fix(ask): 0 documents in scope -> 200 general answer (BUG 2)`; `general_ask.py` ada (`def ask_general` L49, mode `"general"` L54/L57). (Baris persis L816, bukan rentang 813-822 penuh — akurat secara substansi.)
- Verdict: **OK** (fix nyata; bug asli ~L783/L799 kini sudah tidak raise 400).

### T3. Advisor endpoints `L145` / `L373`
- Klaim A L27 & B §3/§6: `POST /api/research/advisor` (L145), `/advisor/grounded` (L373), `evaluate()` L112.
- Bukti: `grep -nE "@router.(post|get)" backend/app/advisor.py` → `145:@router.post("/advisor", ...)`, `373:@router.post("/advisor/grounded", ...)`; `sed -n '112p'` → `def evaluate(chunks: ...)`.
- Verdict: **OK** (persis).

### T4. Filetypes source of truth BARU (backend)
- Klaim B §7: `backend/app/filetypes.py` baru + `GET /api/filetypes`; `workspace.py` L22 & `media.py` L35 derive dari sana.
- Bukti: `ls backend/app/filetypes.py` → **No such file or directory** (belum ada — benar, karena ini rencana B, bukan klaim "sudah ada"). `grep ALLOWED_EXTS` → `workspace.py:22` 12 ext (pdf,docx,txt,md,png,jpg,jpeg,mp3,wav,m4a,mp4,pptx); `grep MEDIA_EXTS` → `media.py:35` 4 ext (mp3,wav,m4a,mp4). FE `src/lib/accepted.ts` = ACCEPTED_EXTS [pdf,md,txt,docx,pptx] dengan komentar xlsx dikecualikan (sesuai klaim). `grep -rn "GET /api/filetypes\|/api/filetypes" backend/app` = 0 (endpoint belum ada — konsisten sebagai rencana).
- Catatan inkonsistensi kecil antar-dokumen: A (L29, baris "workspace (files)") menulis rencana "`workspace.py` jadi source of truth (baris allow-list tunggal)", sedangkan B §7 menulis source of truth = modul baru `filetypes.py` tempat `workspace.py` derive. Dua-duanya EVOLVE (bukan paralel), tapi arah modul berbeda. E-14 (L98) ikut B: "hanya didefinisikan di satu tempat BE (`workspace.py`)" — literalnya menunjuk `workspace.py`, padahal definisinya akan pindah ke `filetypes.py` dan `workspace.py` hanya derive. Lihat INKONSISTEN #3.
- Verdict: **OK** (fakta dasar akurat; lihat INKONSISTEN #3 untuk perbedaan redaksional A vs B vs E-14).

### T5. `/dashboard2` redirect
- Klaim A L34 & B §8: `dashboard2/page.tsx` = `redirect("/dashboard")`, Wave 8 comment.
- Bukti: `cat src/app/dashboard2/page.tsx` → persis `redirect("/dashboard")` + comment `// Wave 8: dashboard v2 moved to /dashboard; /dashboard2 is a legacy alias.` AppChrome `v2/AppChrome.tsx:30` match `p === "/dashboard2"` (deteksi path aktif, bukan link — sesuai klaim B).
- Verdict: **OK**.

### T6. `AskSession` role-less
- Klaim A L28 & B §3: `db.py:338` `AskSession` tanpa kolom `role`; `scope_type` `"workspace"|"project"` L339-346; rencana tambah kolom `role` nullable (Alembic reversible).
- Bukti: `grep -n "class AskSession" backend/app/db.py` → L338; `sed -n '338,349p'` → kolom: id, user_id, scope_type (L346, default "workspace"), scope_id, title, created_at. `grep -n role backend/app/db.py` = 0 hit.
- Verdict: **OK** (persis).

### T7. i18n keys nav
- Klaim A L35 & B §2: key `history` sudah ada di `dashboard-v2/i18n.ts` L16; nav existing = `nav.tsx:15` NAV (dashboard/research-dropdown/converter/settings) + `RESEARCH_OPTIONS` L32 (new-modal, literature, library, workspace, assistant, transcriber, history).
- Bukti: `sed -n '1,45p' src/components/dashboard-v2/nav.tsx` → persis NAV 4 item (research = "dropdown trigger, bukan link") + RESEARCH_OPTIONS 7 entri; `i18n.ts:16` → `history: ["History", "Sejarah"]`; L8-16 memuat key new/literature/library/workspace/assistant/transcriber/history (label "New workspace" + modal w11).
- Verdict: **OK** (fakta akurat).

### T8. 8 file fallback `localhost:8000`
- Klaim A L39 & B §9: 8 file FE memakai `?? "http://localhost:8000"`.
- Bukti: `grep -rn "localhost:8000" src` → persis 8 file: `tools/research/page.tsx:12`, `tools/pdf/page.tsx:25`, `library/page.tsx:14`, `dashboard-v2/shared.ts:86`, `lib/workspace.ts:6`, `lib/api.ts:20`, `lib/research-ai.ts:5`, `lib/profile.ts:8`. (`.env.example:10` + `README.md:18` tercatat di A sebagai non-kode — terverifikasi juga.)
- Verdict: **OK** (persis 8, baris-baris cocok).

### T9. `next.config.mjs` connectSrc
- Klaim B §9: connectSrc memuat `http://localhost:8210`, `http://localhost:8000`, `127.0.0.1:8210` + apiOrigin dari env; hanya `headers()`, tanpa `redirects()`.
- Bukti: `cat next.config.mjs` → connectSrc = `['self', apiOrigin, "http://localhost:8210", "http://localhost:8000", "http://127.0.0.1:8210"]`; `nextConfig` hanya `async headers()`. (Klaim A L38 "hanya headers() (tanpa redirects())" terverifikasi sama.)
- Verdict: **OK**.

### T10. Autopilot FE belum ada
- Klaim A L19 & B §6: `grep -ril autopilot src` = 0 hasil.
- Bukti: `grep -ril autopilot src | wc -l` → 0.
- Verdict: **OK**.

### Klaim pendukung lain (sampling verifikasi R1 yang diulang)
- T11. `autopilot_worker.py:27` STAGES 8 stage persis + endpoint `autopilot_routes.py` L130/149/190/253/284/312/326/340/362/396/412/432/451/473/488/511 → semua cocok dengan grep `@router.` nyata (16 endpoint). `autopilot_stages.py:39` `ALLOWED_VERIFY_HOSTS = ("api.crossref.org", "api.openalex.org")`, L107 `p.is_retracted`. **OK**.
- T12. `main.py` include_router L113-114 (autopilot_router + autopilot_sources_router), `POST /api/search` L248, `/api/credibility` L262, auth L348/L363, profile L394/L412, history L430, topics L478, research/start L528, run L548, draft L679/L711 → semua cocok. **OK**.
- T13. `research_assistant.py:313` `@router.post("/ask")`, prefix `/api/research` (L35), pptx handler L125 (`row.kind == "pptx"`). `projects.py:35` import `ask_question, doc_chunks`. **OK**.
- T14. `MAX_FILE_BYTES = 25 * 1024 * 1024` (projects.py L20) — klaim C Journey 2 "MAX 25 MB" **OK**.
- T15. `media.py` L37 `_FFMPEG = shutil.which("ffmpeg")`, L45 mp4→wav, L66 `transcribe_audio`, endpoints L169/L210/L236/L292; requirements L12-14 python-pptx/faster-whisper/av (openpyxl TIDAK ada — konsisten dengan klaim A gap). **OK**.
- T16. Halaman FE: `find src/app -name page.tsx` = 25 page; tidak ada page "Project Scope" (grep "Project Scope" src = 0 — sesuai klaim B §5). Route yang ada persis seperti peta A/B. **OK**.

### SALAH (dengan bukti grep nyata)

- **SALAH #1 (A-audit.md L33, baris "Q&A 0-dokumen")**: A menulis `errorKind` `src/lib/api.ts:145` (4 jenis not_found/forbidden/server/offline). Fungsi `errorKind` TIDAK ada di `src/lib/api.ts` — lokasi aslinya `src/lib/workspace.ts:145` (`grep -n errorKind src/lib/*.ts` → hanya `workspace.ts:145`, tipenya memang `"not_found" | "forbidden" | "server" | "offline"`). Substansi klaim benar (4 jenis itu saja, belum ada no-documents/LLM-unavailable/timeout/validation), tapi path+baris salah dokumen file. Perlu koreksi path di A.
  Bukti: `grep -n "errorKind" src/lib/api.ts` = kosong; `grep -n "errorKind" src/lib/workspace.ts` → `145:export function errorKind(e: unknown): "not_found" | "forbidden" | "server" | "offline"`.

- **SALAH #2 (C-journey.md L18, Journey 1 langkah 4)**: C menulis `GET /api/workspaces` "(auto-create workspace default, idempotent)". FAKTA REPO: auto-create SUDAH DIHAPUS — `projects.py:258-260` docstring: `"""W20: tanpa auto-create "My Workspace" — list kosong berarti benar-benar kosong. Legacy "My Workspace" (row lama) tetap dikembalikan bila berisi ..."""`. Perilaku "idempotent auto-create" tidak ada di kode production.
  Bukti: `sed -n '258,261p' backend/app/projects.py`.
  Dampak: journey onboarding pengguna baru sebenarnya berakhir TANPA workspace sampai user membuatnya (C Journey 2 langkah 1 sendiri menulis "Buat workspace (bila belum)" — dua langkah ini kontradiktif internal di C). Perlu revisi C.

---

## BAGIAN 2 — KONSISTENSI SILANG B vs C vs E

- **INKONSISTEN #1 — Jumlah entri nav global**: E L7-L14 (E-01) mengunci "6 item + History di paling bawah = 7 entri", pengukuran `getByRole('navigation')` link = 7. B §2 tabel memuat 7 item + baris "tetap | Settings" = 8 entri yang dapat diklik. ADDENDUM §1 memang menyebut 6 item + History dan tidak menyebut Settings; tapi Settings adalah route nyata (`/settings` ada di nav existing). Ambiguitas "7 vs 8" akan membuat E-01 gagal di pengukuran bila Settings ikut dihitung atau gagal UX bila Settings hilang.
  Rekomendasi: samakan — E-01 tulis eksplisit "7 item quick-use + Settings terpisah (di luar grup quick-use, tidak dihitung sebagai entri quick-use)" dan/atau B §2 beri catatan Settings di luar scope pengukuran E-01.

- **INKONSISTEN #2 — Redirect map tidak lengkap & tidak sinkron**: A L38 (baris "redirect URL lama") menyatakan URL yang akan hilang perlu redirect: `/workspace`, `/workspace/[id]`, `/research/advisor`, `/research/new`, `/tools/research`, `/tools/pdf`, `/transcriber`, `/rubric` — mekanisme `redirects()` di `next.config.mjs`. B §5 redirect map HANYA memuat 4 baris (`/research/advisor`, `/research/new`, `/dashboard2`, varian query scope) — dan dua di antaranya BILANG TIDAK MENGHAPUS rute lain (B §2: `/tools/pdf`, `/tools/research`, `/transcriber` tetap dipakai sebagai nav global; B tidak merencanakan menghapus `/workspace` maupun `/workspace/[id]`). E-11 (L76) memakai daftar E sendiri yang LEBIH LUAS: termasuk `/workspace`, `/workspace/{id}`, `/workspace/{id}/project/{pid}`, `/tools/research`, `/tools/pdf`, `/transcriber`, `/rubric` dengan syarat "tak ada 404; redirect atau 200". Tiga dokumen, tiga daftar berbeda.
  Catatan fakta: `/workspace`, `/workspace/[id]`, `/tools/*`, `/transcriber` tidak direncanakan dihapus oleh B (route tetap hidup) → E-11 akan lulus otomatis (200), tapi A mengklaim URL itu "akan hilang" — klaim A L38 tidak akurat terhadap rencana B. Perlu penyelarasan: daftar final URL yang benar-benar hilang (menurut B hanya `/research/advisor` + varian query) vs URL yang tetap hidup.
  Bukti: A L38; B §2 (route `/tools/pdf` dst. tetap di nav), B §5 tabel 4 baris; E-11 L76.

- **INKONSISTEN #3 — Lokasi source of truth allow-list**: A L29 → "`workspace.py` jadi source of truth"; B §7 → modul baru `backend/app/filetypes.py` sebagai source of truth, `workspace.py` derive; E-14 L98 → "hanya didefinisikan di satu tempat BE (`workspace.py`); `media.py` mengimpor". Tiga rumusan berbeda tentang file mana yang jadi definisi tunggal. Substansi sama (satu tempat di BE), tapi kontrak E-14 (grep `ACCEPTED_EXTS =|MEDIA_EXTS =` maks 1 definisi BE) perlu tegas menyebut nama file final agar tes E-14 deterministik. Rekomendasi: kunci ke `filetypes.py` (mengikuti B, dokumen paling rinci) dan perbaiki redaksi A + E-14.
  Bukti: A L29; B §7 L130; E-14 L98.

- Konsistensi yang LOLOS cek silang (OK):
  - Panel halaman proyek: B §4 (kiri session/role, tengah chat, kanan Files/Instructions/Research Assets) = C Journey 3 = E-04 (3 region). Konsisten, termasuk daftar role (search/assistant/advisor) + Autopilot di kiri (B) — E-04 hanya menyebut 3 role chat di tengah (tanpa autopilot); E-09 membahas autopilot terpisah. Tidak kontradiksi.
  - Error-state kinds: C L50 menyebut set {no documents, LLM unavailable, timeout, file rejected, STT not configured, offline/rate-limit}; E-16 mengunci 4 (no-documents, LLM-unavailable, timeout, validation) + fallback labeling. C memuat superset yang memuat E; tidak kontradiksi (E lebih ketat untuk Q&A). Konsisten.
  - Journey autopilot (C Journey 4): semua endpoint/linenumber cocok dengan grep nyata (brief L130/149, runs L190 status 202, events L284 dengan `after`/`limit`/`has_more` polling, pause/resume/stop L312/326/340, retry-stage L362, artifacts L396, versions L432/451/473, draft L488, disclosure L511). Konsisten dengan B §6. OK.
  - Allow-list 5 definisi (B §7) = A L32 = fakta repo (workspace.py:22, media.py:35, accepted.ts, transcriber/page.tsx:12 + accept= L244, project page accept= L241 dari ACCEPTED_EXTS). OK.
  - `POST /api/projects/{pid}/documents/from-paper` projects.py:592 (B §3, C J2 langkah 5) — terverifikasi L592 status 201. OK.

---

## BAGIAN 3 — ATURAN KERAS

- Scoring/credibility/advisor criteria/BM25: A (L6, baris scoring L24 "PRESERVE penuh", credibility L25 "PRESERVE penuh", advisor L27 "PRESERVE kriteria checklist", research_assistant L26 "PRESERVE BM25"), B (§5 header, §6 kolom konservasi "PRESERVE BM25 grounding" / "PRESERVE criteria/checklist", §7 note research_assistant L313 kind check), C (J3 "criteria PRESERVE", J4 "probe rubrik deterministik BM25 (criteria PRESERVE)"), E (E-19, E-20 golden compare + `scoring.py`/`credibility.py` byte-identik). Tidak ada satu pun dokumen merencanakan perubahan kriteria; kelemahan diarahkan ke RECOMMENDATIONS (E-32). **TIDAK DILANGGAR**.
- Tes `autopilot_*` / `test_w19*`: A L6, B §6 ("tes `autopilot_*` TIDAK disentuh"), C (catatan konservasi Journey 4), E (E-19 file list tidak dimodifikasi; E-15 eksplisit "extend pola ... tanpa mengubah tes existing -> tes baru terpisah"). `ls backend/tests` → test_w19_* (7 file) + test_w21_* ada; tidak ada rencana rewrite. **TIDAK DILANGGAR**.
- Implementasi paralel: semua rencana memakai kata EVOLVE + endpoint/modul existing (A kolom rencana, B §6 "tidak fork modul BE baru", E-17 audit `git diff --stat` tidak menambah modul paralel + 1 definisi `ask_question`/`evaluate`/`bm25_rank`). Satu-satunya "modul baru" = `filetypes.py` (metadata allow-list — bukan kapabilitas duplikat; B §7 menyatakan konstanta lama tetap eksis sebagai derive, import lama tidak putus). **TIDAK DILANGGAR**.
- Push/commit: tidak ada instruksi push di A/B/C; E-30 menyebut "push ke `production`" tapi itu ACCEPTANCE CRITERIA untuk fase implementasi (gerbang lulus → deploy), bukan perintah menulis dokumen. Tidak ada dokumen yang menyuruh push sekarang. **TIDAK DILANGGAR** (catatan: E-30 konsisten dengan ADDENDUM §5 yang memang mewajibkan deploy saat gerbang lulus).
- Secret/credential: `grep -rnEi "(api[_-]?key|secret|token|password)...{16,}" docs/REDESIGN/` = 0 hit. Dokumen hanya menyebut NAMA env var (`ILMU_API_KEY`, `NEXT_PUBLIC_API_BASE_URL`) — bukan nilai. E-26 menyebut "id branch, tanpa secret". **TIDAK DILANGGAR**.
- Bahasa: A/B/C/E berbahasa Indonesia, istilah teknis Inggris. RUN_ID literal `ba5426b6-d989-4328-a30c-e2f7492f5231` ada di baris 1 keempat file. **OK**.

---

## BAGIAN 4 — KELENGKAPAN KONTRAK MILESTONE TEKNIS DARI B (untuk FE)

Perubahan BE yang direncanakan B dan kejelasan kontraknya bagi FE:

1. `GET /api/filetypes` (B §7): respons JSON sudah dideskripsikan (`{document, audio, video, image, research_ask, converter}` + `max_mb`), publik tanpa auth. Cukup jelas — tapi B tidak menulis STATUS CODE eksplisit (implisit 200) dan tidak menulis bentuk error (bila BE down → FE fallback statis, disebut). **GAP kecil**: tambah "200 OK; tanpa body error khusus (fallback FE)". E-12 menguji 200 + isi. Acceptable.
2. Kolom `role` di `ask_sessions` (B §3): migrasi Alembic reversibel, nullable default NULL, session lama = plain ask; `GET .../ask/sessions` diberi filter `?role=`. **GAP**: B tidak mendefinisikan (a) payload `POST .../ask` baru — apakah FE mengirim `role` di body request? (b) nilai enum role yang sah (`search|assistant|advisor`? — C memakai 3 role + autopilot, E-04 menyebut 3 role; autopilot tidak butuh session role karena pakai runs endpoint sendiri); (c) apakah respons ask memuat `role` balik. Tanpa (a)-(b), FE tidak bisa mengimplement dengan pasti. Perlu dilengkapi sebelum milestone role-session.
3. `POST /workspaces/{wid}/projects/{pid}/ask` 0-dokumen: payload respons `mode: "general"` + penanda not-grounded — A (L33) menyebut FE perlu mode `general` + alasan degradasi, tapi B tidak menuliskan skema respons baru (nama field penanda "not document-grounded" belum didefinisikan: flag boolean? field `grounded: false`? string mode?). **GAP**: B perlu mendefinisikan field respons (mis. `mode: "general" | "ilmu" | "extractive"`, `grounded: boolean`, `degraded_reason?: "ilmu_unavailable"`) dan FE `WsAskResponse` (workspace.ts:63) ikut diperbarui.
4. Error kinds Q&A (no-documents/LLU-unavailable/timeout/validation): C L50 + E-16 mengharuskan FE memetakan kode berbeda, tapi TIDAK ADA dokumen yang mendefinisikan BENTUK error dari BE (HTTP status + kode error di body) untuk tiap jenis — backend saat ini `general_ask.py` "never raises" (A L33 gap d), sehingga "LLM unavailable" saat ini tidak terdeteksi FE sama sekali. **GAP (paling material)**: butuh kontrak: mis. respons 200 + `mode: general` + `degraded_reason`, ATAU 4xx/5xx dengan `{"error": {"code": "llm_unavailable"|"timeout"|...}}`. Tanpa ini E-16 tidak bisa lulus dan FE akan menebak.
5. Literature search dalam project session role "search": B §3 memakai `POST /api/search` existing + `POST /api/projects/{pid}/documents/from-paper` (L592). Kontrak jelas (endpoint existing, payload tidak berubah). Sisi "agent bertanya klarifikasi bertahap" (C J2 langkah 4, E-06/E-07) TIDAK punya endpoint kontrak: apakah klarifikasi = turn chat biasa ke ask? Field apa yang menyimpan state klarifikasi (session chat state — C L37 hanya bilang "state disimpan di session chat")? **GAP**: definisikan mekanisme (mis. turn-based via `role=search` ask dengan jawaban JSON status `needs_clarification`). Ini area baru, kontrak payload belum ada di B/C.
6. STT "transcription not configured": C J5 + E-25 mengharuskan status terlihat, tapi B tidak menuliskan endpoint/shape status konfigurasi (mis. `GET /api/media/config` → `{stt_configured: bool}` atau error code spesifik di `POST /transcribe`). **GAP**: perlu kontrak kecil (status code + body) agar FE bisa render state itu tanpa menebak.
7. Redirect: B §5 tabel cukup (tujuan per URL), tapi lihat INKONSISTEN #2 — daftar final harus disinkronkan dulu; setelah sinkron, kontrak cukup.
8. Autopilot FE (B §6, C J4): kontrak LENGKAP — endpoint, status codes (202 async), polling `after`/`limit`/`has_more` (terverifikasi di kode L284-300), pause/resume/stop/retry, artifacts, versions, disclosure. Semua existing, FE tinggal konsumsi. **OK**.

---

## VERDICT PER DOKUMEN

- **A-audit.md: LOLOS** (dengan satu koreksi wajib: path `errorKind` → `src/lib/workspace.ts:145`, bukan `src/lib/api.ts:145` — SALAH #1. Baris L38 "URL yang akan hilang" perlu diselaraskan dengan B §2 — sebagian URL itu tetap hidup. Kedua koreksi redaksional, tidak mengubah arsitektur.)
- **B-architecture.md: LOLOS** (semua fakta path/endpoint terverifikasi benar; kontrak milestone perlu dilengkapi di 5 titik — GAP 2-6 — sebelum milestone terkait dieksekusi; melengkapi kontrak itu tugas revisi kecil B, bukan perubahan arah.)
- **C-journey.md: PERLU-REVISI** (SALAH #2: klaim `GET /api/workspaces` auto-create idempotent bertentangan dengan kode W20 `projects.py:258-260` — dan kontradiksi internal dengan Journey 2 langkah 1. Journey 1 langkah 4 harus diubah: workspace dibuat eksplisit di Journey 2. Tambahan minor: journey klarifikasi search (J2 langkah 4) tidak menyebut mekanisme kontrak — rujuk ke GAP 5.)
- **E-acceptance.md: LOLOS** (kriteria terukur dan konsisten dengan aturan keras; dua perbaikan kecil: E-01 rumuskan "7 quick-use + Settings terpisah" supaya tidak ambigu vs B (INKONSISTEN #1); E-14 sebut nama file source of truth final (INKONSISTEN #3). E-15/E-16 bergantung pada GAP 3/4 — kriteria tetap valid, tapi akan blocked sampai kontrak BE didefinisikan B.)

## REKOMENDASI REVISI MINIMAL

1. A-audit.md: koreksi path `errorKind` jadi `src/lib/workspace.ts:145`; sesuaikan baris redirect (L38) agar selaras B §2/§5 (URL yang benar-benar hilang hanya `/research/advisor` + varian query; sisanya tetap hidup).
2. C-journey.md: hapus klaim "auto-create workspace default, idempotent" di Journey 1 langkah 4 (ganti: onboarding selesai tanpa workspace; workspace dibuat eksplisit Journey 2 langkah 1 — sesuai W20).
3. B-architecture.md: tambah kontrak payload untuk (a) `?role=` + body ask `role`; enum role; (b) skema respons `mode/grounded/degraded_reason` + kode error per error-kind; (c) mekanisme state klarifikasi session search; (d) endpoint status STT configured. (GAP 2-6.)
4. E-acceptance.md: E-01 eksplisit "7 quick-use + Settings terpisah"; E-14 sebut file source of truth final (`filetypes.py`).

## STATISTIK TEMUAN

- OK: 21 (T1-T16 + 5 konsistensi silang lolos + 6 aturan keras lolos)
- SALAH: 2 (SALAH #1 errorKind path di A; SALAH #2 auto-create workspace di C)
- INKONSISTEN: 3 (nav 7 vs 8; redirect map A vs B vs E; lokasi source of truth allow-list)
- GAP: 6 (kontrak BE: role payload/enum; mode general/grounded schema; error-kind shape; klarifikasi search state; STT configured status; plus minor /api/filetypes status code)

## BUKTI VERIFIKASI (perintah yang dijalankan)

- `ls backend/app/autopilot*`; `grep -n ask_general backend/app/projects.py`; `sed -n '808,825p' backend/app/projects.py`
- `grep -nE "@router.(post|get)" backend/app/{advisor,autopilot_routes,media}.py`
- `grep -nE "ALLOWED_EXTS|MEDIA_EXTS" backend/app/{workspace,media}.py`; `cat src/lib/accepted.ts`; `sed -n '12p;244p' src/app/transcriber/page.tsx`
- `cat src/app/dashboard2/page.tsx`; `sed -n '338,349p' backend/app/db.py`
- `sed -n '1,45p' src/components/dashboard-v2/nav.tsx`; `sed -n '8,16p' src/components/dashboard-v2/i18n.ts`
- `grep -rn "localhost:8000" src`; `cat next.config.mjs`
- `grep -ril autopilot src | wc -l` (= 0)
- `sed -n '258,261p' backend/app/projects.py` (W20 tanpa auto-create)
- `grep -n errorKind src/lib/api.ts src/lib/*.ts`; `sed -n '63,66p' src/lib/workspace.ts`
- `git show --stat e0ae7d5`; `git log -1 --format='%h %s'`
- `find src/app -name page.tsx`; `grep -rn "Project Scope" src` (= 0)
- Scan secret pada docs/REDESIGN/ = 0 hit.
