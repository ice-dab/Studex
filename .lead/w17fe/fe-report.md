# W17 Frontend — settings profil + kuis onboarding + avatar opsional

Backend 51039aa tidak diubah. Tanpa dependensi baru. Percobaan QA: beberapa putaran perbaikan selector tes; build/kode lolos pada putaran akhir.

## Hasil uji (Playwright /usr/local/bin/python3, backend QA :8299 sqlite temp, FE :3119 `next start` dari salinan rsync)
- tsc exit 0 (`.lead/w17fe/tsc.txt`), next build exit 0 (`.lead/w17fe/build.txt`).
- 37 cek fungsional: 37 lulus, 0 gagal (`verify.json` -> checks, checks_failed=[]).
- signup baru -> kuis muncul (5 langkah, "Question 1 of 5"), dashboard tidak diblokir.
- Skip all -> GET onboarding done=true; reload -> kuis tidak muncul lagi.
- Kuis dibuka lagi dari Settings; isi nama + lahir + jenjang + bidang + personalize -> Settings terisi, umur dari server (26).
- PATCH partial: body hanya `{"display_name":"Aisyah Rahman"}`.
- Upload: tipe .txt dan >2MB ditolak klien tanpa request (POST count tetap); file palsu `.png` berisi HTML -> 415 -> pesan "Use a JPG, PNG or WebP"; 413 server dicek langsung (status 413).
- PNG valid -> avatar tampil di sidebar (`<img src=blob:...>`, naturalWidth 64, tidak ada token di URL satupun request); hapus -> inisial, GET avatar 404.
- Tanpa foto: tidak ada error, inisial "AR".
- Kartu akun: 215x55 dengan avatar (sama dengan inisial: avatar 32px = ukuran inisial lama), gap bawah 24px (sticky), dot nav tetap ada.
- i18n BM: profil + kuis (Tarikh lahir, Langkau semua). Esc menutup kuis.
- hscroll: 0 di 360/768/1280 (settings dan kuis).
- hit-area <44: 0 dari komponen W17. 18 temuan = tombol EN/BM TopBar (44x36), PRA-ADA di shell W16v2, tidak disentuh (larangan ubah shell). Rekomendasi: perbaiki di W16v2.
- console JS error 0 (pageerror). Log "Failed to load resource" 8x = HTTP status, bukan JS: 5x `/api/profile` 404 (endpoint lama halaman Settings lama untuk user baru tanpa profil onboarding lama, PRA-ADA), 415+413 (tes negatif disengaja), 404 avatar (probe setelah hapus).
- Vision backend 503 -> verifikasi hanya ukur DOM; screenshot ada di `.lead/w17fe/shots/` (13 file) tapi TIDAK ditinjau visual oleh model. Perlu mata manusia.

## File:baris
- src/lib/profile.ts (baru): klien API, validateAvatarFile :58, avatarErrorKey :64, store bersama, useAvatarUrl :114 (fetch blob + Authorization, objectURL, revoke saat unmount/rev berubah)
- src/components/profile/Avatar.tsx (baru): foto atau inisial, putih di #0E6F59 (5.9:1)
- src/components/profile/AvatarField.tsx (baru): upload/ganti/hapus, 4 state, aria-live
- src/components/profile/ProfileSection.tsx (baru): form Settings + kartu "Profile quiz" + skeleton + error/retry
- src/components/profile/QuizModal.tsx (baru): kuis 5 pertanyaan, Skip per item + Skip all (Esc/X/backdrop = skip all)
- src/components/profile/quiz-bus.ts (baru), src/i18n/w17.ts (baru, EN+BM)
- src/app/settings/page.tsx:10,77 (ProfileSection disisipkan; form lama tidak dihapus)
- src/components/v2/AppChrome.tsx:129 (QuizModal dipasang sekali di shell)
- src/components/dashboard-v2/Sidebar.tsx:23-24,125-128,275-281 (avatar + display_name)

## Risiko / keputusan
1. Signup masih redirect ke `/onboarding` (halaman lama W-awal, auth = W18, tidak boleh diubah). Kuis muncul saat shell dashboard pertama termuat (setelah onboarding lama / lewati). Dua onboarding berurutan; putuskan nasib /onboarding lama.
2. Kuis di AppChrome = muncul di semua halaman app bila done=false, sekali per muat penuh. Reload sebelum selesai menampilkannya lagi (benar, karena done masih false).
3. "Skip item" mengosongkan jawaban item itu; item kosong otomatis masuk `skipped`. Avatar sudah ter-upload tidak dikirim di skipped.
4. Tutup kuis (X/Esc/backdrop) = Skip all: menandai done. Pilihan desain agar tidak muncul terus.
5. Jenjang: dropdown nilai tetap (secondary/foundation/diploma/undergraduate/masters/phd/other), disimpan sebagai key; nilai bebas lama tetap tampil.
6. Kartu Settings lama (`/api/profile`, field/department) tetap ada di bawah; dua profil berbeda (lama untuk riset, baru personalisasi). Tinjau penggabungan.
7. Hash visual kartu akun berubah hanya karena avatar/display_name (diizinkan). Regresi sticky/dot: dicek ada, tidak dibandingkan pixel-diff.
8. Skrip QA di `.lead/w17fe/{qa.py,up.sh,serve.sh}`.

Commit: lihat baris di bawah.
RUN_ID=6aef88c2-c12b-4e41-803b-ef1c4337ee57
