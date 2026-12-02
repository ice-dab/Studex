"use client";

import { useLang } from "@/i18n";
import { fmt } from "@/i18n";

export function CitationChart({ stats }: { stats: Record<string, number> }) {
  const { t } = useLang();
  const entries = Object.entries(stats)
    .map(([year, count]) => ({ year: Number(year), count }))
    .filter((e) => Number.isFinite(e.year) && Number.isFinite(e.count))
    .sort((a, b) => a.year - b.year);
  if (entries.length === 0) return null;

  const max = Math.max(...entries.map((e) => e.count), 1);
  const pct = (n: number) => `${Math.max((n / max) * 100, 2)}%`;

  return (
    <figure className="card p-4">
      <figcaption className="mb-4 font-semibold">{t("topic.chartTitle")}</figcaption>
      <div className="overflow-x-auto" role="img" aria-label={`${t("topic.chartTitle")}: ${entries.map((e) => `${e.year} ${e.count}`).join(", ")}`}>
        <ul className="flex items-end gap-2" style={{ height: "160px" }}>
          {entries.map((e) => (
            <li key={e.year} className="flex h-full min-w-[28px] flex-1 flex-col justify-end">
              <div
                className="rounded-t bg-teal"
                style={{ height: pct(e.count) }}
                title={`${e.year}: ${e.count}`}
              />
            </li>
          ))}
        </ul>
        <ul className="mt-2 flex gap-2">
          {entries.map((e) => (
            <li key={e.year} className="min-w-[28px] flex-1 text-center text-xs text-ink/70">
              {e.year}
            </li>
          ))}
        </ul>
      </div>
      <details className="mt-4">
        <summary className="cursor-pointer text-sm font-medium text-teal-hover">
          {t("topic.chartTable")}
        </summary>
        <table className="mt-2 w-full text-sm">
          <caption className="sr-only">{t("topic.chartTable")}</caption>
          <thead>
            <tr>
              <th scope="col">{t("topic.year")}</th>
              <th scope="col">{t("topic.count")}</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((e) => (
              <tr key={e.year}>
                <td>{e.year}</td>
                <td>{e.count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <p className="sr-only">{fmt(t("topic.papersListed"), { n: entries.reduce((s, e) => s + e.count, 0) })}</p>
    </figure>
  );
}
