"use client";

import Link from "next/link";
import { useLang } from "@/i18n";

export default function DashboardPage() {
  const { t } = useLang();

  const tools = [
    { href: "/search", title: t("tool.journal"), desc: t("tool.journal.desc"), soon: false },
    { href: "/search", title: t("tool.credibility"), desc: t("tool.credibility.desc"), soon: false },
    { href: null, title: t("tool.transcription"), desc: t("tool.transcription.desc"), soon: true },
  ];

  return (
    <section className="grid gap-4 py-8 sm:grid-cols-2 lg:grid-cols-3">
      {tools.map((tool) =>
        tool.soon || !tool.href ? (
          <div key={tool.title} className="rounded border p-6 opacity-60">
            <h2 className="font-semibold">{tool.title}</h2>
            <p className="text-sm text-gray-600">{tool.desc}</p>
          </div>
        ) : (
          <Link key={tool.title} href={tool.href} className="rounded border p-6 hover:bg-gray-50">
            <h2 className="font-semibold">{tool.title}</h2>
            <p className="text-sm text-gray-600">{tool.desc}</p>
          </Link>
        ),
      )}
    </section>
  );
}
