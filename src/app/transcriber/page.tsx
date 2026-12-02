"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ApiError, getFiles, transcribeMedia, summarizeTranscript, exportTranscript } from "@/lib/api";
import type { WorkspaceFile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";

const MEDIA_EXTS = ["mp3", "wav", "m4a", "mp4"];
const MAX_MB = 25;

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

function speakerClass(speaker: string): string {
  if (speaker === "Interviewer") return "border-teal/30 bg-teal-soft";
  if (speaker === "Respondent") return "border-ink/20 bg-ink/5";
  return "border-ink/10";
}

export default function TranscriberPage() {
  const router = useRouter();
  const [mediaFiles, setMediaFiles] = useState<WorkspaceFile[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [transcriptId, setTranscriptId] = useState<string | null>(null);
  const [segments, setSegments] = useState<Segment[] | null>(null);
  const [summary, setSummary] = useState<string | null>(null);
  const [keyQuotes, setKeyQuotes] = useState<string[] | null>(null);
  const [aiBusy, setAiBusy] = useState(false);
  const [aiError, setAiError] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  useEffect(() => {
    getFiles()
      .then((r) => setMediaFiles(r.files.filter((f) => f.kind === "media")))
      .catch(() => {});
  }, []);

  const doTranscribe = useCallback(
    async (f: File) => {
      setBusy(true);
      setUploadError(null);
      setSegments(null);
      setTranscriptId(null);
      setSummary(null);
      setKeyQuotes(null);
      try {
        const r = await transcribeMedia(f);
        setTranscriptId(r.transcript_id);
        setSegments(r.segments);
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) {
          clearSession();
          router.replace("/login");
          return;
        }
        setUploadError(e instanceof Error ? e.message : "Transcription failed. Please try again.");
      } finally {
        setBusy(false);
      }
    },
    [router],
  );

  const onPick = (f: File | null) => {
    if (!f) return;
    const ext = f.name.split(".").pop()?.toLowerCase() ?? "";
    if (!MEDIA_EXTS.includes(ext)) {
      setUploadError(`Unsupported file type .${ext}. Allowed: ${MEDIA_EXTS.join(", ")}.`);
      setFile(null);
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setUploadError(`File exceeds ${MAX_MB}MB limit.`);
      setFile(null);
      return;
    }
    setFile(f);
    void doTranscribe(f);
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
      setAiError(e instanceof ApiError ? e.message : "Summarization failed. Please try again.");
    } finally {
      setAiBusy(false);
    }
  };

  const doExport = async (format: "docx" | "txt") => {
    if (!transcriptId) return;
    setExportError(null);
    try {
      const r = await exportTranscript(transcriptId, format);
      router.push(`/studio?file=${r.file_id}`);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      setExportError(e instanceof Error ? e.message : "Export failed. Please try again.");
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <h1 className="font-serif text-2xl font-bold">Media Transcriber</h1>

        <section aria-labelledby="upload-heading" className="flex flex-col gap-2">
          <h2 id="upload-heading" className="font-semibold">
            Upload a recording
          </h2>
          <div
            role="button"
            tabIndex={0}
            aria-label="Upload audio or video file (mp3, wav, m4a, mp4, max 25MB)"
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
                document.getElementById("media-file-input")?.click();
              }
            }}
            onClick={() => document.getElementById("media-file-input")?.click()}
          >
            <p className="text-sm text-ink/70">
              Drop an interview file here or click to browse.
            </p>
            <p id="upload-hint" className="text-xs text-ink/60">
              mp3, wav, m4a, mp4 · max 25MB
            </p>
            <input
              id="media-file-input"
              type="file"
              accept=".mp3,.wav,.m4a,.mp4"
              className="sr-only"
              onChange={(e) => onPick(e.target.files?.[0] ?? null)}
            />
          </div>
          {file && (
            <p className="text-sm text-ink/70" role="status">
              {file.name} ({(file.size / (1024 * 1024)).toFixed(1)} MB)
            </p>
          )}
          {uploadError && (
            <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
              {uploadError}
            </p>
          )}
          {busy && (
            <p role="status" aria-busy="true" className="text-sm text-ink/70">
              Transcribing… this can take a few minutes for long recordings.
            </p>
          )}
          {mediaFiles.length > 0 && (
            <details className="card p-4">
              <summary className="cursor-pointer text-sm font-medium text-teal-hover">
                Use a media file from your library ({mediaFiles.length})
              </summary>
              <ul className="mt-3 flex flex-col gap-2">
                {mediaFiles.map((f) => (
                  <li key={f.id} className="flex items-center justify-between gap-2">
                    <span className="truncate text-sm">{f.name}</span>
                    <Link href={`/transcriber?file=${f.id}`} className="btn-secondary">
                      Transcribe
                    </Link>
                  </li>
                ))}
              </ul>
            </details>
          )}
        </section>

        {segments && (
          <>
            <section aria-labelledby="transcript-heading" className="flex flex-col gap-2">
              <h2 id="transcript-heading" className="font-semibold">
                Transcript
              </h2>
              <ol className="card flex flex-col gap-2 p-4">
                {segments.map((seg, i) => (
                  <li key={i} className={`rounded border p-3 ${speakerClass(seg.speaker)}`}>
                    <p className="text-xs font-semibold text-ink/70">
                      {seg.speaker} · [{mmss(seg.start)}–{mmss(seg.end)}]
                    </p>
                    <p className="mt-1 text-sm leading-relaxed">{seg.text}</p>
                  </li>
                ))}
              </ol>
            </section>

            <section aria-labelledby="insights-heading" className="flex flex-col gap-3">
              <h2 id="insights-heading" className="font-semibold">
                Summary &amp; quotes
              </h2>
              <button onClick={() => void doSummarize()} disabled={aiBusy} className="btn-primary w-fit">
                Summarize
              </button>
              {aiBusy && (
                <p role="status" aria-busy="true" className="text-sm text-ink/70">
                  Summarizing…
                </p>
              )}
              {aiError && (
                <p role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-sm text-bad">
                  {aiError}
                </p>
              )}
              {summary && (
                <div className="card p-4">
                  <h3 className="text-sm font-semibold">Executive summary</h3>
                  <p className="mt-1 text-sm leading-relaxed">{summary}</p>
                </div>
              )}
              {keyQuotes && keyQuotes.length > 0 && (
                <div className="card p-4">
                  <h3 className="text-sm font-semibold">Key quotes</h3>
                  <ul className="mt-2 flex list-disc flex-col gap-1 pl-5">
                    {keyQuotes.map((q, i) => (
                      <li key={i} className="text-sm leading-relaxed">
                        {q}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>

            <section aria-labelledby="export-heading" className="flex flex-col gap-2">
              <h2 id="export-heading" className="font-semibold">
                Export
              </h2>
              {exportError && (
                <p role="alert" className="text-sm text-bad">
                  {exportError}
                </p>
              )}
              <p className="text-sm text-ink/70">
                Export sends the transcript to your workspace as a docx/txt file and opens it in PDF
                Studio for further work.
              </p>
              <div className="flex flex-wrap gap-2">
                <button onClick={() => void doExport("docx")} className="btn-secondary">
                  Export .docx
                </button>
                <button onClick={() => void doExport("txt")} className="btn-secondary">
                  Export .txt
                </button>
                <button onClick={() => void doExport("docx").then(() => router.push("/studio"))} className="btn-primary">
                  Send to file converter
                </button>
              </div>
            </section>
          </>
        )}
      </div>
    </AppShell>
  );
}
