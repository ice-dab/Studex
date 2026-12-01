"use client";

import { createContext, useContext, useEffect, useState } from "react";

export type Lang = "en" | "ms";

// ponytail: ~15 flat keys per language, no library; upgrade to next-intl only if real i18n needs arrive.
const dict: Record<Lang, Record<string, string>> = {
  en: {
    "nav.dashboard": "Dashboard",
    "nav.login": "Log in",
    "nav.signup": "Sign up",
    "hero.tagline": "AI research that solved most student problem",
    "hero.cta": "Start researching",
    "search.placeholder": "Search journals, e.g. machine learning in education",
    "search.button": "Search",
    "search.loading": "Searching journals...",
    "search.error": "Something went wrong. Please try again.",
    "search.retry": "Retry",
    "search.empty": "No results found. Try a different query.",
    "search.results": "Results",
    "export.md": "Export Markdown",
    "export.pdf": "Export PDF",
    "tool.journal": "Journal Search",
    "tool.journal.desc": "Find credible journals fast",
    "tool.credibility": "Credibility Check",
    "tool.credibility.desc": "Objective rubric per paper",
    "tool.transcription": "Transcription",
    "tool.transcription.desc": "Coming soon (F04)",
    "auth.email": "Email",
    "auth.password": "Password",
    "auth.submit": "Submit",
    "auth.notImplemented": "Not implemented yet — skeleton only.",
    "common.loading": "Loading...",
    "paper.citations": "citations",
    "paper.retracted": "RETRACTED",
    "paper.score": "Score",
    "paper.citationBand": "Citation band",
    "paper.predatoryFlags": "Predatory flags",
    "paper.metadata": "Metadata complete",
    "paper.narrative": "Narrative",
    "paper.back": "Back to results",
  },
  ms: {
    "nav.dashboard": "Papan Pemuka",
    "nav.login": "Log masuk",
    "nav.signup": "Daftar",
    "hero.tagline": "Penyelidikan AI yang menyelesaikan kebanyakan masalah pelajar",
    "hero.cta": "Mula menyelidik",
    "search.placeholder": "Cari jurnal, cth. pembelajaran mesin dalam pendidikan",
    "search.button": "Cari",
    "search.loading": "Mencari jurnal...",
    "search.error": "Sesuatu tidak kena. Sila cuba lagi.",
    "search.retry": "Cuba semula",
    "search.empty": "Tiada hasil. Cuba kueri lain.",
    "search.results": "Hasil",
    "export.md": "Eksport Markdown",
    "export.pdf": "Eksport PDF",
    "tool.journal": "Carian Jurnal",
    "tool.journal.desc": "Cari jurnal berkredibiliti dengan pantas",
    "tool.credibility": "Semakan Kredibiliti",
    "tool.credibility.desc": "Rubrik objektif bagi setiap kertas",
    "tool.transcription": "Transkripsi",
    "tool.transcription.desc": "Akan datang (F04)",
    "auth.email": "E-mel",
    "auth.password": "Kata laluan",
    "auth.submit": "Hantar",
    "auth.notImplemented": "Belum dilaksanakan — rangka sahaja.",
    "common.loading": "Memuatkan...",
    "paper.citations": "petikan",
    "paper.retracted": "DITARIK BALIK",
    "paper.score": "Skor",
    "paper.citationBand": "Jalur petikan",
    "paper.predatoryFlags": "Penanda jurnal pemangsa",
    "paper.metadata": "Metadata lengkap",
    "paper.narrative": "Naratif",
    "paper.back": "Kembali ke hasil",
  },
};

export function t(lang: Lang, key: string): string {
  return dict[lang][key] ?? dict.en[key] ?? key;
}

const LangContext = createContext<{ lang: Lang; setLang: (l: Lang) => void }>({
  lang: "en",
  setLang: () => {},
});

export function LangProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");

  useEffect(() => {
    const saved = window.localStorage.getItem("studex-lang");
    if (saved === "en" || saved === "ms") setLangState(saved);
  }, []);

  const setLang = (l: Lang) => {
    setLangState(l);
    window.localStorage.setItem("studex-lang", l);
  };

  return <LangContext.Provider value={{ lang, setLang }}>{children}</LangContext.Provider>;
}

export function useLang() {
  const { lang, setLang } = useContext(LangContext);
  return { lang, setLang, t: (key: string) => t(lang, key) };
}
