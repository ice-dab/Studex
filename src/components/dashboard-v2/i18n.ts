// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
// Dashboard v2 i18n — copy EN/BM persis docs/DASHBOARD-SPEC.md §9 (tabel penuh).
// Modul lokal (bukan src/i18n global) supaya landing tidak tersentuh.

export type Lang = "en" | "bm";

export const COPY = {
  nav: { dashboard: ["Dashboard", "Papan pemuka"], workspace: ["Workspace", "Ruang kerja"], library: ["My Library", "Pustaka Saya"], converter: ["File Converter", "Penukar Fail"], transcribe: ["Media Transcribe", "Transkrip Media"], settings: ["Settings", "Tetapan"], history: ["History", "Sejarah"] }, // M8: sidebar datar 7 item
  research: {
    new: ["New workspace", "Ruang kerja baharu"], // w11: rename dari "New research" (buka modal)
    literature: ["Literature search", "Carian literatur"],
    library: ["My library", "Pustaka saya"],
    workspace: ["Workspace", "Ruang kerja"],
    assistant: ["Research assistant", "Pembantu penyelidikan"],
    transcriber: ["Media transcriber", "Pem transkrip media"],
    history: ["History", "Sejarah"],
  },
  topbar: { search: ["Search papers, DOIs or authors", "Cari kertas, DOI atau penulis"], add: ["Add new workspace", "Tambah ruang kerja baharu"] }, // w11 rename
  welcome: {
    title: ["Welcome back, {name}.", "Selamat kembali, {name}."],
    lead: ["Pick up where you left off, or open a workspace.", "Sambung dari tempat anda berhenti, atau buka ruang kerja."],
  },
  ws: {
    title: ["Your workspaces", "Ruang kerja anda"],
    new: ["+ New workspace", "+ Ruang kerja baharu"],
    newProject: ["+ New project", "+ Projek baharu"],
    viewall: ["View all", "Lihat semua"],
    meta: ["{n} projects · updated {date}", "{n} projek · dikemas kini {date}"],
    today: ["today", "hari ini"],
  },
  recent: {
    title: ["Recent research", "Penyelidikan terkini"],
    eyebrow: ["Last opened · 5 newest", "Dibuka terakhir · 5 terbaharu"],
    col: { project: ["Project", "Projek"], purpose: ["Purpose", "Tujuan"], status: ["Status", "Status"] },
  },
  status: {
    verified: ["Verified", "Disahkan"],
    completed: ["Completed", "Selesai"],
    review: ["In review", "Dalam semakan"],
    check: ["Needs check", "Perlu semak"],
    draft: ["Draft", "Draf"],
  },
  empty: { ws: ["Start your first workspace.", "Mulakan ruang kerja pertama anda."], recent: ["Nothing opened yet.", "Belum ada yang dibuka."] },
  misc: {
    loading: ["Loading…", "Memuatkan…"],
    errorTitle: ["We couldn't load this.", "Kami tidak dapat memuatkan ini."],
    tryAgain: ["Try again", "Cuba lagi"],
    today: ["today", "hari ini"],
  },
} as const;

export function pick(lang: Lang, pair: readonly [string, string]): string {
  return lang === "en" ? pair[0] : pair[1];
}

export function fmtLang(lang: Lang): "en" | "ms" {
  return lang === "en" ? "en" : "ms";
}
