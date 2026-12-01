/* Dashboard v2 mock data — copied verbatim from reference (sample data per reference disclaimer).
   RUN_ID=3dff0f65-38c6-40f6-b83f-7b3d1438d887 */

export type Status = "credible" | "check" | "flagged" | "retracted";

export interface Paper {
  id: string;
  code: string; // 2-letter journal monogram
  year: string;
  title: string;
  journal: string;
  citations: number;
  status: Status;
  score: number;
  doi: string;
  abstract: string;
  alert?: { title: string; body: string; stamp: string };
  callout?: string;
  signals: { label: string; weight: string; pct: number; red?: boolean }[];
}

export const PAPERS: Paper[] = [
  {
    id: "P1",
    code: "CA",
    year: "2024",
    title: "The Attention Economy and the New Shape of Scholarly Work",
    journal: "Journal of Cultural Analytics",
    citations: 284,
    status: "credible",
    score: 91,
    doi: "10.21428/6FFD8432.4F9A1C2D",
    abstract:
      "A longitudinal study of how academic discovery changes when research is shaped by recommendation systems.",
    callout: "Signals are aligned with a credible scholarly record.",
    signals: [
      { label: "Citation band", weight: "25%", pct: 88 },
      { label: "Retraction status", weight: "30%", pct: 100 },
      { label: "Predatory checklist", weight: "25%", pct: 83 },
      { label: "Metadata integrity", weight: "20%", pct: 95 },
    ],
  },
  {
    id: "P2",
    code: "CE",
    year: "2023",
    title: "Generative Models in the Undergraduate Classroom",
    journal: "Computers & Education",
    citations: 68,
    status: "check",
    score: 68,
    doi: "10.1016/J.COMPEDU.2023.104902",
    abstract:
      "Early evidence on how generative models change coursework practice; metadata partially incomplete.",
    callout: "Some signals need a manual check before citing.",
    signals: [
      { label: "Citation band", weight: "25%", pct: 60 },
      { label: "Retraction status", weight: "30%", pct: 100 },
      { label: "Predatory checklist", weight: "25%", pct: 64 },
      { label: "Metadata integrity", weight: "20%", pct: 45, red: true },
    ],
  },
  {
    id: "P3",
    code: "RP",
    year: "2022",
    title: "When Metrics Mislead: Citation Counts and Research Quality",
    journal: "Research Policy",
    citations: 41,
    status: "flagged",
    score: 20,
    doi: "10.1016/J.RESPOL.2022.104552",
    abstract:
      "A critique of metric-driven evaluation. Multiple predatory-checklist signals flagged in the record.",
    callout: "Multiple signals flagged — verify the record before citing.",
    signals: [
      { label: "Citation band", weight: "25%", pct: 22 },
      { label: "Retraction status", weight: "30%", pct: 100 },
      { label: "Predatory checklist", weight: "25%", pct: 12, red: true },
      { label: "Metadata integrity", weight: "20%", pct: 30, red: true },
    ],
  },
  {
    id: "P4",
    code: "PO",
    year: "2021",
    title: "A Framework for Open Peer Review in the Social Sciences",
    journal: "PLOS ONE",
    citations: 193,
    status: "retracted",
    score: 12,
    doi: "10.1371/JOURNAL.PONE.0254402",
    abstract:
      "An early framework for transparent review practices. Retraction notice detected in publisher metadata.",
    alert: {
      title: "Publisher retraction found",
      body: "This record has a retraction notice. Treat all claims with caution and check the publisher record before citing.",
      stamp: "RETRACTION CAUGHT",
    },
    signals: [
      { label: "Citation band", weight: "25%", pct: 88 },
      { label: "Retraction status", weight: "30%", pct: 4, red: true },
      { label: "Predatory checklist", weight: "25%", pct: 83 },
      { label: "Metadata integrity", weight: "20%", pct: 95 },
    ],
  },
];

export const STATUS_UI: Record<Status, { icon: string; text: string; pill: string; bar: string }> = {
  credible: {
    icon: "check",
    text: "text-[#0A6847]",
    pill: "bg-[#E3EFEA] text-[#0A6847]",
    bar: "bg-[#0A6847]",
  },
  check: {
    icon: "warn",
    text: "text-[#B85D19]",
    pill: "bg-[#F7EBDD] text-[#8A4513]",
    bar: "bg-[#B85D19]",
  },
  flagged: {
    icon: "alert",
    text: "text-[#B9382C]",
    pill: "bg-[#F8E5E3] text-[#B9382C]",
    bar: "bg-[#B9382C]",
  },
  retracted: {
    icon: "alert",
    text: "text-[#B9382C]",
    pill: "bg-[#F8E5E3] text-[#B9382C]",
    bar: "bg-[#B9382C]",
  },
};

export const STATUS_ICON_PATHS: Record<Status, React.ReactNode> = {
  credible: (<><path d="m5 12 5 5 9-9" /></>),
  check: (<><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" /><path d="M12 9v4" /><path d="M12 17h.01" /></>),
  flagged: (<><circle cx="12" cy="12" r="10" /><path d="M12 8v4" /><path d="M12 16h.01" /></>),
  retracted: (<><circle cx="12" cy="12" r="10" /><path d="m15 9-6 6" /><path d="m9 9 6 6" /></>),
};

export const NAV = [
  { name: "Search", icon: "search" },
  { name: "Papers", icon: "doc" },
  { name: "History", icon: "clock" },
  { name: "Rubric", icon: "grid" },
  { name: "Settings", icon: "gear" },
] as const;
