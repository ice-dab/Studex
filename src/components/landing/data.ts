// Fictional sample data — copied verbatim from the reference site
// (situdex-lab emergentagent landing, EN strings; BM labels via i18n keys).
//
// Scoring migrated from the reference papers.ts: score is COMPUTED, not
// hardcoded — score = round(Σ signal×weight) with WEIGHTS below, and
// status: retracted || score<50 -> flagged; <80 -> caution; else credible.
// Tier mapping (contract): credible->credible, caution->check,
// flagged->retracted (if retracted) | predatory — so the two red badges
// keep distinct labels in the UI.
export type Tier = "credible" | "check" | "retracted" | "predatory";

export type Paper = {
  id: string;
  title: string;
  authors: string;
  year: number;
  venue: string;
  citations: number;
  score: number;
  tier: Tier;
  doi?: string;
  alert?: { en: string; bm: string; note?: { en: string; bm: string } };
  signals?: Signal[];
  retracted?: boolean;
  predatory?: boolean;
};

export type Signal = {
  name: { en: string; bm: string };
  weight: string; // "25%"
  score: number;
  rationale: { en: string; bm: string };
};

// Reference WEIGHTS (papers.ts): citation .25, retraction .3, predatory .25, metadata .2.
export const WEIGHTS = { citation: 0.25, retraction: 0.3, predatory: 0.25, metadata: 0.2 } as const;

export const SIGNALS_METHOD: { num: string; weight: string; title: { en: string; bm: string }; body: { en: string; bm: string } }[] = [
  {
    num: "01", weight: "25%",
    title: { en: "Citation band", bm: "Jalur sitasi" },
    body: {
      en: "We place citations in a band relative to the paper's field and year, then separate supporting citations from refutations. Popular is not the same as right.",
      bm: "Sitasi diletakkan dalam jalur berbanding bidang dan tahun kertas, kemudian sitasi sokongan diasingkan daripada sangkalan. Popular tidak semestinya betul.",
    },
  },
  {
    num: "02", weight: "30%",
    title: { en: "Retraction status", bm: "Status penarikan balik" },
    body: {
      en: "Retraction notices and expressions of concern are matched to the DOI. A confirmed retraction forces the badge to Flagged — no averaging it away.",
      bm: "Notis penarikan balik dan kenyataan kebimbangan dipadankan dengan DOI. Penarikan balik yang disahkan memaksa lencana menjadi Dibenderakan.",
    },
  },
  {
    num: "03", weight: "25%",
    title: { en: "Predatory checklist", bm: "Senarai semak pemangsa" },
    body: {
      en: "A visible checklist of publisher red flags: unusually fast review, unverifiable editors, missing indexing, pay-to-publish pressure.",
      bm: "Senarai semak tanda amaran penerbit: semakan terlalu pantas, editor yang tidak dapat disahkan, tiada pengindeksan, tekanan bayar-untuk-terbit.",
    },
  },
  {
    num: "04", weight: "20%",
    title: { en: "Metadata integrity", bm: "Integriti metadata" },
    body: {
      en: "Does the DOI resolve? Do authors, affiliations and dates agree across records? Is the data or code where the paper says it is?",
      bm: "Adakah DOI berfungsi? Adakah pengarang, afiliasi dan tarikh sepadan? Adakah data atau kod berada di tempat yang dinyatakan?",
    },
  },
];

const N_CITATION = { en: "Citation band", bm: "Jalur sitasi" };
const N_RETRACT = { en: "Retraction", bm: "Penarikan balik" };
const N_PRED = { en: "Predatory checklist", bm: "Senarai semak pemangsa" };
const N_META = { en: "Metadata", bm: "Metadata" };

// Raw records: signal scores + rationale per paper (reference format
// [score, en, bm] flattened into the Signal shape consumers already use).
type RawPaper = Omit<Paper, "score" | "tier" | "signals"> & { signals: Signal[] };

