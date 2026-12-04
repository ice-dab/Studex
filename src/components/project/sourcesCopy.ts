// RUN_ID=9589b4c6-60c1-40c2-864c-ef520504cf37
// M8b: teks pop-up Sources (tab Sources + tombol header). Pasangan [EN, MS].
import type { Pair } from "./copy";

export const S = {
  sourcesBtn: ["Sources", "Sumber"],
  sourcesBtnA11y: ["Sources and resources", "Sumber dan bahan"],
  openSources: ["Open sources", "Buka sumber"],
  dialogTitle: ["Sources", "Sumber"],
  tabDocs: ["Resources", "Bahan"],
  tabSources: ["Sources", "Sumber"],
  relevance: ["Relevance", "Relevansi"],
  credibility: ["Credibility", "Kredibilitas"],
  citations: ["Citations", "Sitasi"],
  summarize: ["Summarize", "Ringkaskan"],
  summarizing: ["Summarizing…", "Meringkaskan…"],
  retry: ["Try again", "Coba lagi"],
  citeBtn: ["Cite", "Kutip"],
  citeHeading: ["Copy citation", "Salin sitasi"],
  citeStyle: ["Style", "Gaya"],
  copy: ["Copy", "Salin"],
  copied: ["Copied", "Tersalin"],
  copyFail: ["Could not copy. Select the text and copy manually.", "Tidak dapat menyalin. Pilih teks lalu salin manual."],
  prisma: ["PRISMA flow", "Aliran PRISMA"],
  sourcesEmpty: ["No sources yet. Run a Literature Search in chat, then save papers here.", "Belum ada sumber. Jalankan Literature Search di sembang, lalu simpan kertas di sini."],
  sourcesLoading: ["Loading sources", "Memuatkan sumber"],
  sourcesErr: ["Could not load sources.", "Sumber tidak dapat dimuatkan."],
  sourceUnavailable: ["is not available right now.", "tidak tersedia sekarang."],
  degraded: ["Shown without relevance ranking.", "Ditampilkan tanpa pemeringkatan relevansi."],
  openInSources: ["Open in Sources", "Buka di Sources"],
  litFound: ["papers found", "kertas ditemui"],
  sourceErrRetry: ["Some sources failed. Results may be incomplete.", "Sebahagian sumber gagal. Hasil mungkin tidak lengkap."],
} satisfies Record<string, Pair>;
