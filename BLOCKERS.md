# BLOCKERS (2026-12-04)

1. **AWS CLI session expired.** RESOLVED 2026-12-04 (akun 923537879865, SSM online). Sir perlu login ulang AWS CLI (`aws login`). Terblokir: benchmark STT di EC2 (item 2), uji rollback deploy nyata (item 3), baca journalctl/DB produksi, trigger `studex-update.service` manual. Timer EC2 5 menit tetap jalan tanpa AWS CLI.
2. **Audio suara asli ID/MY.** Tidak ada rekaman manusia di mesin. `say -v Damayanti` = TTS, bukan suara asli. Sir perlu taruh 1-2 klip (30-60 s, mp3/wav) di `~/Documents/stt-bench/` (mis. wawancara, kuliah, voice note).
3. **NS Cloudflare lama** (`addilyn`, `ned`) masih perlu dihapus sir di registrar `.space`.
4. **STT benchmark tiny/base/small (item 2)** blocked by 1 + 2. Known: model `small` int8, RTF 0.29-0.34, WER 2.2% (earlier test), child RSS ~627 MB on 1834 MB EC2. t4g.medium (4 GB) proposal only if real-voice WER is poor; numbers pending.
5. **Rollback test on real EC2** blocked by 1.

6. **Klip Indonesia asli belum ada.** Klip uji `videoplayback.mp4` (175 s) ternyata berbahasa INGGRIS. Hasil benchmark tiny/base/small valid untuk RSS/RTF saja, bukan WER Indonesia. Butuh klip ID/MY asli.
