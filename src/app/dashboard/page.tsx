"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { ApiError, getHistory, getProfile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import { StatusPill } from "@/components/StatusPill";
import { PURPOSE_LABEL } from "@/lib/types";
import type { HistoryItem } from "@/lib/types";

function purposeLabel(purpose: string | null, lang: "en" | "ms"): string {
  if (!purpose) return "—";
  return PURPOSE_LABEL[purpose]?.[lang] ?? purpose;
}

export default function DashboardPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [error, setError] = useState(false);
  const [profileError, setProfileError] = useState(false);

  useEffect(() => {
    getProfile().catch((e) => {
      if (e instanceof ApiError && e.status === 404) setProfileError(true);
      else if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
      }
    });
    getHistory({ recent: true })
      .then((r) => setItems(r.items))
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
        } else setError(true);
      });
  }, [router]);

  return (
    <AppShell>
      {profileError && (
        <div className="card mb-6 p-4">
          <p className="text-sm">{t("res.errProfile")}</p>
          <Link href="/onboarding" className="mt-2 inline-flex text-sm font-medium text-teal-hover hover:underline">
            {t("onb.title")} &rarr;
          </Link>
        </div>
      )}
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="font-serif text-2xl font-bold">{t("dash.welcome")}</h1>
          <div className="flex flex-wrap items-center gap-3">
            <Link href="/research/new" className="btn-primary">
              {t("dash.newResearch")}
            </Link>
            <Link href="/workspace" className="btn-secondary">
              {t("nav.workspace")}
            </Link>
          </div>
        </div>
        <section aria-labelledby="recent-heading">
          <div className="mb-2 flex items-center justify-between">
            <h2 id="recent-heading" className="font-semibold">
              {t("dash.recent")}
            </h2>
            <Link href="/history" className="text-sm font-medium text-teal-hover hover:underline">
              {t("dash.viewAll")}
            </Link>
          </div>
          {items === null && !error && (
            <div role="status" aria-busy="true" className="flex flex-col gap-2">
              {Array.from({ length: 3 }, (_, i) => (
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
              <p className="text-sm text-ink/70">{t("dash.empty")}</p>
              <Link href="/research/new" className="btn-primary mt-4 w-fit">
                {t("dash.newResearch")}
              </Link>
            </div>
          )}
          {items && items.length > 0 && (
            <ul className="flex flex-col gap-2">
              {items.map((item) => (
                <li key={item.id}>
                  <Link
                    href={`/research/${item.id}`}
                    className="card flex flex-col gap-1 p-4 hover:border-teal/40"
                  >
                    <span className="font-serif text-base font-semibold text-ink">{item.title || item.derived_query}</span>
                    <span className="text-sm text-ink/70">
                      {t("hist.purpose")}: {purposeLabel(item.purpose, lang)} · {t("dash.status")}:{" "}
                      <StatusPill status={item.status} />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </AppShell>
  );
}
