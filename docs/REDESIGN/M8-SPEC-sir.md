# M8 — Navigasi ulang (spec sir 2026-12-04, gambar m8-reference.png)

## Sidebar DASHBOARD (halaman /dashboard; "dashboard sudah sesuai" — jangan rombak)
1. Dashboard (utama)
2. Workspace: menampilkan SEMUA card workspace (grid), TANPA project di dalamnya
3. My Library: seluruh paper/hasil research dari SEMUA workspace (agregat)
4. File Converter (alat global)
5. Media Transcribe (alat global)
6. Settings: konfigurasi + hapus akun + log out (log out -> balik ke landing page)
7. History: riwayat keseluruhan (lintas workspace)

## Halaman File Converter & Media Transcribe (perbaikan alur)
- Setelah upload: TAMPILKAN POP-UP pilihan target konversi.
- Pop-up menampilkan semua jenis file target, MEMBLOKIR jenis yang sama dengan file yang diupload, + penjelasan singkat kegunaan tiap jenis.
- Media Transcribe: pola sama (pilihan output, blokir jenis sama, penjelasan).

## Alur workspace -> project
- Setelah user memilih/membuat workspace: tampilan seperti gambar (3 kolom: sidebar My Library, chat, panel kanan resources).
- SETIAP workspace mulai dengan sesi "General" (nomor/urutan mulai dari 1): chat tentang workspace secara keseluruhan (konteks = seluruh dokumen workspace).
- User bisa membuat project 1, 2, 3, dst (nama bebas).
- Sesi/project = chat terpisah dengan konteks masing-masing.

## Fitur tambahan
- Hapus workspace (konfirmasi, tidak bisa undo).
- Hapus project (konfirmasi).
- Hapus journal/hasil research tersimpan (per item).

Catatan OWL: badge "Pro"/"Free plan" pada gambar referensi DIBUANG (keputusan sir sebelumnya). Palet hijau Studex. Backend: cek dulu API yang ada (workspace/project/session/ journal); tambah endpoint bila perlu (backend-engineer), FE ikuti.

## Tambahan sir (2026-12-04, ~17:56)
8. Switch bahasa JANGAN ada di header halaman setelah login. Ganti bahasa HANYA di Settings. Hapus komponen switch di topbar/header app (dashboard, workspace, proyek, tools).

## Bug dilaporkan sir (M8-bug, investigasi + perbaikan)
B1. Mode Literature Search: error "Something went wrong on our side" padahal log POST /ask 200 (17:54) — kemungkinan timeout client / errorKind salah; cek errorKind dan failMsg di ChatPane.
B2. Mode Chat pada proyek kosong: jawaban malah seperti Research Assistant (greeting + 5 paper HI astronomy, tidak relevan ecommerce security). Cek askProject: sesi/endpoint mana yang dipakai; konteks proyek tidak diteruskan; fallback general/search tercampur. Chat harus jawab atas konteks proyek, bukan paper acak.

## Saran tambahan sir (2026-12-04, ~17:58) — masuk backlog M9 kecuali ditandai M8
S1. Light/dark mode toggle.
S2. Workspace & halaman proyek: AI harus bisa menjawab TANPA dokumen terupload (jawab dari pengetahuan umum, lalu grounding bila ada dokumen). Prioritas tinggi — taruh di M8 (B2 terkait).
S3. Upload dokumen/paper lewat link (insert links).
S4. Upload video/media lewat link YT/IG/TikTok.
S5. File converter: dukung pptx, xlsx, docs, dll.
S6. Profile bar di sidebar: interaktif (buka panel seperti ChatGPT/Claude), bukan sekadar menu dropdown.

