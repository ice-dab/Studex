# Dashboard Reconstruction — Interaction Notes (reference probe)

RUN_ID=3dff0f65-38c6-40f6-b83f-7b3d1438d887

Reference: https://studex-papers--84f0uvc6.preview.emergentagent.com/
Sumber bukti: `docs/reconstruction/dashboard/ref-*.png`, `ref-styles.json`, `ref-hover-css-rules.json`, `ref-views-text.json`, `ref-usercard-text.txt`.

## Temuan penting

1. **Nav items (Papers/History/Rubric/Settings) TIDAK berpindah view.** Semua klik menghasilkan DOM identik (ref-views-text.json: 5 view, teks sama persis). Referensi hanya dekorasi single-page. Rekonstruksi: nav item tetap render, klik hanya memindahkan state aktif (dot + fill) — diselaraskan dengan task brief "nav berpindah" tidak terjadi di referensi; kita replikasi perilaku referensi (state aktif berpindah, konten tetap).
2. **EN/BM toggle: visual-only di referensi.** BM menjadi hijau bold, tidak ada teks yang berubah (ref-lang-bm.png + verifikasi vision: nol teks BM). Rekonstruksi: toggle state saja.
3. **User card klik: tidak ada efek** (diff bbox = full frame dari noise marquee; tidak ada panel/popover baru di ref-usercard-text.txt).
4. **Overlay 'static preview' tidak muncul di sesi probe ini** (Resume click timeout — app langsung interaktif). Interaksi semua berfungsi tanpa resume.
5. **Hide filters**: hanya menyembunyikan baris filter chips (search box tetap), label toggle berubah "Hide filters" <-> "Show filters" (ikon funnel). Screenshot ref-hidefilters.png (saat itu sudah dalam state card0 terpilih + show).
6. **Filter chips**: klik Credible -> hanya 1 kartu (CA), counter "Recent checks 01" ikut berubah; Flagged -> 2 kartu (RP, PO). Detail panel TIDAK berubah tetap P4. Klik All -> kembali 4.
7. **Klik kartu**: border emerald pindah ke kartu tsb; detail panel berubah penuh (P1/04, DOI 10.21428/..., skor 91, callout hijau "Signals are aligned with a credible scholarly record.", bar breakdown 4 hijau tinggi, ABSTRACT NOTE beda, tetap ada tombol Export). Default terpilih = kartu ke-4 (PO, Retracted).

## Efek hover (computed style probe + pixel diff)

- **Nav item idle vs hover**: bg sama `rgb(234,233,226)` — referensi nav hover TIDAK mengubah bg. Pixel diff nav-hover vs idle bbox (22,91,1353,243): perubahan terdeteksi area marquee + nav; berasal dari marquee berjalan (noise), bukan nav. Kesimpulan: nav item hover = tidak ada perubahan visual selain cursor pointer. (navHover style == navIdle style == active style bg; yang membedakan active adalah dot hijau + teks lebih gelap.)
- **Paper card hover**: bg berubah dari `rgb(241,241,233)` -> `rgb(250,249,245)` (lebih terang); border tetap `rgb(220,218,209)` untuk kartu non-selected. Tidak ada shadow/transform. cursor pointer.
- **Chip hover**: tidak ada perubahan computed (bg transparan — chip adalah tombol teks). Pointer.
- **Export buttons hover**: tidak ada perubahan computed terdeteksi (style probe mengambil tombol pertama di DOM — bukan tombol export; treat sebagai tidak ada hover effect khusus di referensi. Kita tambah hover ringan konsisten: .md hover bg #2A2A26, .pdf hover bg ink/5 — tidak bertentangan dengan referensi flat).
- **Global search hover**: tidak ada perubahan terdeteksi.
- **Transisi**: referensi memakai Tailwind default `transition-colors 150ms cubic-bezier(0.4,0,0.2,1)`. Marquee = keyframe translateX loop. Reduced-motion: referensi mematikan animasi via `@media (prefers-reduced-motion: reduce)` global.

## Nilai computed utama (ref-styles.json)

- sidebar bg `rgb(243,242,237)` (#F3F2ED), border kanan #DCDAD1, padding 27/22/22.
- nav item: padding 11px 10px, radius 0, cursor pointer; active bg #EAE9E2.
- paper card: bg #F1F1E9 idle, #FAF9F5 hover, padding 18/19/15, radius 0, border #DCDAD1; selected border #0E6F59 (emerald), tetap #FAF9F5? (probe ambil bg saat selected = #F1F1E9 — ambil bg sama, hanya border berbeda).
- ticker: DM Mono 10px, warna #74736C, animasi translateX.
- detail panel: bg #F1F0E9, padding 45/64.8/55 (desktop).
- search input: font 12px, border #1A1A18.

## Responsive (dari ref-full-768.png / ref-full-390.png)

- **< ~1024px**: sidebar hidden total; hamburger kiri topbar muncul; hero tetap 2 kolom asimetris (kartu note mengecil, sedikit terpotong kanan); workspace jadi stack 1 kolom (list lalu detail); tombol export tetap 2 kolom; footer 1 baris.
- **~390px**: sama dengan 768 (stack); hero jadi 1 kolom (di 390 referensi hero terlihat 1 kolom — kartu note dipindah ke bawah/di atas workspace); footer stack 2 baris; catatan: referensi punya defect topbar (search menabrak EN/BM) — kita perbaiki (min-w-0 + placeholder pendek), ini penyimpangan disengaja.
- Mobile menu: referensi punya tombol `.icon-button.menu-button` + `.mobile-close` di inventory awal → drawer mobile. Rekonstruksi: drawer overlay dengan tombol close, nav + credibility index + user card.

## Data referensi (mock, disalin apa adanya)

- 4 paper: CA/2024 (CIT.284, Credible, 91, DOI 10.21428/6FFD8432.4F9A1C2D, abstract "A longitudinal study of how academic discovery changes when research is shaped by recommendation systems."), CE/2023 (CIT.68, Check, 68), RP/2022 (CIT.41, Flagged, 20), PO/2021 (CIT.193, Retracted, 12, DOI 10.1371/JOURNAL.PONE.0254402, alert retraction, abstract "An early framework for transparent review practices. Retraction notice detected in publisher metadata.").
- Signal breakdown weights: Citation band 25%, Retraction status 30%, Predatory checklist 25%, Metadata integrity 20%. PO (retracted): bar ~88% / ~3% / ~83% / ~95%. CA (credible): 4 bar tinggi (Retraction full).
- Status callout: Credible "Signals are aligned with a credible scholarly record." / Retracted "Publisher retraction found. This record has a retraction notice. Treat all claims with caution and check the publisher record before citing."
