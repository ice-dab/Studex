# M4 report (shell tunggal, AppShell dihapus)
RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585

## Perubahan
- `src/components/AppShell.tsx` dihapus; grep `AppShell` di src = 0 referensi.
- Halaman bekas AppShell (library/synthesis, tools/pdf, tools/research, dashboard) pakai shell dashboard-v2 (Sidebar/Header).
- Nama merek "Situdex" lewat `src/components/dashboard-v2/name.ts`; i18n, landing, auth ikut.

## Gerbang lokal (fresh)
- `npx tsc --noEmit` exit 0
- `npm run build` exit 0
- `npm run lint` exit 0 (2 warning lama: NewProjectModal combobox aria, Sidebar useLayoutEffect deps)

## hero-fidelity: HEAD bersih vs working tree
Keputusan OWL (1): 45/52 diterima bila identik di HEAD bersih.
- HEAD bersih (git worktree 7188d69 + patch test `close()` + ekspektasi header lama "studex / search"): 45 PASS, 8 FAIL
- Working tree (ekspektasi "situdex / search", keputusan OWL (2)): 45 PASS, 8 FAIL
- Daftar FAIL identik (diff nama+status hanya beda teks header yang sengaja): caret span (3 lebar), stamp offset (3 lebar), card frame 360.
- Catatan: total 53 cek (bukan 52); 8 FAIL = pra-ada, bukan regresi M4.
- Bukti: `~/workspace/p0/evidence/m4-hero-fidelity-head-clean.txt`, `m4-hero-fidelity-worktree.txt`.
