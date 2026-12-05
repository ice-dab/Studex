"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  cleanupFiles,
  convertPdf,
  uploadFile,
  fileDownloadUrl,
} from "@/lib/api";
import { API_BASE as BASE_URL } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { useT } from "@/i18n/w12b";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import {
  ACCEPTED_EXTS,
  MAX_MB,
  defaultTarget,
  extForTarget,
  targetsFor,
  validateFile,
} from "./helpers";
import type { PdfTarget } from "./helpers";
import { acceptAttr, loadFiletypes } from "@/lib/accepted";
import { TargetDialog } from "@/components/m8/TargetDialog";

const TARGET_LABEL: Record<PdfTarget, string> = {
  md: "Markdown (.md)",
  txt: "Plain text (.txt)",
  docx: "Word (.docx)",
  html: "HTML (.html)",
  images: "Images (PNG per page)",
  pdf: "PDF (.pdf)",
};

interface ResultItem {
  id: string;
  name: string;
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

export default function PdfConverterPage() {
  const router = useRouter();
  const { t: x } = useT();
  const [file, setFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [pickError, setPickError] = useState<string | null>(null);
  const [target, setTarget] = useState<PdfTarget>("md");
  const [fileId, setFileId] = useState<string | null>(null);
  const [busy, setBusy] = useState<"upload" | "convert" | "cleanup" | null>(null);
  const [busyMsg, setBusyMsg] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const [cleanupMsg, setCleanupMsg] = useState<string | null>(null);
  const [results, setResults] = useState<ResultItem[] | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  // M3: allow-list converter dari GET /api/filetypes
  const [converterExts, setConverterExts] = useState<string[]>([]);
  // M8: pop-up pilihan target muncul segera setelah file valid dipilih
  const [pickOpen, setPickOpen] = useState(false);

  // Guard auth: no token -> login (AppChrome also redirects; this covers API 401 below).
  useEffect(() => {
    if (typeof window !== "undefined" && !window.localStorage.getItem("studex-token")) {
      router.replace("/login");
    }
    loadFiletypes()
      .then((b) => setConverterExts(b.converter))
      .catch(() => {});
  }, [router]);

  const handleApiError = useCallback(
    (e: unknown, fallback: string) => {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setActionError(e instanceof Error ? e.message : fallback);
    },
    [router],
  );

  const onPick = (f: File | null) => {
    if (!f) return;
    const err = validateFile(f.name, f.size);
    if (err) {
      setPickError(err.message);
      setFile(null);
      setFileId(null);
      setResults(null);
      return;
    }
    setPickError(null);
    setActionError(null);
    setDownloadError(null);
    setResults(null);
    setFile(f);
    setTarget(defaultTarget(f.name));
    setFileId(null);
    setPickOpen(true);
  };

  const doUploadAndConvert = async (chosen: PdfTarget) => {
    if (!file || busy) return;
    setActionError(null);
    setDownloadError(null);
    setResults(null);
    setBusy("upload");
    setBusyMsg(x("pdf.uploading"));
    try {
      let id = fileId;
      if (!id) {
        const up = await uploadFile(file);
        id = up.file_id;
        setFileId(id);
      }
      setBusy("convert");
      setBusyMsg(x("pdf.converting", { t: TARGET_LABEL[chosen] }));
      const r = await convertPdf(id, chosen);
      const items: ResultItem[] = r.file_ids?.length
        ? r.file_ids.map((fid, i) => ({ id: fid, name: `${stem(file.name)}-${i + 1}.${extForTarget(chosen)}` }))
        : r.file_id
          ? [{ id: r.file_id, name: `${stem(file.name)}.${extForTarget(chosen)}` }]
          : [];
      if (items.length === 0) {
        setActionError(x("pdf.errNone"));
      } else {
        setResults(items);
      }
    } catch (e) {
      handleApiError(e, x("pdf.errConvert"));
    } finally {
      setBusy(null);
      setBusyMsg("");
    }
  };

  const doDownload = async (item: ResultItem) => {
    setDownloadError(null);
    try {
      await authedDownload(item.id, item.name);
    } catch {
      setDownloadError(x("pdf.errDownload"));
    }
  };

  const doCleanup = async () => {
    if (busy) return;
    setBusy("cleanup");
    setActionError(null);
    try {
      const res = await cleanupFiles();
      setCleanupMsg(
        res.deleted > 0 ? x("pdf.deleted", { n: res.deleted }) : x("pdf.noneDeleted"),
      );
    } catch (e) {
      handleApiError(e, x("pdf.cleanupErr"));
    } finally {
      setBusy(null);
    }
  };

  const fromPdf = file ? targetsFor(file.name).includes("md") : true;

  return (
    <PageShell>
      <PageHead eyebrow={x("eyebrow.pdf")} title={x("pdf.title")} lead={x("pdf.lead")} />

      <section aria-labelledby="upload-heading" className="flex flex-col gap-3">
        <h2 id="upload-heading" className="v2-h3">{x("pdf.upload")}</h2>
        <div
          role="button"
          tabIndex={0}
          aria-label={x("pdf.drop")}
          aria-describedby="upload-hint"
          className="v2-dropzone"
          data-drag={dragOver}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            onPick(e.dataTransfer.files?.[0] ?? null);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              inputRef.current?.click();
            }
          }}
          onClick={() => inputRef.current?.click()}
        >
          <p className="text-[16px] text-[var(--ink-2)]">{x("pdf.drop")}</p>
          <p id="upload-hint" className="v2-meta">{x("pdf.hint", { n: MAX_MB })}</p>
        </div>
        {/* QA-020: input keluar dari div role=button (nested-interactive). */}
        <input
          ref={inputRef}
          id="pdf-convert-file-input"
          type="file"
          aria-label={x("pdf.drop")}
          accept={acceptAttr(converterExts.length ? converterExts : ACCEPTED_EXTS)}
          className="sr-only"
          onChange={(e) => onPick(e.target.files?.[0] ?? null)}
        />
        {file && (
          <p className="v2-meta" role="status">
            {file.name} ({(file.size / (1024 * 1024)).toFixed(1)} MB) · {fromPdf ? x("pdf.dirPdf") : x("pdf.dirDoc")}
          </p>
        )}
        {pickError && <ErrorBlock message={pickError} />}
      </section>

