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
    descLabel: ["Description / purpose (optional)", "Penerangan / tujuan (pilihan)"],
    descPlaceholder: [
      "What is this workspace about? This gives the AI context for every project inside.",
      "Tentang apa ruang kerja ini? Ini memberi konteks AI bagi setiap projek di dalamnya.",
    ],
    descCounter: ["{n} / 400", "{n} / 400"],
    more: ["More options", "Lagi pilihan"],
    outLangLabel: ["Output language", "Bahasa output"],
    citeLabel: ["Default citation style", "Gaya sitaan lalai"],
    citeNote: ["You can change this per project.", "Anda boleh ubah ini bagi setiap projek."],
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
  },
  errors: {
    title: ["Give your workspace a title.", "Beri tajuk ruang kerja anda."],
    type: ["Choose a type to continue.", "Pilih satu jenis untuk teruskan."],
    duplicate: ["You already have a workspace with this title.", "Anda sudah ada ruang kerja dengan tajuk ini."],
  },
  ctaJournal: ["Add entry", "Tambah entri"],
  cta: ["Add project", "Tambah projek"],
  langOpt: { en: ["English", "English"], ms: ["Bahasa Melayu", "Bahasa Melayu"] },
} as const;

export type WorkspaceType = "research_paper" | "assignment" | "journal" | "essay";
export const WORKSPACE_TYPES: WorkspaceType[] = ["research_paper", "assignment", "journal", "essay"];
export const CITATION_STYLES = ["APA 7", "MLA 9", "Chicago", "Harvard", "IEEE", "Vancouver", "Other"] as const;
export type CitationStyle = (typeof CITATION_STYLES)[number];

export { pick };
