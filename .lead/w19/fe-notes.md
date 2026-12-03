# W19 FE Notes — perubahan makna status verifikasi sitasi (tahap-6)

Ditulis oleh W19 BE. JANGAN diabaikan: label UI harus mencerminkan makna baru
atau UI menyesatkan pengguna. File src/ TIDAK diubah oleh BE (tugas FE).

## Latar

Backend tahap-6 sekarang memakai 6 status per sumber (sebelumnya praktis hanya
verified/missing). Arti `verified` DIPERSEMPIT dan DIPERJELAS:

`verified` = "DOI terdaftar di Crossref/OpenAlex" (en: "DOI registered").
BUKAN klaim bahwa sitasi/klaim isi cocok dengan paper. Label lama
"terverifikasi/verified" menyesatkan — mengimplikasikan kecocokan klaim.

## 1. Fix l2.unsureB (src/i18n/index.tsx ~baris 408, en dan id)

Teks sekarang menyatakan "DOI does not resolve in any index" untuk status
uncertain. SALAH: uncertain berarti layanan TIDAK BISA DIJANGKAU (timeout,
5xx, 429, redirect, JSON rusak) — bukan DOI tidak terdaftar. Ganti, mis.:
- id: "Layanan DOI tidak dapat dijangkau saat ini; status belum dapat
  dipastikan."
- en: "The DOI service could not be reached right now; status is
  inconclusive."

## 2. Label status verified di UI

WAJIB memakai kata "DOI terdaftar" (en "DOI registered"), bukan
"terverifikasi/verified".

## 3. Status baru butuh label + i18n id+en

- retracted (id: "Ditarik kembali" / en: "Retracted")
- no_doi (id: "Tanpa DOI — tidak dapat diverifikasi otomatis" / en: "No DOI
  — cannot be auto-verified")
- uncertain (id: "Tidak pasti — layanan tidak terjangkau" / en: "Inconclusive
  — service unreachable")
- invalid_doi (id: "DOI tidak valid" / en: "Invalid DOI")

Catatan rendering:
- no_doi TETAP muncul di draf dengan penanda "[Jn — tidak dapat diverifikasi
  otomatis]" di marker body dan " — [tidak dapat diverifikasi otomatis]." di
  baris referensi. JANGAN sembunyikan.
- retracted/missing/uncertain/invalid_doi tidak ada di draf (marker diganti
  [unsupported], baris referensi dibuang).
- Payload event `claim_checked` kini berisi status salah satu dari 6 nilai.
- Payload `review_ready` dan `methods.verification_summary` kini punya field
  terpisah: verified, no_doi, uncertain, retracted, missing, invalid_doi,
  flagged/unsupported. Tampilkan terpisah — jangan gabung uncertain ke
  verified/unsupported.

## 4. Audit key lama

- w14.f7d.verified ("Verified"/"Disahkan") — audit terhadap makna baru;
  ganti ke "DOI terdaftar"/"DOI registered" bila dipakai untuk status tahap-6.
- w14.f6.doiUnverified — audit: "unverified" lama sekarang terpecah jadi
  no_doi/uncertain/missing/invalid_doi; pastikan mapping label tidak
  menampilkan "DOI tidak terdaftar" untuk kasus layanan down.

## Referensi

- Backend: app/autopilot_stages.py `_classify_per_source` (semua aturan
  status), `_stage_verify` (perlakuan draf), `_stage_export` (payload
  review_ready/methods).
- Tes referensi perilaku: backend/tests/test_w19_citation_verify.py.
- Laporan: .lead/w19/backend-report.md §6.
