// QA-004: /terms 404 -> halaman legal minimal (placeholder singkat + kontak).
// Statis + bilingual ringkas via useLang (pola halaman publik lain). Tanpa
// chrome app (bukan isAppPath) — tampil dalam <main> lama seperti /landing.
"use client";

import { useLang } from "@/i18n";

export default function TermsPage() {
  const { t } = useLang();
  return (
    <main className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
      <p className="v2-eyebrow">LEGAL</p>
      <h1 className="v2-h1 mt-2.5 mb-4">{t("terms.h1")}</h1>
      <p className="v2-lead mb-8">{t("terms.lead")}</p>
      <div className="space-y-4 text-[16px] leading-relaxed text-[#3F3E38]">
        <p>{t("terms.p1")}</p>
        <p>{t("terms.p2")}</p>
        <p>{t("terms.p3")}</p>
      </div>
    </main>
  );
}