## Koreksi sir (2026-12-04, ~18:05)
9. Tombol utilitas DI DALAM workspace (Research Assistant, Media Transcribe, File Converter): JANGAN keluar dari workspace (jangan pindah ke /tools/*). Yang berubah HANYA tampilan tengah + panel kanan (sources) di dalam layout workspace 3 kolom; sidebar kiri tetap.
10. Layout 3 kolom (sidebar + tengah + panel source) = tampilan AWAL saat masuk workspace (sesi General). Bukan hanya muncul saat masuk project/mode. Masuk workspace -> langsung tampilan ini.

## Sir (2026-12-04, ~18:08) — halaman riset lama (tools/research + library/synthesis)
11. Halaman hasil riset (search result + filter kredibilitas + PRISMA stages + papers per year + generate draft — lihat 3 screenshot 2026-12-04 18:06) TIDAK BOLEH HILANG. Fungsinya dipindah KE DALAM workspace & project (tampilan tengah + panel kanan, sesuai poin 9): Literature Search di workspace/project menampilkan hasil seperti halaman riset lama (filter kredibilitas, peringkat skor, PRISMA, papers per year, generate draft). Jangan buang capability, pindahkan konteksnya.

## Koreksi sir (2026-12-04, ~18:12) — PRISMA, Sources, hasil literature (menggantikan poin 11 bila bentrok)
12. PRISMA HANYA ada di dalam workspace dan project (bukan halaman global). Source (paper) NYAMBUNG antar workspace<->project (satu sumber data; project melihat source workspace, workspace melihat gabungan source project-nya).
13. Setiap hasil generate/cari paper di CHAT: TIDAK menampilkan daftar paper panjang. Chat hanya menampilkan ringkas + TOMBOL "Buka di Sources" (menuju halaman/panel Source).
14. Halaman/panel Source: tiap paper menampilkan CREDIBILITY (skor+tier), CITATION (jumlah sitasi), dan tombol "Summarize" (ringkasan HANYA bila diminta lewat tombol). Filter kredibilitas, peringkat skor, PRISMA stages, papers per year ada di sini.
15. Hasil lama halaman /tools/research dan /library/synthesis: fungsinya dipindah ke Sources (poin 14). Halaman global lama boleh dihapus/redirect setelah parity terbukti.

## Sir (2026-12-04, ~19:13) — konfirmasi poin 9-10 (screenshot project "BAB 1")
16. Halaman WORKSPACE (/workspace/[id]) harus LANGSUNG tampil layout 3 kolom seperti halaman project "BAB 1": tengah = chat sesi General (welcome + Try asking + composer dengan mode Chat/Literature Search/dll), kanan = panel Resources/Sources (Upload Files, Quick Resources, Documents) — konteks = seluruh dokumen workspace. Bukan halaman card/daftar project. Daftar project tetap di sidebar (General selalu #1). Layout dipakai ulang dari komponen project (ProjectShell) dengan scope=workspace; jangan duplikasi.

## Sir (2026-12-04, ~19:16) — Resources jadi pop-up (MENGGANTI poin 10 & 16 bagian "panel kanan")
17. Panel Resources/Sources (Upload Files, Quick Resources, Documents) DIHAPUS sebagai kolom permanen, di workspace DAN project. Chat memakai lebar penuh area tengah. Gantinya: TOMBOL (mis. "Sources"/"Resources" dengan jumlah dokumen) di header chat atau composer -> membuka POP-UP (modal/drawer) berisi isi panel lama (upload, quick resources, daftar dokumen, + Sources per poin 14: credibility, citation, Summarize, PRISMA). Fokus trap, Esc tutup, target >=44px, 390px = layar penuh. Workspace langsung tampil chat General lebar (poin 16 tetap, tanpa kolom kanan). Sidebar kiri APLIKASI (nav) tetap; yang dihapus hanya kolom Resources.

## BUG B3 (sir, 2026-12-04 ~19:17) — scroll melewati akhir konten di halaman hasil riset dari History
Repro: Sidebar > History > buka satu item (/research/[id], daftar paper openalex/included/SCORE). Setelah konten habis, halaman MASIH bisa discroll ke ruang kosong; header/breadcrumb ikut tergulir keluar (screenshot 19:17:30). AppChrome: shell h-dvh overflow-hidden, <main> overflow-y-auto — harus hanya main yang scroll dan berhenti di akhir konten. Dugaan: elemen anak dengan tinggi/margin berlebih (min-h-screen/100vh bersarang, padding bawah besar, kontainer sticky/fixed), atau halaman /research/[id] merender di LUAR AppChrome (dua scroll). Wajib: reproduksi di browser (Playwright, login) pada /research/[id] dan semua halaman AppChrome (history, library, settings, tools, workspace, project) di 390/768/1440: scrollHeight main == tinggi konten, document.scrollingElement.scrollHeight == innerHeight, header tidak ikut tergulir. Tes e2e: assert document tidak bisa discroll. Catatan: poin 15 memindahkan halaman riset ini ke Sources pop-up; perbaiki bug sekarang (halaman lama tetap hidup sampai parity).
