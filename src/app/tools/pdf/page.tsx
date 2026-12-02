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
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";
import {
  ACCEPTED_EXTS,
  MAX_MB,
  defaultTarget,
  extForTarget,
  targetsFor,
  validateFile,
} from "./helpers";
import type { PdfTarget } from "./helpers";

const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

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

  // Guard auth: no token -> login (AppShell also redirects, this covers API 401 below).
  useEffect(() => {
    if (typeof window !== "undefined" && !window.localStorage.getItem("studex-token")) {
      router.replace("/login");
    }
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
  };

  const doUploadAndConvert = async (chosen: PdfTarget) => {
    if (!file || busy) return;
    setActionError(null);
    setDownloadError(null);
    setResults(null);
    setBusy("upload");
    setBusyMsg("Uploading file…");
    try {
      let id = fileId;
      if (!id) {
        const up = await uploadFile(file);
        id = up.file_id;
        setFileId(id);
      }
      setBusy("convert");
      setBusyMsg(`Converting to ${TARGET_LABEL[chosen]}…`);
      const r = await convertPdf(id, chosen);
      const items: ResultItem[] = r.file_ids?.length
        ? r.file_ids.map((fid, i) => ({ id: fid, name: `${stem(file.name)}-${i + 1}.${extForTarget(chosen)}` }))
        : r.file_id
          ? [{ id: r.file_id, name: `${stem(file.name)}.${extForTarget(chosen)}` }]
          : [];
      if (items.length === 0) {
        setActionError("Conversion returned no downloadable file. Please try again.");
      } else {
        setResults(items);
      }
    } catch (e) {
      handleApiError(e, "Conversion failed. Please try again.");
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
      setDownloadError("Download failed. Please try again.");
    }
  };

  const doCleanup = async () => {
    if (busy) return;
    setBusy("cleanup");
    setActionError(null);
    try {
      const res = await cleanupFiles();
      setCleanupMsg(
        res.deleted > 0
          ? `${res.deleted} file${res.deleted === 1 ? "" : "s"} deleted.`
          : "No old files to delete.",
      );
    } catch (e) {
      handleApiError(e, "Cleanup failed. Please try again.");
    } finally {
      setBusy(null);
    }
  };

  const chips = file ? targetsFor(file.name) : [];
  const fromPdf = file ? targetsFor(file.name).includes("md") : true;

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <h1 className="font-serif text-2xl font-bold">PDF Converter</h1>
        <p className="text-sm text-ink/70">
          Convert PDFs to Markdown, text, Word, HTML, or images — or turn Markdown, text, and
          Word files back into PDFs.
        </p>

        <section aria-labelledby="upload-heading" className="flex flex-col gap-2">
          <h2 id="upload-heading" className="font-semibold">
            Upload a file
          </h2>
          <div
            role="button"
            tabIndex={0}
            aria-label={`Upload a PDF, Markdown, text, or Word file (max ${MAX_MB}MB)`}
            aria-describedby="upload-hint"
            className={`card flex flex-col items-center gap-2 p-6 text-center ${
              dragOver ? "border-teal bg-teal-soft" : ""
            }`}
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
            <p className="text-sm text-ink/70">
              Drop a file here or click to browse. We detect the direction automatically.
            </p>
            <p id="upload-hint" className="text-xs text-ink/60">
              pdf, md, txt, docx · max {MAX_MB}MB
            </p>
            <input
              ref={inputRef}
              id="pdf-convert-file-input"
              type="file"
              accept={ACCEPTED_EXTS.map((e) => `.${e}`).join(",")}
              className="sr-only"
              onChange={(e) => onPick(e.target.files?.[0] ?? null)}
            />
          </div>
          {file && (
            <p className="text-sm text-ink/70" role="status">
              {file.name} ({(file.size / (1024 * 1024)).toFixed(1)} MB) ·{" "}
              {fromPdf ? "PDF → other formats" : "Document → PDF (round-trip)"}
            </p>
          )}
          {pickError && (
            <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
              {pickError}
            </p>
          )}
        </section>

        {file && (
          <section aria-labelledby="target-heading" className="flex flex-col gap-3">
            <h2 id="target-heading" className="font-semibold">
              Convert to
            </h2>
            <fieldset className="flex flex-wrap gap-2" aria-label="Target format">
              {chips.map((c) => (
                <label
                  key={c}
                  className={`flex min-h-[44px] cursor-pointer items-center gap-2 rounded border px-4 py-2 text-sm font-medium ${
                    target === c
                      ? "border-teal bg-teal-soft text-teal-hover"
                      : "border-ink/20 bg-white text-ink hover:border-teal/50"
                  }`}
                >
                  <input
                    type="radio"
                    name="convert-target"
                    value={c}
                    checked={target === c}
                    onChange={() => setTarget(c)}
                    className="sr-only"
                  />
                  <span>{TARGET_LABEL[c]}</span>
                </label>
              ))}
            </fieldset>
            <button
              onClick={() => void doUploadAndConvert(target)}
              disabled={busy !== null}
              className="btn-primary w-fit"
            >
              Convert
            </button>
          </section>
        )}

        {busy && (
          <p role="status" aria-busy="true" className="text-sm text-ink/70">
            {busyMsg}
          </p>
        )}
        {actionError && (
          <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
            {actionError}
          </p>
        )}

        {results && results.length > 0 && (
          <section aria-labelledby="result-heading" className="flex flex-col gap-2">
            <h2 id="result-heading" className="font-semibold">
              Result
            </h2>
            <ul className="card flex flex-col gap-2 p-4">
              {results.map((r) => (
                <li key={r.id} className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                  <span className="truncate font-serif text-base font-semibold text-ink">{r.name}</span>
                  <button onClick={() => void doDownload(r)} className="btn-secondary w-fit">
                    Download
                  </button>
                </li>
              ))}
            </ul>
            {results.length > 1 && (
              <p className="text-xs text-ink/60">One image per page of your PDF.</p>
            )}
          </section>
        )}
        {downloadError && (
          <p role="alert" className="text-sm text-bad">
            {downloadError}
          </p>
        )}

        <footer className="mt-2 flex items-center justify-between gap-4 border-t border-ink/10 pt-4">
          <p className="text-xs text-ink/60">
            Files you upload are available in{" "}
            <a href="/library" className="text-teal-hover underline">
              My Library
            </a>
            .
          </p>
          <div className="flex flex-col items-end gap-1">
            {cleanupMsg && (
              <p role="status" className="text-xs text-teal">
                {cleanupMsg}
              </p>
            )}
            <button
              onClick={() => {
                setCleanupMsg(null);
                void doCleanup();
              }}
              disabled={busy !== null}
              className="btn-secondary w-fit text-xs"
              aria-label="Clean old files from server"
            >
              Clean old files
            </button>
          </div>
        </footer>
      </div>
    </AppShell>
  );
}

function stem(name: string): string {
  const i = name.lastIndexOf(".");
  return i > 0 ? name.slice(0, i) : name;
}
