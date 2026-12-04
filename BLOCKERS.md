# BLOCKERS (2026-12-04)

1. **AWS CLI session expired.** Sir perlu login ulang AWS CLI (`aws login`). Terblokir: benchmark STT di EC2 (item 2), uji rollback deploy nyata (item 3), baca journalctl/DB produksi, trigger `studex-update.service` manual. Timer EC2 5 menit tetap jalan tanpa AWS CLI.
2. **Audio suara asli ID/MY.** Tidak ada rekaman manusia di mesin. `say -v Damayanti` = TTS, bukan suara asli. Sir perlu taruh 1-2 klip (30-60 s, mp3/wav) di `~/Documents/stt-bench/` (mis. wawancara, kuliah, voice note).
3. **NS Cloudflare lama** (`addilyn`, `ned`) masih perlu dihapus sir di registrar `.space`.
