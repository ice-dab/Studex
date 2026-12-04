"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { fmt, useLang } from "@/i18n";
import { DeleteAction } from "@/components/m8/DeleteAction";
import { M } from "@/components/m8/copy";
import { deleteLibraryItem } from "@/lib/workspace";
import { ApiError, getFiles } from "@/lib/api";
import type { WorkspaceFile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import { PaperAiPanel } from "@/components/w14/PaperAiPanel";

const KIND_ORDER: string[] = ["pdf", "docx", "pptx", "xlsx", "txt", "image", "media"];
import { API_BASE as BASE_URL } from "@/lib/api";

function fmtSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

async function authedDownload(fileId: string, name: string) {
  const token = window.localStorage.getItem("studex-token");
  const res = await fetch(`${BASE_URL}/api/files/download/${fileId}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error(`Download failed (${res.status})`);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

export default function LibraryPage() {
  const { t, lang } = useLang();
  const router = useRouter();
  const [files, setFiles] = useState<WorkspaceFile[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    getFiles()
      .then((r) => setFiles(r.files))
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
          return;
        }
        setError(t("lib.errLoad"));
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router]);

  useEffect(load, [load]);

  const download = async (f: WorkspaceFile) => {
    try {
      await authedDownload(f.id, f.name);
    } catch {
      setError(t("lib.errDownload"));
    }
  };

  return (
    <PageShell>
      <PageHead
        eyebrow={t("v2.eyebrow.library")}
        title={t("lib.title")}
        lead={lang === "en" ? M.libLead[0] : M.libLead[1]}
        actions={
          <>
            <Link href="/tools/pdf" className="v2-btn-secondary">
              {t("lib.converter")}
            </Link>
            <Link href="/transcriber" className="v2-btn-secondary">
              {t("lib.transcriber")}
            </Link>
            <Link href="/library/synthesis" className="v2-btn">
              {t("w14.f7.title")}
            </Link>
          </>
        }
      />

      {files === null && !error && (
        /* w16 bug 6: skeleton dimensi sama dengan state final — user baru = 1
           kartu empty (v2-empty p-6, h3 + hint + 2 tombol), bukan 3 baris list. */
        <div role="status" aria-busy="true" className="v2-empty flex max-w-[720px] flex-col items-start gap-4 p-6">
          <span className="v2-skeleton block h-[26px] w-[42%]" />
          <span className="v2-skeleton block h-[22px] w-full max-w-[560px]" />
          <div className="flex flex-wrap gap-2">
            <span className="v2-skeleton block h-[44px] w-[150px]" />
            <span className="v2-skeleton block h-[44px] w-[150px]" />
          </div>
          <span className="sr-only">{t("lib.loading")}</span>
        </div>
      )}

      {error && <ErrorBlock message={error} onRetry={load} retryLabel={t("v2.retry")} />}

      {files && files.length === 0 && (
        <div className="v2-empty flex flex-col items-start gap-4 p-6">
          <p className="v2-h3">{t("lib.empty")}</p>
          <p className="max-w-[560px] text-[14px] text-[#3F3E38]">{t("lib.emptyHint")}</p>
          <div className="flex flex-wrap gap-2">
            <Link href="/search" className="v2-btn">
              {t("lib.searchLit")}
            </Link>
            <Link href="/tools/pdf" className="v2-btn-secondary">
              {t("lib.uploadConv")}
            </Link>
          </div>
        </div>
      )}

      {files && files.length > 0 && (
        <div className="flex flex-col gap-8">
          {KIND_ORDER.filter((k) => files.some((f) => f.kind === k)).map((kind) => (
            <section key={kind} aria-labelledby={`kind-${kind}`}>
              <h2 id={`kind-${kind}`} className="v2-eyebrow mb-3">
                {fmt(t("lib.kindFiles"), { kind: kind.toUpperCase() })}
              </h2>
              <ul className="v2-card v2-rows overflow-hidden">
                {files
                  .filter((f) => f.kind === kind)
                  .map((f) => (
                    <li
                      key={f.id}
                      className="flex flex-col gap-3 px-5 py-4 min-[600px]:flex-row min-[600px]:items-center min-[600px]:justify-between"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-serif text-[20px] leading-tight text-[#1A1A18]">{f.name}</p>
                        <p className="v2-meta mt-1">
                          {/* M8b R3 B5: hasil konversi = file BARU (source generated); file asli tetap. */}
                          {f.source === "generated" && (
                            <span className="mr-2 rounded-[var(--radius-sm)] border border-[var(--accent)] px-1.5 py-0.5 text-[12px] font-medium text-[var(--accent)]" data-testid="converted-badge">
                              {lang === "en" ? M.converted[0] : M.converted[1]}
                            </span>
                          )}
                          {t(`lib.src.${f.source}`)} · {fmtSize(f.size_bytes)} · {fmtDate(f.created_at)}
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        {f.source === "search_saved" && <PaperAiPanel fileId={f.id} />}
                        <button onClick={() => void download(f)} className="v2-btn-secondary">
                          {t("lib.download")}
                        </button>
                        {f.kind === "pdf" && (
                          <Link href="/workspace" className="v2-btn-secondary">
                            {t("lib.openWs")}
                          </Link>
                        )}
                        <DeleteAction
                          lang={lang} label={`${lang === "en" ? M.delete[0] : M.delete[1]}: ${f.name}`} title={M.delItemT} body={M.delItemB}
                          run={() => deleteLibraryItem(f.id)} onDone={load}
                          onAuthError={(e) => { if (e instanceof ApiError && e.status === 401) { clearSession(); router.replace("/login"); return true; } return false; }}
                        />
                        {f.kind === "media" && (
                          <Link href={`/transcriber?file=${f.id}`} className="v2-btn-secondary">
                            {t("lib.transcribe")}
                          </Link>
                        )}
                      </div>
                    </li>
                  ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </PageShell>
  );
}
