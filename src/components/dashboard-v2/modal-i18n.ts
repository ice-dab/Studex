// RUN_ID=e01a9337-c756-4ecb-8559-67193795949d
/* i18n "New workspace" modal per docs/MODAL-NEW-WORKSPACE-SPEC.md.
   Modul lokal sejajar i18n.ts dashboard-v2 (JANGAN sentuh i18n global landing).
   EN/BM pairs, indeks 0 = EN, 1 = BM. */

import type { Lang } from "./i18n";
import { pick } from "./i18n";

export const MODAL_COPY = {
  eyebrow: ["NEW WORKSPACE", "RUANG KERJA BAHARU"],
  title: ["Start a workspace.", "Mulakan ruang kerja."],
  sub: [
    "A workspace holds all the projects for one course or one piece of work.",
    "Ruang kerja menyimpan semua projek bagi satu kursus atau satu kerja.",
  ],
  close: ["Close", "Tutup"],
  cancel: ["Cancel", "Batal"],
  create: ["Create workspace", "Cipta ruang kerja"],
  creating: ["Creating…", "Mencipta…"],
  /** confirm dirty close; %s = judul dialog */
  dirtyTitle: ["Discard this workspace?", "Buang ruang kerja ini?"],
  dirtyBody: [
    "You have unsaved details. Closing the form will discard them.",
    "Anda ada butiran belum disimpan. Menutup borang akan membuangnya.",
  ],
  discard: ["Discard", "Buang"],
  keep: ["Keep editing", "Teruskan mengedit"],
  fields: {
    titleLabel: ["Workspace / course title", "Tajuk ruang kerja / kursus"],
    titlePlaceholder: [
      "e.g. Research Methods, or Thesis: AI in Education",
      "cth. Kaedah Penyelidikan, atau Tesis: AI dalam Pendidikan",
    ],
    titleCounter: ["{n} / 80", "{n} / 80"],
    typeLabel: ["Type", "Jenis"],
    typeHint: [
      "Projects inside will be called entries.",
      "Projek di dalamnya akan dipanggil entri.",
    ],
    descLabel: ["Description / purpose", "Penerangan / tujuan"],
    descLabelOthers: ["Describe your work (required)", "Terangkan kerja anda (wajib)"],
    descPlaceholder: [
      "What is this workspace about? This gives the AI context for every project inside.",
      "Tentang apa ruang kerja ini? Ini memberi konteks AI bagi setiap projek di dalamnya.",
    ],
    descPlaceholderOthers: [
      "What kind of work is this? The AI will suggest a structure from your description.",
      "Apakah jenis kerja ini? AI akan cadangkan struktur daripada penerangan anda.",
    ],
    descCounter: ["{n} / 400", "{n} / 400"],
    more: ["More options", "Lagi pilihan"],
    outLangLabel: ["Output language", "Bahasa output"],
    outLangPlaceholder: ["Search or type any language", "Cari atau taip mana-mana bahasa"],
    outLangNote: ["Any language is fine — type it.", "Mana-mana bahasa boleh — taipkan sahaja."],
    citeLabel: ["Default citation style", "Gaya sitaan lalai"],
    citeNote: ["You can change this per project.", "Anda boleh ubah ini bagi setiap projek."],
    levelLabel: ["Level", "Tahap"],
    fieldLabel: ["Field of study", "Bidang pengajian"],
    fieldPlaceholder: ["e.g. Economics, Computer Science", "cth. Ekonomi, Sains Komputer"],
  },
  types: {
    research_paper: {
      title: ["Research paper", "Kertas penyelidikan"],
      hint: ["Find sources, outline and draft a full paper.", "Cari sumber, garis dan draf kertas penuh."],
    },
    assignment: {
      title: ["Assignment", "Tugasan"],
      hint: ["Structured briefs with cited answers.", "Ringkasan berstruktur dengan jawapan bersitaan."],
    },
    journal: {
      title: ["Journal", "Jurnal"],
      hint: ["Ongoing entries with dated reflections.", "Entri berterusan dengan refleksi bertarikh."],
    },
    essay: {
      title: ["Essay", "Esei"],
      hint: ["Argument-driven short-form writing.", "Penulisan ringkas berdasarkan hujah."],
    },
    others: {
      title: ["Others", "Lain-lain"],
      hint: ["Tell us what this is in a sentence.", "Beritahu apa ini dalam satu ayat."],
    },
  },
  errors: {
    title: ["Give your workspace a title.", "Beri tajuk ruang kerja anda."],
    type: ["Choose a type to continue.", "Pilih satu jenis untuk teruskan."],
    descOthers: ["Describe your work to continue.", "Terangkan kerja anda untuk teruskan."],
    duplicate: ["You already have a workspace with this title.", "Anda sudah ada ruang kerja dengan tajuk ini."],
    offline: [
      "You appear to be offline. Check your connection and try again.",
      "Nampaknya anda di luar talian. Semak sambungan dan cuba lagi.",
    ],
    server: [
      "We couldn't create this workspace. Please try again.",
      "Kami tidak dapat mencipta ruang kerja ini. Sila cuba lagi.",
    ],
  },
  levels: {
    undergraduate: ["Undergraduate", "Sarjana Muda"],
    masters: ["Master's", "Sarjana"],
    phd: ["PhD", "PhD"],
    other: ["Other", "Lain-lain"],
  } as Record<WsLevel, readonly [string, string]>,
  ctaJournal: ["Add entry", "Tambah entri"],
  cta: ["Add project", "Tambah projek"],
  langOpt: { en: ["English", "English"], ms: ["Bahasa Melayu", "Bahasa Melayu"] },
} as const;

export type WorkspaceType = "research_paper" | "assignment" | "journal" | "essay" | "others";
export const WORKSPACE_TYPES: WorkspaceType[] = ["research_paper", "assignment", "journal", "essay", "others"];
export type WsLevel = "undergraduate" | "masters" | "phd" | "other";
export const WS_LEVELS: WsLevel[] = ["undergraduate", "masters", "phd", "other"];

/** label tampil vs nilai API (backend kontrak: "masters"). */
export function levelValue(l: WsLevel): string {
  return l === "masters" ? "masters" : l;
}

/** W20: kunci API sitaan (kontrak backend apa7|mla9|chicago|harvard|ieee|vancouver|other). */
export const CITATION_STYLES = [
  { value: "apa7", label: "APA 7" },
  { value: "mla9", label: "MLA 9" },
  { value: "chicago", label: "Chicago" },
  { value: "harvard", label: "Harvard" },
  { value: "ieee", label: "IEEE" },
  { value: "vancouver", label: "Vancouver" },
  { value: "other", label: "Other" },
] as const;
export type CitationStyle = (typeof CITATION_STYLES)[number]["value"];

export { pick };
