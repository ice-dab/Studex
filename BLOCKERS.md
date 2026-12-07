# BLOCKERS (2026-12-04, diperbarui)

Terbuka:
1. **NS Cloudflare lama** (`addilyn`, `ned`) masih perlu dihapus sir di registrar `.space`.

Selesai hari ini:
- AWS CLI login ulang (akun 923537879865).
- Benchmark STT FLEURS id/ms: pilih `small` int8, language eksplisit. WER ~14%, medium tidak dipicu (lihat DECISIONS.md, RUN_ID=8c60e0c5). Klip asli tidak diperlukan.
- Uji rollback EC2 asli + auto-rollback di `update.sh` (RUN_ID=1055500d).
