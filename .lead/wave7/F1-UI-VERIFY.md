# F1-UI-VERIFY — Verifikasi ulang in-line F-4 UI /workspace pasca fix backend F-1 (422 whitespace)

RUN_ID=2ae3ce5b-f0d2-4c8a-9db5-987e78856cd0

- Verifier: test-automation-engineer (Web Studio), VERIFIER INDEPENDEN — tidak memercayai laporan QA sebelumnya, semua skenario dijalankan ulang dari kode yang ada di disk.
- Repo: /Users/khalisalfaruq/Documents/project_tunedintech.com/Studex (branch main, kode wave7 uncommitted di worktree, diuji apa adanya).
- Tidak ada file repo yang diedit (verifier only). Tidak commit/push/deploy.
- Server lead 8210 dan dev server user 3111/3112 TIDAK disentuh (verifikasi akhir: 8210 PID 52279 dan 3111 PID 21230 masih hidup, tidak di-restart).

## Setup QA (terpisah, tidak menabrak dev lain)

- Backend QA sendiri: uvicorn port 8215, kode disk, DATABASE_URL=sqlite:////tmp/w7ui.1796186271/qa.db, STUDX_WORKSPACE_DIR=/tmp/w7ui.1796186271/wsdir (temp unik /tmp/w7ui.1796186271.*, tidak menimpa milik tugas lain), RESEARCH_LLM_PROVIDER=extractive.
- Frontend dev QA: port 3116, NEXT_DIST_DIR=.next-w7f1verify (port 3111 milik dev user tidak dipakai; direktori dist QA dihapus sebelum spawn supaya tidak memakai state stale).
- NEXT_PUBLIC_API_BASE_URL diarahkan ke backend QA 8215 via env proses (bukan file) — .env.local tidak diubah.
- Skrip run: /tmp/w7ui.1796186271/e2e.py (pola sama dengan scripts/qa-shots/wave7-e2e.py: proxy Playwright meneruskan semua fetch /api/* UI ke backend QA nyata, tanpa mock respons).
- User throwaway per run: qa_f1v_<hex>@test.local (dibuat via API signup).
- Setelah selesai: backend 8215 dan dev 3116 dimatikan (SIGTERM → fallback SIGKILL); verifikasi port: 8215 FREE, 3116 FREE.

## Sanity fix F-1 aktif di backend yang diuji

POST /api/workspaces {"name":"   "} → HTTP 422, detail: "name must contain non-whitespace characters" (validator NameRequest._name_not_blank di backend/app/projects.py:46-50 terbukti dimuat oleh instance QA). Ini konfirmasi instance menjalankan kode pasca-fix.

## Hasil rerun per skenario — 17/17 PASS

| # | Skenario | Hasil | Bukti |
|---|---|---|---|
| 0 | Backend QA 8215 (sqlite + wsdir temp) ready | PASS | /api/health 200 |
| 0 | Signup user throwaway via API | PASS | http=201 |
| 0 | Sanity fix F-1: POST /api/workspaces name="   " → 422 | PASS | http=422, detail validator |
| 0 | Dev server QA 3116 (NEXT_DIST_DIR=.next-w7f1verify) ready | PASS | /login 200, #ax-login-id render |
| 1 | Login UI akun baru | PASS | redirect → /dashboard, token tersimpan |
| 1 | Onboarding (user baru langsung dashboard) | PASS | url=/dashboard |
| 1 | Dashboard memuat tombol/nav Workspace | PASS | a[href='/workspace'] ada; shots/f1v-dashboard-1280.png |
| 2 | /workspace: GET auto-create default "My Workspace" | PASS | "My Workspace" tampil |
| 2 | Nama normal "  Verified  " tersimpan strip → "Verified" | PASS | GET /api/workspaces → names=["My Workspace","Verified"]; shots/f1v-workspace-verified-1280.png |
| 3 | Buat project "Verified Project" | PASS | pid=1fac53f8c11e4e30a873a5f8ebb9b04a |
| 4 | Upload dokumen .md ke project | PASS | f1v-fotosintesis.md muncul di list; shots/f1v-project-upload-1280.png |
| 4 | Ask question → jawaban + citation muncul | PASS | n_cit=2 (f1v-fotosintesis.md); shots/f1v-project-ask-1280.png |
| 5a | Form workspace nama spasi-only → error rapi (client-side) | PASS | teks "Enter a name." (#ws-new-err, role=alert); shots/f1v-err-wsname-blank-1280.png |
| 5b | Form project nama spasi-only → error rapi (client-side) | PASS | teks "Enter a name." (p[role=alert]); shots/f1v-err-projname-blank-1280.png |
| 5c | Error 422 backend (whitespace) diteruskan UI rapi, tanpa crash | PASS | pesan "Could not load workspace data. Please try again." (#ws-new-err); UI tetap utuh; shots/f1v-err-ws-422-backend-1280.png |
| 5c | Halaman tetap sehat setelah 422 (reload OK) | PASS | /workspace dimuat ulang, "My Workspace" tampil kembali |
| 6 | Mobile 390: workspace + project utuh, tanpa hscroll | PASS | hscroll=False; shots/f1v-workspace-mobile-390.png + f1v-project-mobile-390.png |

Catatan skenario 5c: untuk menguji jalur 422 asli (bukan hanya validasi client-side yang mencegat di depan), request POST /api/workspaces di-inject lewat proxy Playwright dengan body {"name":"   "} langsung ke backend → 422 → UI menampilkan pesan error rapi (workspace.errLoad) dan TIDAK crash; halaman dimuat ulang normal setelahnya.

Screenshot (semua di .lead/wave7/shots/, prefix f1v-):
- f1v-dashboard-1280.png — dashboard + nav Workspace
- f1v-workspace-verified-1280.png — list workspace "Verified"
- f1v-project-upload-1280.png — project + dokumen terupload (desktop)
- f1v-project-ask-1280.png — jawaban + citations (desktop)
- f1v-err-wsname-blank-1280.png — error nama workspace spasi-only
- f1v-err-projname-blank-1280.png — error nama project spasi-only
- f1v-err-ws-422-backend-1280.png — error 422 backend ditampilkan rapi
- f1v-workspace-mobile-390.png — mobile 390
- f1v-project-mobile-390.png — mobile 390

## Catatan regresi

TIDAK ADA REGRESI di alur normal pasca fix F-1:

- Alur inti (login → dashboard → /workspace → create workspace → create project → upload .md → ask + citations) semuanya hijau, sama seperti baseline QA wave7 (33/33 + 16/16).
- Nama dengan spasi di tepi ("  Verified  ") tetap distrip backend → "Verified" (perilaku normal tidak berubah oleh validator baru).
- Validasi client-side nama kosong/spasi-only tetap mencegat di depan dengan pesan "Enter a name." (i18n workspace.nameRequired) — user normal tidak akan pernah sampai ke 422.
- Error 422 dari backend (bila lolos client, mis. client lama/race) ditampilkan sebagai pesan rapi role=alert (workspace.errLoad), tanpa crash, halaman recoverable.

Temuan minor yang sudah diketahui QA wave7 sebelumnya (bukan regresi baru, kosmetik, tidak diblokir):
1. Pluralization count=1 ("1 documents · 1 asks · 1 results · 1 projects").
2. Footer project "1 documents · 0 asks" padahal session history berisi 1 ask — counter asks tidak termasuk session aktif yang baru dibuat (nilainya stale sampai reload).
3. Sidebar "Workspace" tidak punya active highlight.

Temuan proses QA (bukan bug app — dicatat untuk gelombang berikutnya): dua jebakan infrastruktur run QA terdeteksi dan diatasi saat verifikasi ini:
- Zombie uvicorn QA di port 8215 dari run sebelumnya (atexit SIGTERM tidak cukup) membuat run berikutnya bind gagal dan dilayani kode lama — menyamar sebagai "regresi". Fix skrip: SIGTERM → wait → SIGKILL, dan pre-flight cek port bebas.
- Restart dev server Next dengan NEXT_DIST_DIR yang sudah berisi state dari run sebelumnya + env NEXT_PUBLIC_API_BASE_URL berbeda dari .env.local menyebabkan halaman 404/aset 404. Fix skrip: hapus dist dir sebelum spawn dev server.

## Verdict

**PASS — tidak ada regresi.** Frontend /workspace sehat pasca fix backend F-1 (422 whitespace-only): alur normal utuh, strip nama normal tetap bekerja, error state ditampilkan rapi tanpa crash. 17/17 PASS, screenshot desktop + mobile lengkap, server QA dimatikan bersih.
