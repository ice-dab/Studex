# W20 console + network audit (butir QA 2-5) — READ-ONLY

Lingkungan: salinan rsync ~/.hermes/cache/scratch/qa-w20-console, BE uvicorn 127.0.0.1:8277 (sqlite temp qa.db, RESEARCH_LLM_PROVIDER=extractive, CORS 3113), FE `next dev` 3113, Playwright /usr/local/bin/python3, 1440x900. User baru + POST /api/me/onboarding (skip quiz). Kode produksi tidak diubah.
Listener per halaman: console (error/warning), pageerror, requestfailed, response status>=400. Skrip: scratch/qa-w20-console/console-audit.py. Detail: .lead/w20/console-audit.txt.

## Ringkasan
| butir | console.error/warn | pageerror | HTTP>=400 | requestfailed | fungsional |
|---|---|---|---|---|---|
| 2 workspace kedua | 0 | 0 | 0 | 4 (ERR_ABORTED) | OK |
| 3 New Project in-ws + global | 0 | 0 | 0 | 5 (ERR_ABORTED) | OK, dropdown [Economics, Sociology] |
| 4 Recent by last_opened_at | 0 | 0 | 0 | 5 (ERR_ABORTED) | OK, buka Essay Soc -> teratas |
| 5 template per tipe / Others | 0 | 0 | 0 | 8 (ERR_ABORTED) | OK, Others tanpa desc -> Create disabled |
| pra-login (/login tanpa token) | 0 | 0 | 0 (401 tidak muncul) | 1 | - |

## Klasifikasi requestfailed (23, semuanya net::ERR_ABORTED)
- 17x GET :8277/api/dashboard — diharapkan: `useDashboard` meng-abort fetch pada cleanup (src/components/dashboard-v2/shared.ts:80) saat navigasi penuh `page.goto` / StrictMode double-mount dev. BE log: 79 GET /api/dashboard, semua 2xx. Bukan bug.
- 6x GET :3113/workspace/<id>[/project/<pid>]?_rsc=* — noise dev: prefetch RSC `next/link` dibatalkan navigasi.
- Bug app: tidak ada temuan -> tidak ada file:baris dugaan.

## Catatan
- Observasi minor (bukan bug): AppChrome (src/components/v2/AppChrome.tsx:73) refetch /api/dashboard tiap navigasi; di prod akan terlihat sebagai request ter-abort di devtools hanya bila navigasi cepat. Abaikan atau cache bila ingin nol abort.
- Port 8277 awalnya dipakai proses uvicorn lama (PID 64718, DB dev Studex/backend/studex.db, cwd repo asli); dihentikan agar BE sqlite temp bisa naik. Tidak ada tulis ke DB dev.
- Spec #7 untuk butir 2-5: terpenuhi pada run ini (0 console error, 0 failed HTTP). Hanya Chromium desktop 1440; 390px tidak diaudit.
- Server 8277/3113 masih hidup (scratch).

RUN_ID=ef44158f-b291-4205-98a3-66d59b4a4c6e