const RAW: RawPaper[] = [
  {
    id: "fewshot",
    title: "Few-Shot Hallucination Detection in Large Generative Language Models",
    authors: "S. Chen, M. Vance, E. Rostova",
    year: 2024, venue: "Journal of Machine Cognition", citations: 412,
    doi: "10.0000/sample.jmc.2024.0812",
    signals: [
      { name: N_CITATION, weight: "25%", score: 94, rationale: { en: "Top band for field and year; mostly supporting citations", bm: "Jalur teratas untuk bidang dan tahun; kebanyakan sitasi menyokong" } },
      { name: N_RETRACT, weight: "30%", score: 100, rationale: { en: "No retraction notice or expression of concern", bm: "Tiada notis penarikan balik atau kebimbangan" } },
      { name: N_PRED, weight: "25%", score: 98, rationale: { en: "Indexed journal, standard review timeline", bm: "Jurnal diindeks, tempoh semakan biasa" } },
      { name: N_META, weight: "20%", score: 92, rationale: { en: "DOI resolves; code and data linked", bm: "DOI berfungsi; kod dan data dipautkan" } },
    ],
  },
  {
    id: "microplastic",
    title: "Microplastic Particle Translocation Across the Blood–Brain Barrier in Murine Models",
    authors: "H. Becker, S. Al-Mansoor, K. Takahashi",
    year: 2024, venue: "Environmental Health Review", citations: 178,
    doi: "10.0000/sample.ehr.2024.13441",
    signals: [
      { name: N_CITATION, weight: "25%", score: 88, rationale: { en: "Strong band; cited across disciplines", bm: "Jalur kukuh; disitasi merentas bidang" } },
      { name: N_RETRACT, weight: "30%", score: 96, rationale: { en: "Clean record for paper and authors", bm: "Rekod bersih untuk kertas dan pengarang" } },
      { name: N_PRED, weight: "25%", score: 92, rationale: { en: "Established society journal", bm: "Jurnal persatuan yang mantap" } },
      { name: N_META, weight: "20%", score: 84, rationale: { en: "Ethics approval and protocol listed", bm: "Kelulusan etika dan protokol dinyatakan" } },
    ],
  },
  {
    id: "x17",
    title: "Rapid Antiviral Efficacy of Compound X-17 Against Emerging Strains: A Retrospective Analysis",
    authors: "P. D. Laurent, M. B. Dupont",
    year: 2021, venue: "International Journal of Emerging Medical Protocols", citations: 620,
    doi: "10.0000/sample.ijemp.2021.100412",
    retracted: true,
    alert: {
      en: "Retracted by the publisher: patient records could not be verified during an integrity audit.",
      bm: "Ditarik balik oleh penerbit: rekod pesakit tidak dapat disahkan semasa audit integriti.",
      note: {
        en: "A confirmed retraction overrides the total. This paper is Flagged regardless of other signals.",
        bm: "Penarikan balik yang disahkan mengatasi jumlah skor. Kertas ini Dibenderakan tanpa mengira isyarat lain.",
      },
    },
    signals: [
      { name: N_CITATION, weight: "25%", score: 30, rationale: { en: "High count, but most recent citations refute it", bm: "Jumlah tinggi, tetapi kebanyakan sitasi terkini menyangkalnya" } },
      { name: N_RETRACT, weight: "30%", score: 0, rationale: { en: "Confirmed retraction notice attached to the DOI", bm: "Notis penarikan balik disahkan pada DOI" } },
      { name: N_PRED, weight: "25%", score: 40, rationale: { en: "Review completed in under 72 hours", bm: "Semakan selesai dalam kurang 72 jam" } },
      { name: N_META, weight: "20%", score: 12, rationale: { en: "Primary data withheld on request", bm: "Data primer tidak diberikan apabila diminta" } },
    ],
  },
  {
    id: "ultrasound",
    title: "Neuroplasticity Modulation via Low-Intensity Ultrasound: Clinical Pilot Findings",
    authors: "J. A. Miller, K. Sato, R. Gomez",
    year: 2025, venue: "Preprint server (not peer reviewed)", citations: 14,
    doi: "10.0000/sample.preprint.2025.576201",
    signals: [
      { name: N_CITATION, weight: "25%", score: 62, rationale: { en: "Too early to place in a stable band", bm: "Terlalu awal untuk diletakkan dalam jalur stabil" } },
      { name: N_RETRACT, weight: "30%", score: 85, rationale: { en: "No flags; findings not yet replicated", bm: "Tiada bendera; dapatan belum direplikasi" } },
      { name: N_PRED, weight: "25%", score: 60, rationale: { en: "Preprint — no formal peer review yet", bm: "Pracetak — belum disemak rakan sebaya" } },
      { name: N_META, weight: "20%", score: 58, rationale: { en: "Small cohort (N=18); partial code shared", bm: "Kohort kecil (N=18); kod dikongsi sebahagian" } },
    ],
  },
  {
    id: "socialmedia",
    title: "Social Media Use and Exam Performance: A Cross-Sectional Survey of 214 Undergraduates",
    authors: "N. Rahman, L. Tan",
    year: 2023, venue: "Asian Journal of Education Studies", citations: 9,
    doi: "10.0000/sample.ajes.2023.0441",
    signals: [
      { name: N_CITATION, weight: "25%", score: 55, rationale: { en: "Low band for field and year", bm: "Jalur rendah untuk bidang dan tahun" } },
      { name: N_RETRACT, weight: "30%", score: 90, rationale: { en: "No retraction or correction found", bm: "Tiada penarikan balik atau pembetulan" } },
      { name: N_PRED, weight: "25%", score: 70, rationale: { en: "Indexed, but limited editorial information", bm: "Diindeks, tetapi maklumat editorial terhad" } },
      { name: N_META, weight: "20%", score: 60, rationale: { en: "Survey instrument not published", bm: "Instrumen tinjauan tidak diterbitkan" } },
    ],
  },
  {
    id: "binaural",
    title: "Subliminal Cognitive Enhancement via Binaural Frequencies in Learning Environments",
    authors: "V. S. Thorne, G. N. Wallace",
    year: 2022, venue: "Global Research Review of Mind Sciences", citations: 39,
    doi: "10.0000/sample.grrms.2022.091",
    predatory: true,
    alert: {
      en: "Predatory publisher signals: unverifiable editorial board, no recognised indexing, pay-to-publish within days.",
      bm: "Tanda penerbit pemangsa: lembaga editorial tidak dapat disahkan, tiada pengindeksan diiktiraf, bayar-untuk-terbit dalam beberapa hari.",
    },
    signals: [
      { name: N_CITATION, weight: "25%", score: 35, rationale: { en: "Citations come mostly from the same author group", bm: "Sitasi kebanyakannya daripada kumpulan pengarang yang sama" } },
      { name: N_RETRACT, weight: "30%", score: 70, rationale: { en: "No retraction, but no integrity policy published", bm: "Tiada penarikan balik, tetapi tiada polisi integriti" } },
      { name: N_PRED, weight: "25%", score: 15, rationale: { en: "Fails 6 of 8 predatory checklist items", bm: "Gagal 6 daripada 8 item senarai semak pemangsa" } },
      { name: N_META, weight: "20%", score: 28, rationale: { en: "No data repository or analysis script", bm: "Tiada repositori data atau skrip analisis" } },
    ],
  },
  {
    id: "coherence",
    title: "Room-Temperature Coherence in Organic Superconductors: A Re-examination",
    authors: "K. V. Ramaswamy, T. L. Henderson",
    year: 2023, venue: "Letters in Condensed Matter", citations: 88,
    doi: "10.0000/sample.lcm.2023.047001",
    signals: [
      { name: N_CITATION, weight: "25%", score: 89, rationale: { en: "Consistent cross-references from peers", bm: "Rujukan silang yang konsisten daripada rakan bidang" } },
      { name: N_RETRACT, weight: "30%", score: 100, rationale: { en: "Clean author and journal history", bm: "Sejarah pengarang dan jurnal bersih" } },
      { name: N_PRED, weight: "25%", score: 95, rationale: { en: "Long-standing society journal", bm: "Jurnal persatuan yang lama bertapak" } },
      { name: N_META, weight: "20%", score: 88, rationale: { en: "Raw measurement datasets provided", bm: "Set data pengukuran mentah disediakan" } },
    ],
  },
];

