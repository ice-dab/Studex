"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { ApiError, getFiles, getSttJob, transcribeMedia, summarizeTranscript, exportTranscript } from "@/lib/api";
import type { SttJobResponse, WorkspaceFile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { useT } from "@/i18n/w12b";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";
import { MAX_MB, acceptAttr, loadFiletypes, latestFiletypes } from "@/lib/accepted";
import { TargetDialog } from "@/components/m8/TargetDialog";

// M3: hapus MEDIA_EXTS lokal — kategori audio|video dari GET /api/filetypes.
const MAX_MINUTES = 10; // ponytail: statis; BE belum mengekspos batas durasi di 202
const POLL_MS = 2000;

interface Segment {
  start: number;
  end: number;
  text: string;
  speaker: string;
}

function mmss(s: number): string {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

function jobErrorText(j: SttJobResponse, x: (k: string) => string): string {
  if (j.error === "not configured") return x("tr.errNotConfigured");
  if (j.error === "too long") return x("tr.errTooLong");
  return x("tr.errTranscribe");
}

export default function TranscriberPage() {
  return (
    <Suspense fallback={null}>
      <TranscriberPageInner />
    </Suspense>
  );
}

function TranscriberPageInner() {
  const router = useRouter();
  const { t: x } = useT();
  const searchParams = useSearchParams();
  const startedRef = useRef(false);
  const [mediaFiles, setMediaFiles] = useState<WorkspaceFile[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [job, setJob] = useState<SttJobResponse | null>(null);
  const [transcriptId, setTranscriptId] = useState<string | null>(null);
  const [segments, setSegments] = useState<Segment[] | null>(null);
  const [copied, setCopied] = useState(false);
  const [summary, setSummary] = useState<string | null>(null);
  const [keyQuotes, setKeyQuotes] = useState<string[] | null>(null);
  const [aiBusy, setAiBusy] = useState(false);
  const [aiError, setAiError] = useState<string | null>(null);
  const [mediaExts, setMediaExts] = useState<string[]>([]);
  const [exportError, setExportError] = useState<string | null>(null);
  // M8: file menunggu pilihan format di pop-up; format terpilih jadi tombol utama saat ekspor
  const [pending, setPending] = useState<File | null>(null);
  const [chosenFmt, setChosenFmt] = useState<"docx" | "txt">("txt");
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const startPolling = useCallback(
    (jobId: string) => {
      stopPolling();
      pollRef.current = setInterval(async () => {
        try {
          const j = await getSttJob(jobId);
          setJob(j);
          if (j.status === "done") {
            stopPolling();
            setTranscriptId(j.transcript_id);
            setSegments(j.segments ?? null);
          } else if (j.status === "failed") {
            stopPolling();
            setUploadError(jobErrorText(j, x));
          }
        } catch {
          // transient network error: keep polling until done/failed
        }
      }, POLL_MS);
    },
    [stopPolling, x],
  );

  // stop polling on unmount/navigation — never leak an interval across pages
  useEffect(() => stopPolling, [stopPolling]);

  useEffect(() => {
    getFiles()
      .then((r) => setMediaFiles(r.files.filter((f) => f.kind === "media")))
      .catch(() => {});
    // M3: allow-list audio|video dari BE (fallback offline di accepted.ts)
    loadFiletypes()
      .then((b) => setMediaExts([...b.audio, ...b.video]))
      .catch(() => {});
  }, []);

  const resetResult = () => {
    stopPolling();
    setJob(null);
    setSegments(null);
    setTranscriptId(null);
    setSummary(null);
    setKeyQuotes(null);
    setCopied(false);
    setUploadError(null);
    setAiError(null);
    setExportError(null);
  };

  const doTranscribe = useCallback(
    async (f: File | null, fid?: string) => {
      resetResult();
      try {
        const r = fid
          ? await transcribeMedia(undefined, fid)
          : f
            ? await transcribeMedia(f)
            : null;
        if (!r) return;
        setJob({
          job_id: r.job_id,
          status: "queued",
          progress: 0,
          eta_seconds: null,
          transcript_id: null,
          segments: null,
          error: null,
        });
        startPolling(r.job_id);
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
          return;
        }
        if (e instanceof ApiError && e.status === 413) {
          setUploadError(x("tr.errTooBig"));
          return;
        }
        if (e instanceof ApiError && e.status === 503) {
          setUploadError(x("tr.errNotConfigured"));
          return;
        }
        setUploadError(e instanceof ApiError && e.status >= 500 ? x("tr.unavail") : e instanceof Error ? e.message : x("tr.errTranscribe"));
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [router, startPolling],
  );

  // M8b R3 B6: /transcriber?file=<id> (tombol "Transcribe" di My Library) kini
  // benar-benar memulai job — sebelumnya parameter diabaikan sehingga tombol
  // "transcribe dua kali" tampak mati. startedRef: sekali per mount.
  const fileParam = searchParams.get("file");
  useEffect(() => {
    if (fileParam && !startedRef.current) {
      startedRef.current = true;
      void doTranscribe(null, fileParam);
    }
  }, [fileParam, doTranscribe]);

  const onPick = (f: File | null) => {
    if (!f) return;
    const ext = f.name.split(".").pop()?.toLowerCase() ?? "";
    const allowed = mediaExts.length ? mediaExts : latestFiletypes().audio.concat(latestFiletypes().video);
    if (!allowed.includes(ext)) {
      setUploadError(`Unsupported file type .${ext}. Allowed: ${allowed.join(", ")}.`);
      setFile(null);
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setUploadError(`File exceeds ${MAX_MB}MB limit.`);
      setFile(null);
      return;
    }
    setUploadError(null);
    setPending(f);
  };

  const copyTranscript = async () => {
    if (!segments) return;
    const text = segments.map((s) => `[${mmss(s.start)}] ${s.speaker}: ${s.text}`).join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // clipboard blocked (permissions) — non-fatal, ignore
    }
  };

  const doSummarize = async () => {
    if (!transcriptId) return;
    setAiBusy(true);
    setAiError(null);
    try {
      const r = await summarizeTranscript(transcriptId, ["executive_summary", "key_quotes"]);
      setSummary(r.summary);
      setKeyQuotes(r.key_quotes);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setAiError(e instanceof ApiError && e.status >= 500 ? x("tr.unavail") : x("tr.errSummarize"));
    } finally {
      setAiBusy(false);
    }
  };

  const doExport = async (format: "docx" | "txt") => {
    if (!transcriptId) return;
    setExportError(null);
    try {
      await exportTranscript(transcriptId, format);
      router.push("/library");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setExportError(e instanceof Error ? e.message : x("tr.errExport"));
    }
  };

  const openPicker = () => document.getElementById("media-file-input")?.click();

  // M8b R3 B6: reset penuh + langsung buka pemilih file — transcribe ulang
  // tanpa reload halaman.
  const startAnother = () => {
    resetResult();
    setFile(null);
    setPending(null);
    openPicker();
  };

  return (
    <PageShell>
      <PageHead eyebrow={x("eyebrow.transcriber")} title={x("tr.title")} lead={x("tr.lead")} />

      <section aria-labelledby="upload-heading" className="flex flex-col gap-3">
        <h2 id="upload-heading" className="v2-h3">{x("tr.upload")}</h2>
        <div
          role="button"
          tabIndex={0}
          aria-label={x("tr.drop")}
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
              openPicker();
            }
          }}
          onClick={openPicker}
        >
          {/* QA-020: input keluar dari div role=button (nested-interactive). */}
          <p className="text-[16px] text-[var(--ink-2)]">{x("tr.drop")}</p>
          <p id="upload-hint" className="v2-meta">{x("tr.hint")}</p>
          <p className="v2-meta">{x("tr.hintDuration", { n: MAX_MINUTES })}</p>
        </div>
        <input
          id="media-file-input"
          type="file"
          aria-label={x("tr.drop")}
          accept={acceptAttr(mediaExts.length ? mediaExts : latestFiletypes().audio.concat(latestFiletypes().video))}
          className="sr-only"
          onChange={(e) => onPick(e.target.files?.[0] ?? null)}
        />
        {file && (
          <p className="v2-meta" role="status">
            {file.name} ({(file.size / (1024 * 1024)).toFixed(1)} MB)
          </p>
        )}
        {uploadError && <ErrorBlock message={uploadError} />}
        {job && (job.status === "queued" || job.status === "processing") && (
          <div role="status" aria-busy="true" className="v2-card flex flex-col gap-3 p-5">
            <div className="flex items-center justify-between gap-3">
              <p className="v2-body">{job.status === "queued" ? x("tr.queued") : x("tr.busy")}</p>
              <p className="v2-meta">{job.progress}%{job.eta_seconds != null ? ` · ${x("tr.eta", { n: Math.ceil(job.eta_seconds / 60) })}` : ""}</p>
            </div>
            <div
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={job.progress}
              aria-label={x("tr.ariaProgress")}
              className="h-2 w-full overflow-hidden rounded-full bg-[var(--paper-panel)]"
            >
              <div className="h-full rounded-full bg-[var(--green)] transition-[width] duration-500" style={{ width: `${job.progress}%` }} />
            </div>
            <span className="v2-skeleton block h-[11px] w-[90%]" />
            <span className="v2-skeleton block h-[11px] w-[70%]" />
          </div>
        )}
        {mediaFiles.length > 0 && (
          <details className="v2-card p-4">
            <summary className="v2-link flex min-h-[44px] cursor-pointer items-center">
              {x("tr.lib", { n: mediaFiles.length })}
            </summary>
            <ul className="v2-rows mt-2 flex flex-col">
              {mediaFiles.map((f) => (
                <li key={f.id} className="flex items-center justify-between gap-3 py-2">
                  <span className="min-w-0 truncate text-[16px]">{f.name}</span>
                  <Link href={`/transcriber?file=${f.id}`} className="v2-btn-secondary shrink-0">
                    {x("tr.go")}
                  </Link>
                </li>
              ))}
            </ul>
          </details>
        )}
      </section>

      {pending && (
        <TargetDialog
          open kind="transcribe" fileName={pending.name}
          onCancel={() => setPending(null)}
          onPick={(ext) => { const f = pending; setChosenFmt(ext === "docx" ? "docx" : "txt"); setPending(null); setFile(f); void doTranscribe(f); }}
        />
      )}

      {!segments && !job && !uploadError && (
        <div className="v2-empty p-6">
          <p className="v2-body">{x("tr.emptyT")}</p>
        </div>
      )}

      {segments && (
        <>
          <section aria-labelledby="transcript-heading" className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 id="transcript-heading" className="v2-h3">{x("tr.transcript")}</h2>
              <button onClick={() => void copyTranscript()} className="v2-btn-secondary">
                {copied ? x("tr.copied") : x("tr.copy")}
              </button>
            </div>
            <ol className="v2-card v2-rows overflow-hidden">
              {segments.map((seg, i) => (
                <li key={i} className="flex flex-col gap-1.5 px-5 py-4" style={seg.speaker === "Interviewer" ? { background: "var(--ok-bg)" } : undefined}>
                  <p className="v2-meta">
                    {seg.speaker} · [{mmss(seg.start)}–{mmss(seg.end)}]
                  </p>
                  <p className="v2-body !text-[var(--ink)]">{seg.text}</p>
                </li>
              ))}
            </ol>
          </section>

          <section aria-labelledby="insights-heading" className="flex flex-col gap-3">
            <h2 id="insights-heading" className="v2-h3">{x("tr.insights")}</h2>
            <button onClick={() => void doSummarize()} disabled={aiBusy} className="v2-btn w-fit">
              {aiBusy ? x("tr.summarizing") : x("tr.summarize")}
            </button>
            {aiBusy && (
              <div role="status" aria-busy="true" className="v2-card flex flex-col gap-3 p-5">
                <span className="v2-skeleton block h-[11px] w-[90%]" />
                <span className="v2-skeleton block h-[11px] w-[60%]" />
              </div>
            )}
            {aiError && <ErrorBlock message={aiError} />}
            {summary && (
              <div className="v2-card p-5">
                <h3 className="v2-eyebrow">{x("tr.exec")}</h3>
                <p className="v2-body mt-2 !text-[var(--ink)]">{summary}</p>
              </div>
            )}
            {keyQuotes && keyQuotes.length > 0 && (
              <div className="v2-card p-5">
                <h3 className="v2-eyebrow">{x("tr.quotes")}</h3>
                <ul className="v2-body mt-2 flex list-disc flex-col gap-1.5 pl-5 !text-[var(--ink)]">
                  {keyQuotes.map((q, i) => (
                    <li key={i}>{q}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <section aria-labelledby="export-heading" className="flex flex-col gap-3">
            <h2 id="export-heading" className="v2-h3">{x("tr.export")}</h2>
            {exportError && <ErrorBlock message={exportError} />}
            <p className="v2-body max-w-[560px]">{x("tr.exportHint")}</p>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => void doExport("docx")} className={chosenFmt === "docx" ? "v2-btn" : "v2-btn-secondary"}>
                Export .docx
              </button>
              <button onClick={() => void doExport("txt")} className={chosenFmt === "txt" ? "v2-btn" : "v2-btn-secondary"}>
                Export .txt
              </button>
              {/* M8b R3 B6: tombol transcribe bisa ditekan lagi setelah transkrip selesai —
                  state di-reset penuh (job/segments/transcriptId/error), dropzone aktif lagi. */}
              <button onClick={startAnother} data-testid="transcribe-again" className="v2-btn-secondary">
                {x("tr.again")}
              </button>
            </div>
          </section>
        </>
      )}
    </PageShell>
  );
}
