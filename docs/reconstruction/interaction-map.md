# Interaction Map — STEP 02
RUN_ID=274a6336-7503-428d-888c-d123909a1c0d

Format: Initial state → User action → Resulting state.

| Elemen | Initial | Action | Result |
|---|---|---|---|
| Nav link (Demo/Method/…) | teks netral | hover | aksen/underline; klik → smooth scroll ke section |
| Nav mobile burger | hidden di <md | tap | overlay menu: 5 item + index mono, lang toggle, CTA; tap × / item → tutup |
| Lang toggle EN/BM | EN aktif (pill gelap) | klik BM | seluruh copy EN→BM (reference punya BM penuh) |
| CTA "Open Studex" | solid hijau | klik | scroll/anchor #open-studex di reference → target: /login |
| CTA "Try the live demo ↓" | outlined | klik | scroll ke #demo |
| Marquee | animasi 70s linear infinite | hover | pause (animation-play-state: paused); reduced-motion → off |
| Hero search card | input statis + 3 hasil | — | non-interactive demo preview (input read-only visual) |
| Demo filter pills | All 7 aktif (pill gelap) | klik "Credible" | list terfilter 3 paper, count badge sesuai |
| Demo paper card | border netral | klik | jadi aktif (border aksen; merah untuk retracted) + rubric panel kanan render data paper tsb |
| Rubric panel | menampilkan paper aktif default (X-17 Retracted) | (akibat klik list) | skor donut, alert, 4 signal bar berubah |
| Export .md/.pdf | tombol outlined | klik | di reference: dead (anchor). Target: implementasi export lokal (md) / placeholder |
| Method progress bar | track abu + fill gelap | — | statis |
| Formula threshold boxes | statis | — | statis |
| ⓘ signal icons | hover | (tooltip di app asli) — reference: hint visual saja; target: title/aria |
| Pricing buttons | hover state | klik | Start free→/signup, Choose Pro→/signup (placeholder), Talk to us→placeholder |
| FAQ accordion | Q1 expanded | klik Q2 | Q2 expand (animasi height 0.2s ease-out), chevron rotate 180° |
| Footer watermark | statis | — | dekoratif |
| Scroll reveal | section opacity-0 | masuk viewport | fade/slide-in (IntersectionObserver) |

## Placeholder backend (tidak ada live data di target)
- Search demo: data fictional samples statis dari reference (bukan API).
- Export .md/.pdf: tombol UI; export markdown bisa client-side; PDF = placeholder.
- "Talk to us": tidak ada backend contact → anchor `/signup` atau mailto — didokumentasikan.
