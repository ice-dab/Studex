"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, getHistory } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { StatusPill } from "@/components/StatusPill";
import { PURPOSE_LABEL } from "@/lib/types";
import type { HistoryItem } from "@/lib/types";

const SIZES = [25, 50, 100] as const;

export default function HistoryPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [size, setSize] = useState<number>(25);
  const [error, setError] = useState(false);

  useEffect(() => {
    const saved = Number(window.localStorage.getItem("studex-hist-size"));
    if (saved === 25 || saved === 50 || saved === 100) setSize(saved);
  }, []);

  const load = useCallback(
    (p: number, s: number) => {
      setItems(null);
      setError(false);
      getHistory({ page: p, size: s })
        .then((r) => {
          setItems(r.items);
          setTotal(r.total);
          setPages(r.pages);
          setPage(r.page);
        })
        .catch((e) => {
          if (e instanceof ApiError && e.status === 401) {
            clearSession();
            router.replace("/login");
          } else setError(true);
        });
    },
    [router],
  );

  useEffect(() => {
    load(page, size);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [size]);

  const changeSize = (s: number) => {
    window.localStorage.setItem("studex-hist-size", String(s));
    setSize(s);
    load(1, s);
  };

  const dateFmt = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString() : "—");

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <h1 className="font-serif text-2xl font-bold">{t("hist.title")}</h1>

        {items === null && !error && (
          <div role="status" aria-busy="true" className="flex flex-col gap-2">
            {Array.from({ length: 5 }, (_, i) => (
              <div key={i} className="h-16 rounded border border-ink/10 bg-ink/5" />
            ))}
            <span className="sr-only">{t("common.loading")}</span>
          </div>
        )}

        {error && (
          <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
            {t("err.generic")}
          </p>
        )}

        {items && items.length === 0 && (
          <div className="card p-6">
            <p className="text-sm text-ink/70">{t("hist.empty")}</p>
            <Link href="/research/new" className="btn-primary mt-4 w-fit">
              {t("dash.newResearch")}
            </Link>
          </div>
        )}

        {items && items.length > 0 && (
          <>
            <p className="text-sm text-ink/70">{fmt(t("hist.total"), { n: total })}</p>
            <table className="card w-full overflow-x-auto text-sm">
              <caption className="sr-only">{t("hist.title")}</caption>
              <thead className="border-b border-ink/10">
                <tr>
                  <th scope="col" className="px-4 py-3">
                    {t("onb.topic")}
                  </th>
                  <th scope="col" className="px-4 py-3">
                    {t("hist.purpose")}
                  </th>
                  <th scope="col" className="px-4 py-3">
                    {t("dash.status")}
                  </th>
                  <th scope="col" className="px-4 py-3">
                    {t("dash.created")}
                  </th>
                  <th scope="col" className="px-4 py-3">
                    <span className="sr-only">{t("hist.open")}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id} className="border-b border-ink/10 last:border-0">
                    <td className="px-4 py-3 font-serif font-semibold">
                      <Link href={`/research/${item.id}`} className="hover:underline">
                        {item.title || item.derived_query}
                      </Link>
                    </td>
                    <td className="px-4 py-3">{item.purpose ? PURPOSE_LABEL[item.purpose]?.[lang] ?? item.purpose : "—"}</td>
                    <td className="px-4 py-3">
                      <StatusPill status={item.status} />
                    </td>
                    <td className="px-4 py-3">{dateFmt(item.created_at)}</td>
                    <td className="px-4 py-3">
                      <Link
                        href={`/research/${item.id}`}
                        className="inline-flex min-h-[44px] items-center font-medium text-teal-hover hover:underline"
                      >
                        {t("hist.open")}
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="flex flex-wrap items-center justify-between gap-4">
              <label className="flex items-center gap-2 text-sm">
                {t("hist.pageSize")}
                <select
                  value={size}
                  onChange={(e) => changeSize(Number(e.target.value))}
                  className="min-h-[44px] rounded border border-ink/30 bg-white px-2"
                >
                  {SIZES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>
              <nav aria-label="Pagination" className="flex items-center gap-3">
                <span className="text-sm text-ink/70">
                  {fmt(t("hist.pageOf"), { page, pages })}
                </span>
                <button className="btn-secondary" disabled={page <= 1} onClick={() => load(page - 1, size)}>
                  {t("hist.prev")}
                </button>
                <button className="btn-secondary" disabled={page >= pages} onClick={() => load(page + 1, size)}>
                  {t("hist.next")}
                </button>
              </nav>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
