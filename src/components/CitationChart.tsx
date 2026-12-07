"use client";

import { useLang } from "@/i18n";
import { fmt } from "@/i18n";

export function CitationChart({ stats }: { stats: Record<string, number> }) {
  const { t } = useLang();
  const entries = Object.entries(stats)
    .map(([year, count]) => ({ year: Number(year), count }))
    .filter((e) => Number.isFinite(e.year) && Number.isFinite(e.count))
    .filter((e) => e.count > 0)
    .sort((a, b) => a.year - b.year);
  if (entries.length === 0) return null;

  // s2uifinalfe2: rentang penuh min..max tahun BER-DATA — tahun absen dalam
  // rentang dirender 0 (bukan chart 1993-2026 padahal data 2022-2026).
  const first = entries[0].year;
  const last = entries[entries.length - 1].year;
  const byYear = new Map(entries.map((e) => [e.year, e.count]));
  const bars: { year: number; count: number }[] = [];
  for (let y = first; y <= last; y++) bars.push({ year: y, count: byYear.get(y) ?? 0 });

  const max = Math.max(...bars.map((e) => e.count), 1);
  const pct = (n: number) => `${Math.max((n / max) * 100, 2)}%`;

  return (
    <figure className="v2-card p-5">
      <figcaption className="v2-eyebrow mb-4">{t("topic.chartTitle")}</figcaption>
      <div className="overflow-x-auto" role="img" aria-label={`${t("topic.chartTitle")}: ${bars.map((e) => `${e.year} ${e.count}`).join(", ")}`}>
        <ul className="flex min-w-max items-end gap-2" style={{ height: "160px" }}>
          {bars.map((e) => (
            <li key={e.year} className="flex h-full w-[36px] flex-col justify-end">
              <div
                className="v2-bar"
                style={{ height: pct(e.count) }}
                title={`${e.year}: ${e.count}`}
              />
            </li>
          ))}
        </ul>
        <ul className="mt-2 flex min-w-max gap-2">
          {bars.map((e) => (
            <li key={e.year} className="v2-meta w-[36px] text-center">
              {e.year}
            </li>
          ))}
        </ul>
      </div>
      <details className="mt-4">
        <summary className="v2-link flex min-h-[44px] cursor-pointer items-center">
          {t("topic.chartTable")}
        </summary>
        <table className="mt-2 w-full text-left text-[16px] [&_td]:border-t [&_td]:border-[var(--line-soft)] [&_td]:py-2 [&_th]:v2-eyebrow [&_th]:pb-2 [&_th]:font-normal">
          <caption className="sr-only">{t("topic.chartTable")}</caption>
          <thead>
            <tr>
              <th scope="col">{t("topic.year")}</th>
              <th scope="col">{t("topic.count")}</th>
            </tr>
          </thead>
          <tbody>
            {bars.map((e) => (
              <tr key={e.year}>
                <td>{e.year}</td>
                <td>{e.count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <p className="sr-only">{fmt(t("topic.papersListed"), { n: bars.reduce((s, e) => s + e.count, 0) })}</p>
    </figure>
  );
}