/** score = round(Σ signal×weight) — reference formula. */
export function computeScore(signals: Signal[]): number {
  const w = [WEIGHTS.citation, WEIGHTS.retraction, WEIGHTS.predatory, WEIGHTS.metadata];
  return Math.round(signals.reduce((a, s, i) => a + s.score * w[i], 0));
}

/** Reference status rule: retracted||score<50 -> flagged; <80 -> caution; else credible. */
export function computeStatus(p: { retracted?: boolean }, score: number): "flagged" | "caution" | "credible" {
  return p.retracted || score < 50 ? "flagged" : score < 80 ? "caution" : "credible";
}

/** status -> UI tier (contract): caution->check; flagged splits retracted/predatory. */
export function statusToTier(status: "flagged" | "caution" | "credible", p: { retracted?: boolean; predatory?: boolean }): Tier {
  if (status === "credible") return "credible";
  if (status === "caution") return "check";
  return p.retracted ? "retracted" : "predatory";
}

export const PAPERS: Paper[] = RAW.map((p) => {
  const score = computeScore(p.signals);
  const tier = statusToTier(computeStatus(p, score), p);
  return { ...p, score, tier };
});

export const HERO_PREVIEW: Paper[] = [PAPERS[1], PAPERS[3], PAPERS[2]];

export const TIER_LABEL: Record<Tier, { en: string; bm: string }> = {
  credible: { en: "Credible", bm: "Dipercayai" },
  check: { en: "Check", bm: "Semak" },
  retracted: { en: "Retracted", bm: "Ditarik balik" },
  predatory: { en: "Predatory", bm: "Pemangsa" },
};

export const FILTER_GROUP: { key: "all" | "credible" | "check" | "flagged"; label: { en: string; bm: string } }[] = [
  { key: "all", label: { en: "All", bm: "Semua" } },
  { key: "credible", label: { en: "Credible", bm: "Dipercayai" } },
  { key: "check", label: { en: "Check", bm: "Semak" } },
  { key: "flagged", label: { en: "Flagged", bm: "Dibenderakan" } },
];