      {file && (
        <section aria-labelledby="target-heading" className="flex flex-col gap-3">
          <h2 id="target-heading" className="v2-h3">{x("pdf.convertTo")}</h2>
          <button onClick={() => setPickOpen(true)} disabled={busy !== null} className="v2-btn w-fit">
            {x("pdf.convert")}
          </button>
        </section>
      )}
      {file && (
        <TargetDialog
          open={pickOpen} kind="convert" fileName={file.name}
          onCancel={() => setPickOpen(false)}
          onPick={(ext) => { const c = ext as PdfTarget; setTarget(c); setPickOpen(false); void doUploadAndConvert(c); }}
        />
      )}

      {busy && busy !== "cleanup" && (
        <div role="status" aria-busy="true" className="v2-card flex flex-col gap-3 p-5">
          <span className="v2-skeleton block h-[22px] w-[50%]" />
          <span className="v2-skeleton block h-[11px] w-[80%]" />
          <p className="v2-body">{busyMsg}</p>
        </div>
      )}
      {actionError && <ErrorBlock message={actionError} />}

      {!results && !busy && !actionError && (
        <div className="v2-empty p-6">
          <p className="v2-body">{x("pdf.noResult")}</p>
        </div>
      )}

      {results && results.length > 0 && (
        <section aria-labelledby="result-heading" className="flex flex-col gap-3">
          <h2 id="result-heading" className="v2-h3">{x("pdf.result")}</h2>
          <ul className="v2-card v2-rows overflow-hidden">
            {results.map((r) => (
              <li key={r.id} className="flex flex-col gap-2 px-5 py-4 min-[600px]:flex-row min-[600px]:items-center min-[600px]:justify-between" data-testid="convert-result">
                <div className="min-w-0">
                  <p className="truncate font-[family-name:var(--font-serif-v2)] text-[18px]">{r.name}</p>
                  {/* M8b R3 B5: hasil konversi = file BARU (nama + target); file asli tidak berubah. */}
                  <span className="mt-1 inline-block rounded-[var(--radius-sm)] border border-[var(--accent)] px-1.5 py-0.5 text-[12px] font-medium text-[var(--accent)]" data-testid="converted-badge">
                    {x("pdf.converted")}
                  </span>
                </div>
                <button onClick={() => void doDownload(r)} className="v2-btn-secondary w-fit">
                  {x("pdf.download")}
                </button>
              </li>
            ))}
          </ul>
          {results.length > 1 && <p className="v2-meta">{x("pdf.perPage")}</p>}
        </section>
      )}
      {downloadError && <ErrorBlock message={downloadError} />}

      <footer className="flex flex-wrap items-center justify-between gap-4 border-t border-[var(--line)] pt-5">
        <p className="v2-meta">
          {x("pdf.footer")}{" "}
          <a href="/library" className="v2-link v2-link-hit">
            {x("pdf.library")}
          </a>
          .
        </p>
        <div className="flex flex-col items-end gap-1">
          {cleanupMsg && (
            <p role="status" className="v2-meta" style={{ color: "var(--ok-fg)" }}>
              {cleanupMsg}
            </p>
          )}
          <button
            onClick={() => {
              setCleanupMsg(null);
              void doCleanup();
            }}
            disabled={busy !== null}
            className="v2-btn-secondary w-fit"
            aria-label={x("pdf.cleanAria")}
          >
            {x("pdf.clean")}
          </button>
        </div>
      </footer>
    </PageShell>
  );
}

function stem(name: string): string {
  const i = name.lastIndexOf(".");
  return i > 0 ? name.slice(0, i) : name;
}
