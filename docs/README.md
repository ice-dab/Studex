# Studex — Docs Index

Indeks seluruh dokumentasi repo. Status: **current** (aktif dipakai), **superseded** (digantikan, disimpan untuk riwayat), **archive** (arsip selesai/berumur).

## Product spec

| File | Deskripsi | Status |
|---|---|---|
| [PRD.md](PRD.md) | PRD final: spec produk current (badan v2) + section History untuk konteks v1. Menggantikan PRD-v2.md. | current |
| [PRD-wave5-ai-toolkit.md](PRD-wave5-ai-toolkit.md) | PRD mini scope terpisah: AI Research Toolkit (wave 5). | current |
| [DASHBOARD-SPEC.md](DASHBOARD-SPEC.md) | Spec desain dashboard utama (desktop-first, referensi mockup). | current |
| [contributions.md](contributions.md) | Tabel kontribusi tim TATAU NAMA BUATAPA. | current |

## Keputusan & asumsi

| File | Deskripsi | Status |
|---|---|---|
| [DECISIONS.md](DECISIONS.md) | Log keputusan teknis per wave/RUN_ID (audit, devops, fix QA). | current |
| [ASSUMPTIONS.md](ASSUMPTIONS.md) | Keputusan desain & gap yang ditunda, per wave. | current |
| [LLM-OPTIONS-F4.md](LLM-OPTIONS-F4.md) | Opsi LLM fitur F4 — dokumen keputusan, tidak ada yang diaktifkan (ILMU internal + fallback extractive). | current (keputusan: no-op) |

## Wave & kontrak

| File | Deskripsi | Status |
|---|---|---|
| [WAVE6-PPTX-ADVISOR.md](WAVE6-PPTX-ADVISOR.md) | Wave 6: pptx ingest + research advisor rule-based. | archive |
| [WAVE7-API-CONTRACT.md](WAVE7-API-CONTRACT.md) | Kontrak API wave 7: workspace → project + persisted ask. Status FINAL (backend). | archive (kontrak wave selesai) |
| [WAVE11-README.md](WAVE11-README.md) | Wave 11: modal "New workspace" + empty state post-create. | archive |
| [csp-migration.md](csp-migration.md) | QA-006: migrasi CSP bertahap report-only → enforce. | current |
| [NEON-AUTH-MIGRATION.md](NEON-AUTH-MIGRATION.md) | Migrasi auth ke Neon Postgres. | current |

## Redesign (sir)

Direktori [REDESIGN/](REDESIGN/) — hasil kerja redesign sir: audit, arsitektur, journey, milestones, acceptance, spec M4/M7/M8, review R1, referensi visual. Direktori [reconstruction/](reconstruction/) berisi bukti QA implementasi vs referensi (screenshots, notes, report) — referensi aktif, jangan dihapus. Status: current.

## QA evidence

Direktori [qa-evidence/](qa-evidence/) — JSON evidence QA (QA-005 FE e2e, QA-012 CSP-report lokal, QA-016 accessible names). Status: current.

## Lainnya

| File | Deskripsi | Status |
|---|---|---|
| [.upstream-sync.txt](.upstream-sync.txt) | Discussion paper hackathon (upstream submission material). | archive |

## Di luar docs/

| Path | Deskripsi | Status |
|---|---|---|
| [../deploy/](../deploy/) | Runbook deploy EC2 aktif: update.sh, cutover, systemd, caddy/nginx, migrasi Neon. | current |
| [../.lead/](../.lead/) | Kontrak gate per wave (dipakai audit). Jangan disentuh. | current (audit) |
| [../BLOCKERS.md](../BLOCKERS.md) | Blocker terbuka (NS Cloudflare lama). | current |
| [../README.md](../README.md) | README root repo. | current |
| [../docs/history/](history/) | Brief goal wave 2 lama (ai-audit, appsec, gates-context) — diarsipkan. | archive |
