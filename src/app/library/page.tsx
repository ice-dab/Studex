"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ApiError, getFiles } from "@/lib/api";
import type { WorkspaceFile } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";

const KIND_ORDER: WorkspaceFile["kind"][] = ["pdf", "docx", "txt", "image", "media"];
const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const SOURCE_LABEL: Record<WorkspaceFile["source"], string> = {
  upload: "Uploaded",
  generated: "Generated",
  search_saved: "Saved from search",
};

function fmtSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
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
        setError("Could not load your library. Please try again.");
      });
  }, [router]);

  useEffect(load, [load]);

  const download = async (f: WorkspaceFile) => {
    try {
      await authedDownload(f.id, f.name);
    } catch {
      setError("Download failed. Please try again.");
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="font-serif text-2xl font-bold">My Library</h1>
          <div className="flex gap-2">
            <Link href="/studio" className="btn-secondary">
              file converter
            </Link>
            <Link href="/transcriber" className="btn-secondary">
              Media Transcriber
            </Link>
          </div>
        </div>

        {files === null && !error && (
          <div role="status" aria-busy="true" className="flex flex-col gap-2">
            {Array.from({ length: 3 }, (_, i) => (
              <div key={i} className="h-16 rounded border border-ink/10 bg-ink/5" />
            ))}
            <span className="sr-only">Loading library…</span>
          </div>
        )}

        {error && (
          <div role="alert" className="rounded border border-bad/40 bg-badsoft px-4 py-3 text-bad">
            <p>{error}</p>
            <button onClick={load} className="btn-secondary mt-3 w-fit">
              Retry
            </button>
          </div>
        )}

        {files && files.length === 0 && (
          <div className="card p-6">
            <p className="text-sm text-ink/70">
              Your library is empty. Save a paper from search results, upload a file in file converter, or
              transcribe a recording to get started.
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <Link href="/search" className="btn-primary">
                Search literature
              </Link>
              <Link href="/studio" className="btn-secondary">
                Upload in file converter
              </Link>
            </div>
          </div>
        )}

        {files && files.length > 0 && (
          <div className="flex flex-col gap-6">
            {KIND_ORDER.filter((k) => files.some((f) => f.kind === k)).map((kind) => (
              <section key={kind} aria-labelledby={`kind-${kind}`}>
                <h2 id={`kind-${kind}`} className="mb-2 font-semibold capitalize">
                  {kind} files
                </h2>
                <ul className="flex flex-col gap-2">
                  {files
                    .filter((f) => f.kind === kind)
                    .map((f) => (
                      <li
                        key={f.id}
                        className="card flex flex-col gap-2 p-4 sm:flex-row sm:items-center sm:justify-between"
                      >
                        <div className="min-w-0">
                          <p className="truncate font-serif text-base font-semibold text-ink">{f.name}</p>
                          <p className="mt-0.5 text-sm text-ink/70">
                            <span className="mr-2 inline-block rounded bg-teal-soft px-2 py-0.5 text-xs font-medium text-teal-hover capitalize">
                              {f.kind}
                            </span>
                            {SOURCE_LABEL[f.source]} · {fmtSize(f.size_bytes)} · {fmtDate(f.created_at)}
                          </p>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          <button onClick={() => void download(f)} className="btn-secondary">
                            Download
                          </button>
                          {f.kind === "pdf" && (
                            <Link href={`/studio?file=${f.id}`} className="btn-secondary">
                              Open in file converter
                            </Link>
                          )}
                          {f.kind === "media" && (
                            <Link href={`/transcriber?file=${f.id}`} className="btn-secondary">
                              Transcribe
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
      </div>
    </AppShell>
  );
}
