// Fictional sample data — copied verbatim from the reference site
// (studex-lab emergentagent landing, EN strings; BM labels via i18n keys).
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
};

export type Signal = {
  name: { en: string; bm: string };
  weight: string; // "25%"
  score: number;
  rationale: { en: string; bm: string };
};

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

export const PAPERS: Paper[] = [
  {
    id: "fewshot",
    title: "Few-Shot Hallucination Detection in Large Generative Language Models",
    authors: "S. Chen, M. Vance, E. Rostova",
    year: 2024, venue: "Journal of Machine Cognition", citations: 412, score: 96, tier: "credible",
  },
  {
    id: "microplastic",
    title: "Microplastic Particle Translocation Across the Blood–Brain Barrier in Murine Models",
    authors: "H. Becker, S. Al-Mansoor, K. Takahashi",
    year: 2024, venue: "Environmental Health Review", citations: 178, score: 91, tier: "credible",
  },
  {
    id: "x17",
    title: "Rapid Antiviral Efficacy of Compound X-17 Against Emerging Strains: A Retrospective Analysis",
    authors: "P. D. Laurent, M. B. Dupont",
    year: 2021, venue: "International Journal of Emerging Medical Protocols", citations: 620, score: 20, tier: "retracted",
    doi: "10.0000/sample.ijemp.2021.100412",
    alert: {
      en: "Retracted by the publisher: patient records could not be verified during an integrity audit.",
      bm: "Ditarik balik oleh penerbit: rekod pesakit tidak dapat disahkan semasa audit integriti.",
      note: {
        en: "A confirmed retraction overrides the total. This paper is Flagged regardless of other signals.",
        bm: "Penarikan balik yang disahkan mengatasi jumlah skor. Kertas ini Dibenderakan tanpa mengira isyarat lain.",
      },
    },
    signals: [
      { name: { en: "Citation band", bm: "Jalur sitasi" }, weight: "25%", score: 30, rationale: { en: "High count, but most recent citations refute it", bm: "Jumlah tinggi, tetapi kebanyakan sitasi terkini menyangkalnya" } },
      { name: { en: "Retraction", bm: "Penarikan balik" }, weight: "30%", score: 0, rationale: { en: "Confirmed retraction notice attached to the DOI", bm: "Notis penarikan balik disahkan pada DOI" } },
      { name: { en: "Predatory checklist", bm: "Senarai semak pemangsa" }, weight: "25%", score: 40, rationale: { en: "Review completed in under 72 hours", bm: "Semakan selesai dalam kurang 72 jam" } },
      { name: { en: "Metadata", bm: "Metadata" }, weight: "20%", score: 12, rationale: { en: "Primary data withheld on request", bm: "Data primer tidak diberikan apabila diminta" } },
    ],
  },
  {
    id: "ultrasound",
    title: "Neuroplasticity Modulation via Low-Intensity Ultrasound: Clinical Pilot Findings",
    authors: "J. A. Miller, K. Sato, R. Gomez",
    year: 2025, venue: "Preprint server (not peer reviewed)", citations: 14, score: 68, tier: "check",
  },
  {
    id: "socialmedia",
    title: "Social Media Use and Exam Performance: A Cross-Sectional Survey of 214 Undergraduates",
    authors: "N. Rahman, L. Tan",
    year: 2023, venue: "Asian Journal of Education Studies", citations: 9, score: 70, tier: "check",
  },
  {
    id: "binaural",
    title: "Subliminal Cognitive Enhancement via Binaural Frequencies in Learning Environments",
    authors: "V. S. Thorne, G. N. Wallace",
    year: 2022, venue: "Global Research Review of Mind Sciences", citations: 39, score: 39, tier: "predatory",
    doi: "10.0000/sample.grrms.2022.091",
    alert: {
      en: "Predatory publisher signals: unverifiable editorial board, no recognised indexing, pay-to-publish within days.",
      bm: "Tanda penerbit pemangsa: lembaga editorial tidak dapat disahkan, tiada pengindeksan diiktiraf, bayar-untuk-terbit dalam beberapa hari.",
    },
    signals: [
      { name: { en: "Citation band", bm: "Jalur sitasi" }, weight: "25%", score: 35, rationale: { en: "Citations come mostly from the same author group", bm: "Sitasi kebanyakannya daripada kumpulan pengarang yang sama" } },
      { name: { en: "Retraction", bm: "Penarikan balik" }, weight: "30%", score: 70, rationale: { en: "No retraction, but no integrity policy published", bm: "Tiada penarikan balik, tetapi tiada polisi integriti" } },
      { name: { en: "Predatory checklist", bm: "Senarai semak pemangsa" }, weight: "25%", score: 15, rationale: { en: "Fails 6 of 8 predatory checklist items", bm: "Gagal 6 daripada 8 item senarai semak pemangsa" } },
      { name: { en: "Metadata", bm: "Metadata" }, weight: "20%", score: 28, rationale: { en: "No data repository or analysis script", bm: "Tiada repositori data atau skrip analisis" } },
    ],
  },
  {
    id: "coherence",
    title: "Room-Temperature Coherence in Organic Superconductors: A Re-examination",
    authors: "K. V. Ramaswamy, T. L. Henderson",
    year: 2023, venue: "Letters in Condensed Matter", citations: 88, score: 94, tier: "credible",
  },
];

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
