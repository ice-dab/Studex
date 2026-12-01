"use client";

import Link from "next/link";
import { useLang } from "@/i18n";

export default function Page() {
  const { t } = useLang();
  return (
    <section className="flex flex-col items-center gap-6 py-16 text-center">
      <h1 className="text-4xl font-bold">Studex</h1>
      <p className="max-w-xl text-lg text-gray-600">{t("hero.tagline")}</p>
      <Link
        href="/login"
        className="rounded bg-blue-600 px-6 py-3 font-medium text-white hover:bg-blue-700"
      >
        {t("hero.cta")}
      </Link>
    </section>
  );
}
