"use client";
// W14 F5 — per-paper AI panel on /library: POST /api/library/papers/{file_id}/ai,
// inline expand di kartu file paper (source=search_saved). Tampilkan mode badge,
// cached flag, skeleton loading, inline error, refresh. RUN_ID=3a54f0c2-e66d-4a65-a4a2-9de45c846b3b

import { useState } from "react";
import { ApiError } from "@/lib/api";
import { postPaperAi } from "@/lib/research-ai";
import type { PaperAiResponse } from "@/lib/research-ai";
import { useLang } from "@/i18n";
import { clearSession } from "@/lib/auth";

export function PaperAiPanel({ fileId }: { fileId: string }) {
  const { t } = useLang();
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<PaperAiResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (refresh = false) => {
    setLoading(true);
    setError(null);
    try {
      const r = await postPaperAi(fileId, { refresh });
      setData(r);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
        return;
      }
      setError(t("w14.f5.err"));
    } finally {
      setLoading(false);
    }
  };

  const toggle = () => {
    if (!open && !data && !loading) void run();
    setOpen((v) => !v);
  };

  const S = data?.summary;
  const sect = (k: "objective" | "method" | "findings" | "limitations") =>
    S ? S[k] : "";

  return (
    <div className="w-full">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={toggle}
          aria-expanded={open}
          aria-controls={`w14-ai-${fileId}`}
          className="v2-btn-secondary"
        >
          {t("w14.f5.button")}
        </button>
        {data && open && (
          <span className="v2-badge v2-badge-idle">{data.mode}</span>
        )}
      </div>

      {open && (
        <div id={`w14-ai-${fileId}`} className="mt-3">
          {loading && (
            <div role="status" aria-busy="true" className="v2-card v2-rows overflow-hidden">
              {Array.from({ length: 3 }, (_, i) => (
                <div key={i} className="flex flex-col gap-2 px-5 py-4">
                  <span className="v2-skeleton block h-[11px] w-[30%]" />
                  <span className="v2-skeleton block h-[16px] w-[80%]" />
                </div>
              ))}
              <span className="sr-only">{t("w14.f5.loading")}</span>
            </div>
          )}

          {error && (
            <div role="alert" className="v2-error px-5 py-4">
              <p className="text-[14px]">{error}</p>
              <button type="button" onClick={() => void run()} className="v2-btn-secondary mt-3">
                {t("v2.retry")}
              </button>
            </div>
          )}

          {data && !loading && (
            <div className="v2-card v2-rows overflow-hidden">
              <div className="flex flex-wrap items-baseline justify-between gap-2 px-5 py-4">
                <div className="min-w-0">
                  <p className="v2-eyebrow">{t("w14.f5.eyebrow")}</p>
                  <p className="font-serif text-[20px] leading-tight text-[#1A1A18]">{data.title}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="v2-badge v2-badge-idle">{data.mode}</span>
                  {data.cached && (
                    <span className="v2-meta">{t("w14.f5.cached")}</span>
                  )}
                  <button
                    type="button"
                    onClick={() => void run(true)}
                    className="v2-btn-secondary"
                    disabled={loading}
                  >
                    {t("w14.f5.refresh")}
                  </button>
                </div>
              </div>

              <div className="grid gap-4 px-5 py-4 min-[700px]:grid-cols-2">
                {(["objective", "method", "findings", "limitations"] as const).map((k) => (
                  <div key={k}>
                    <p className="v2-eyebrow mb-1">{t(`w14.f5.${k}`)}</p>
                    <p className="text-[14px] leading-[1.5] text-[#3F3E38]">{sect(k)}</p>
                  </div>
                ))}
              </div>

              <div className="px-5 py-4">
                <div className="flex flex-wrap items-baseline gap-2">
                  <p className="v2-eyebrow">{t("w14.f5.relevance")}</p>
                  <p className="v2-meta">
                    {data.relevance.score}/100
                  </p>
                </div>
                <div className="mt-2 h-[6px] w-full max-w-[420px] overflow-hidden rounded-[3px] border border-[#DCDAD0] bg-[#FFFFFF]">
                  <div
                    className="h-full bg-[#0E6F59]"
                    style={{ width: `${Math.max(0, Math.min(100, data.relevance.score))}%` }}
                  />
                </div>
                <p className="mt-2 text-[14px] leading-[1.5] text-[#3F3E38]">{data.relevance.reason}</p>
              </div>

              {data.key_data.length > 0 && (
                <div className="px-5 py-4">
                  <p className="v2-eyebrow mb-2">{t("w14.f5.keyData")}</p>
                  <ul className="flex flex-wrap gap-2">
                    {data.key_data.map((d, i) => (
                      <li
                        key={i}
                        className="rounded-[99px] border border-[#CFCDC2] bg-[#F0EFE8] px-3 py-1 font-mono text-[12px] text-[#4A4940]"
                      >
                        <span className="uppercase tracking-[.06em]">{d.type}</span> · {d.value}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="px-5 py-4">
                <p className="v2-meta">{data.disclaimer}</p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

