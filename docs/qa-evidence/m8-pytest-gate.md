# M8 pytest gate — ringkasan

RUN_ID=dc-20261206-owl

Ringkasan dari `docs/m8-pytest-gate.txt` (log pytest mentah, dihapus dari repo).
Konteks lengkap: DECISIONS.md 2026-12-04 entri "M8 backend lanjutan" (RUN_ID di entry itu).

- Command: `pytest -n auto -m "not slow"` (gerbang M8, env bersih)
- Hasil: **408 passed, 1 skipped, 0 failed** in 34.95 s
- Warnings: 9 × StarletteDeprecationWarning (httpx vs starlette.testclient, environment Python 3.14) — pre-existing, tidak gate-blocking
- Log mentah tidak disimpan (noise: dot-progress + stack path mesin dev)
