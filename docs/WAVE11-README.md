# WAVE11 — "New workspace" modal + post-create empty state

RUN_ID=e01a9337-c756-4ecb-8559-67193795949d

Implementasi `docs/MODAL-NEW-WORKSPACE-SPEC.md` (spec mutlak, menang atas spec lama): modal "New workspace" (desktop centered + mobile bottom sheet 390px), empty state post-create, rename nav "New research" -> "New workspace" (buka modal, bukan navigasi). Light mode only, tanpa dependensi npm baru (motion = CSS murni `w11-*` di `src/app/globals.css`).

## File

| File | Peran |
| --- | --- |
| `src/components/dashboard-v2/NewWorkspaceModal.tsx` | Modal utama (semua state: default/hover/focus/filled/error/disabled/loading) |
| `src/components/dashboard-v2/modal-i18n.ts` | Kamus EN/BM modal + tipe + citation styles |
| `src/components/dashboard-v2/WorkspaceEmptyState.tsx` | Empty state post-create (Journal -> Entries/Entry) |
| `src/components/dashboard-v2/DashboardApp.tsx` | State `wsModalOpen`, handler `handleCreated` |
| `src/components/dashboard-v2/TopBar.tsx` | Tombol "Add new workspace" -> buka modal |
| `src/components/dashboard-v2/Sidebar.tsx` + `nav.tsx` + `i18n.ts` | Opsi dropdown Research "New workspace" -> buka modal (route `/research/new` TIDAK dihapus) |
| `src/app/workspace/[id]/page.tsx` | Render `WorkspaceEmptyState` saat `projects.length === 0` |
| `src/i18n/index.tsx` | Rename `nav.newResearch` (AppShell lama) |

## Props

```ts
NewWorkspaceModal({ open, onClose, onCreated, lang, existingTitles })
// open: boolean; onClose: () => void; onCreated: (ws: WorkspaceShape) => void;
// lang: "en" | "bm"; existingTitles: string[] (cek duplicate mock)

WorkspaceEmptyState({ lang, isJournal, onAdd })
// lang: "en" | "bm"; isJournal: boolean; onAdd: () => void (placeholder)
```

## State shape

```ts
// internal form NewWorkspaceModal
{ title, type: WorkspaceType|null, description, outputLang: "en"|"ms",
  citationStyle: CitationStyle, moreOpen, submitting, errTitle, errType, confirmOpen }

// hasil create (spec "context for later")
WorkspaceShape { id, title, type, description, outputLanguage, citationStyle, createdAt, projects: [] }

// respons API termap (kontrak locked POST /api/workspaces)
ApiWorkspace { id, name, type, project_count, description, output_language,
  citation_style, created_at, updated_at }
```

## Mock handler (lokasi + perilaku)

`createWorkspaceMock` di **bawah file `src/components/dashboard-v2/NewWorkspaceModal.tsx`** — async 800ms (spinner sesuai spec), cek duplicate title case-insensitive terhadap `existingTitles` (daftar `name` workspace termuat dari `GET /api/dashboard` di `DashboardApp.tsx`).

TODO sambung nyata: ganti body `createWorkspaceMock` dengan `POST /api/workspaces` body `{name, type, description?, output_language?, citation_style?}` (kontrak `.lead/w11/goal-backend.md`; mapper `mapApiWorkspace` sudah tersedia), lalu `refetch()` dashboard di `handleCreated`. Marker Journal/Entries sementara via `localStorage w11-ws-type-<id>` — ganti dengan `type` dari `GET /api/workspaces/<id>` saat backend expose.

## Aksesibilitas

role=dialog + aria-modal + aria-labelledby/aria-describedby; kartu type = button role=radio aria-checked + arrow-key nav (ArrowDown/Up/Left/Right); focus trap Tab/Shift+Tab; Esc tutup (confirm bila dirty); error aria-live polite (role=alert); kontras AA; initial focus title input.

## Motion (CSS murni, `src/app/globals.css` kelas `w11-*`)

Modal: fade + 8px translate + scale 0.98->1 180ms ease-out; mobile bottom sheet slide-up 200ms; backdrop fade 150ms; kartu 120ms border/tint; disclosure 200ms + chevron rotate; `prefers-reduced-motion` -> opacity saja.
