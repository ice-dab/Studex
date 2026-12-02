"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, getHistory } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell, SkeletonRows } from "@/components/v2/PageShell";
import { StatusPill } from "@/components/StatusPill";
import { PURPOSE_LABEL } from "@/lib/types";
import type { HistoryItem } from "@/lib/types";

const SIZES = [25, 50, 100] as const;
const TH = "v2-eyebrow px-4 py-3 text-left font-normal";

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
    <PageShell>
      <PageHead
        eyebrow={t("v2.eyebrow.history")}
        title={t("hist.title")}
        lead={items && items.length > 0 ? fmt(t("hist.total"), { n: total }) : undefined}
      />

      {items === null && !error && <SkeletonRows n={5} label={t("common.loading")} />}

      {error && <ErrorBlock message={t("err.generic")} onRetry={() => load(page, size)} retryLabel={t("v2.retry")} />}

      {items && items.length === 0 && (
        <div className="v2-empty flex flex-col items-start gap-4 p-6">
          <p className="text-[14px] text-[#3F3E38]">{t("hist.empty")}</p>
          <Link href="/research/new" className="v2-btn">
            {t("dash.newResearch")}
          </Link>
        </div>
      )}

      {items && items.length > 0 && (
        <>
          <div className="v2-card overflow-x-auto">
            <table className="w-full min-w-[640px] text-[14px]">
              <caption className="sr-only">{t("hist.title")}</caption>
              <thead className="border-b border-[#E6E4DA]">
                <tr>
                  <th scope="col" className={TH}>{t("onb.topic")}</th>
                  <th scope="col" className={TH}>{t("hist.purpose")}</th>
                  <th scope="col" className={TH}>{t("dash.status")}</th>
                  <th scope="col" className={TH}>{t("dash.created")}</th>
                  <th scope="col" className={TH}>
                    <span className="sr-only">{t("hist.open")}</span>
                  </th>
                </tr>
              </thead>
              <tbody className="v2-rows">
                {items.map((item) => (
                  <tr key={item.id} className="border-t border-[#E6E4DA] transition-colors duration-[120ms] hover:bg-[#F6F5F0]">
                    <td className="max-w-[360px] px-4 py-3 font-serif text-[18px] leading-tight">
                      <Link href={`/research/${item.id}`} className="v2-focus text-[#1A1A18] hover:underline">
                        {item.title || item.derived_query}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-[#3F3E38]">
                      {item.purpose ? PURPOSE_LABEL[item.purpose]?.[lang] ?? item.purpose : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <StatusPill status={item.status} />
                    </td>
                    <td className="v2-meta px-4 py-3">{dateFmt(item.created_at)}</td>
                    <td className="px-4 py-3">
                      <Link href={`/research/${item.id}`} className="v2-link inline-flex min-h-[44px] items-center">
                        {t("hist.open")}
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4">
            <label className="v2-label !flex-row items-center gap-3">
              {t("hist.pageSize")}
              <select
                value={size}
                onChange={(e) => changeSize(Number(e.target.value))}
                className="v2-input !w-auto"
              >
                {SIZES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
            <nav aria-label="Pagination" className="flex flex-wrap items-center gap-3">
              <span className="v2-meta">{fmt(t("hist.pageOf"), { page, pages })}</span>
              <button className="v2-btn-secondary" disabled={page <= 1} onClick={() => load(page - 1, size)}>
                {t("hist.prev")}
              </button>
              <button className="v2-btn-secondary" disabled={page >= pages} onClick={() => load(page + 1, size)}>
                {t("hist.next")}
              </button>
            </nav>
          </div>
        </>
      )}
    </PageShell>
  );
}
