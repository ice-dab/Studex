// RUN_ID=s1b2-20261207-owl
// S1b #2: bus kecil sidebar -> ChatPane buka panel riset proyek aktif.
// ponytail: modul 10 baris; upgrade ke context bila >1 jenis event lintas
// komponen project muncul.
export const RESEARCH_EVENT = "studex:open-research";

export const researchBus = {
  open() {
    window.dispatchEvent(new CustomEvent(RESEARCH_EVENT));
  },
};
