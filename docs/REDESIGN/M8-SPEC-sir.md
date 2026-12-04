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

## Sir (2026-12-04, ~19:25) — tombol tutup sidebar (MENGKOREKSI poin 17 bagian sidebar)
18. Sidebar project (kiri, daftar project/dokumen) TIDAK DIUBAH isinya/posisinya. Tambahkan tombol tutup/buka (collapse/expand, ikon panel, aria-expanded, target >=44px) pada SETIAP sidebar: sidebar aplikasi kiri (nav) DAN sidebar project. Saat tertutup: lebar area chat bertambah; tombol buka tetap terlihat di tepi. State tersimpan per sidebar (localStorage). Di 390px: sidebar default tertutup, buka sebagai drawer dengan overlay, Esc/overlay menutup. Tidak ada reflow/loncat konten saat toggle (transisi <=200ms, hormati prefers-reduced-motion).

## BUG B4 (sir, 2026-12-04 ~19:46) — hasil Literature Search "AI in education" tidak relevan + label "85 (LOW)"
Bukti: screenshot project "AI in education", mode Literature Search: hasil #1 "Comments on my papers" (G. Lusztig, 2017), #2 "A Workshop on How to Find Current Topics For Research" (Yustinus Calvin Gai Mali, 2022), #3 "#Trending topics in careers..." — semua di luar topik, SKOR 85 dengan label LOW (tier_of: >=75 harus High). Akar (diselidiki OWL, VERIFIED sebagian):
1) RELEVANSI tidak dinilai sama sekali: score_paper() (backend/app/scoring.py + credibility.py) = kredibilitas metadata (sitasi, venue, kelengkapan), BUKAN kecocokan dengan query. Paper tidak relevan lolos dengan skor tinggi. Ranking hasil = urutan sumber (semantic_scholar, openalex, crossref), bukan relevansi.
2) QUERY: compose_query -> "ai education" (stopword "in" dibuang; "ai" ambigu; tanpa frasa/sinonim "artificial intelligence"). OpenAlex search=ai education cocok kata acak (judul "Comments on...", "Trending topics") — tidak ada filter judul/abstrak, tidak ada rerank.
3) Prod: OPENALEX_API_KEY, SEMANTIC_SCHOLAR_API_KEY, CORE_API_KEY, OPENALEX_EMAIL semuanya UNSET di EC2 -> OpenAlex pakai pool anonim bersama (rate limit; dari mesin OWL kini 429 "Insufficient budget"). Hasil prod sering kosong/terdegradasi lalu sisa sumber memberi sampah. Crossref juga HTTP error di tes lokal.
4) Label: UI menampilkan "LOW" padahal score 85 -> sumber label/tier salah (kemungkinan memakai field lain, mis. citation band "low" dari citation_band, bukan tier_of). Cari di FE/BE pemetaan tier.
Kebutuhan: (a) skor relevansi query-vs-judul/abstrak (BM25/token overlap + frasa, tanpa LLM biaya; embedding hanya bila sudah ada) sebagai komponen TERPISAH dari kredibilitas; urutan hasil = relevansi dulu lalu kredibilitas; buang hasil relevansi di bawah ambang; (b) query expansion deterministik: singkatan umum (AI->artificial intelligence, ML, NLP...), pertahankan frasa, dua query (frasa + kata kunci) lalu merge; (c) pakai topik/ konteks project (judul, dokumen) bila ada; (d) label tier konsisten dengan angka (High>=75, Medium 50-74, Low<50), satu sumber kebenaran, dites; (e) tampilkan 'Relevansi' + 'Kredibilitas' terpisah di kartu Sources; (f) kunci API gratis (OpenAlex butuh api_key sejak anonim dibatasi; Semantic Scholar gratis) — BLOCKERS.md: sir/OWL daftar, simpan di /etc/studex env via SSM, JANGAN dicetak; sementara fallback degradasi jelas ('sumber X tidak tersedia') bukan hasil sampah; (g) tes dengan fixture JSON offline (tanpa jaringan): query 'AI in education' + daftar paper campuran -> yang tidak relevan ditolak/diturunkan; sensitivity: matikan reranker -> tes gagal. Selesaikan sebagai bagian M8b poin 12-14 (Sources panel).

## Sir (2026-12-04 ~20:08) — klarifikasi poin 16: alur workspace + peran General
19. /workspace (SEBELUM masuk) = halaman daftar semua workspace (pilihan). Setelah satu ditekan -> langsung layout 3 kolom seperti halaman project (foto: sidebar project General/Introduction/literature review, tengah Introduction welcome, kanan Resources) dengan TAB DEFAULT = General. Workspace-level General = asisten yang bisa MERANGKUM dan MENGERJAKAN BAGIAN project (mis. menggabungkan seluruh isi project, cross-section): konteks = seluruh dokumen + section di semua project dalam workspace; chat General punya tool/aksi workspace (ringkas semua, gabungkan draft). Ini di atas poin 16 (yang lalu menyebut grid card di /workspace/[id] — daftar tetap di /workspace).

## Sir (2026-12-04 ~20:13) — sidebar dalam workspace: buang item global
20. SIDEBAR DALAM workspace/project TIDAK menampilkan: Research Assistant, Media Transcribe, File Converter (fitur global, bukan bagian workspace). Hanya: General, section project (Introduction, literature review, ...), dan daftar project bila relevan. Item global hanya di sidebar aplikasi (nav utama, di luar workspace). Verifikasi: screenshot 20:13 masih menampilkan Research Assistant di sidebar project -> hapus.

## Sir (2026-12-04 ~21:45, WA) — bug tambahan + fitur pra-masuk workspace
21. TANYA RELEVANSI SEBELUM MASUK WORKSPACE: user bisa menanyakan satu referensi (paper/journal dari hasil search, atau judul/link yang di-paste) relevan atau TIDAK terhadap topik project SEBELUM memasukkannya ke workspace. Jawaban = skor relevansi + alasan (konsep query yang tercakup/ hilang, kecocokan topik) + rekomendasi (masukkan / cari lain). UI: tombol 'Tanya relevansi' per kartu paper di pop-up Sources + bisa tanya lewat chat. Bukan hanya angka: alasan manusiawi.
BUG B5: File Converter MENIMPA file asli hasil konversi ('the document all change the original'). HARUS: output file BARU (nama_tambahan, mis. nama-converted.pdf), file asli tidak berubah. Cek jalur output backend pdf_tool_jobs + FE.
BUG B6: Media Transcribe tombol tidak bisa ditekan setelah transkrip pertama ('tidak bisa transcrib dua kali') — state tidak reset. Reproduksi, fix.
BUG B7: Journal hasil tarikan bahasa asli (teman sir dapat journal Finlandia/Turki, tidak diterjemahkan). Search default: filter bahasa (EN + preferensi user); saat menampilkan paper non-EN, sediakan terjemahan abstrak/judul (terjemahan server-side) + label bahasa asli.
BUG B8: Chat AI TIDAK BISA buka search engine / menarik isi journal dari link (case sir: paste link researchportal.tuni.fi -> AI bilang dokumen cuma metadata/ 'belum ada dokumen'). Butuh: ingest URL server-side (fetch halaman -> extract teks/abstrak -> deteksi bahasa -> terjemah bila perlu -> rangkum) dipakai chat; jawaban jujur bila halaman tak bisa diekstrak (bukan jawaban generik 'belum ada dokumen'). Case 2 menunjukkan fallback generik salah konteks — perbaiki.
