"use client";

import Link from "next/link";
import { useLang } from "@/i18n";

export function Header() {
  const { lang, setLang, t } = useLang();
  return (
    <header className="flex items-center justify-between border-b p-4">
      <Link href="/" className="text-lg font-bold">Studex</Link>
      <nav className="flex items-center gap-4">
        <Link href="/dashboard" className="hover:underline">{t("nav.dashboard")}</Link>
        <Link href="/login" className="hover:underline">{t("nav.login")}</Link>
        <select
          aria-label="Language"
          value={lang}
          onChange={(e) => setLang(e.target.value as "en" | "ms")}
          className="rounded border p-1"
        >
          <option value="en">EN</option>
          <option value="ms">BM</option>
        </select>
      </nav>
    </header>
  );
}
