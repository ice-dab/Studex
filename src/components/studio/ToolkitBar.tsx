"use client";

import { useState } from "react";
import { ApiError, mergePdfs, splitPdf, compressPdf, convertPdf } from "@/lib/api";
import type { WorkspaceFile } from "@/lib/api";
import { clearSession } from "@/lib/auth";

export interface ToolResult {
  label: string;
  text: string;
}

interface Props {
  selectedIds: string[];
  onSelectionChange: (ids: string[]) => void;
  pdfFiles: WorkspaceFile[];
  onResult: (r: ToolResult) => void;
}

export function ToolkitBar({ selectedIds, onSelectionChange, pdfFiles, onResult }: Props) {
  const [pages, setPages] = useState("1-3,7");
  const [level, setLevel] = useState<"light" | "standard" | "strong">("standard");
  const [target, setTarget] = useState<"docx" | "txt" | "images">("docx");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const one = selectedIds[0];
  const toggle = (id: string) => {
    onSelectionChange(
      selectedIds.includes(id) ? selectedIds.filter((x) => x !== id) : [...selectedIds, id],
    );
  };

  const call = async (label: string, fn: () => Promise<string>) => {
    setBusy(label);
    setError(null);
    try {
      onResult({ label, text: await fn() });
    } catch (e) {
      setError(e instanceof Error ? e.message : `${label} failed`);
      if (e instanceof ApiError && e.status === 401) {
        clearSession();
        window.location.href = "/login";
      }
    } finally {
      setBusy(null);
    }
  };

  return (
    <section aria-labelledby="toolkit-heading" className="card flex flex-col gap-4 p-4">
      <h2 id="toolkit-heading" className="font-semibold">
        Toolkit
      </h2>
      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Select files (order matters for merge)</legend>
        <ul className="flex flex-col gap-1">
          {pdfFiles.map((f) => (
            <li key={f.id} className="flex items-center gap-2">
              <label className="flex min-h-[36px] cursor-pointer items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={selectedIds.includes(f.id)}
                  onChange={() => toggle(f.id)}
                />
                <span className="max-w-[16rem] truncate">{f.name}</span>
              </label>
            </li>
          ))}
        </ul>
      </fieldset>

      <div className="flex flex-wrap items-end gap-3">
        <button
          className="btn-secondary"
          disabled={busy !== null || selectedIds.length < 2}
          onClick={() =>
            void call("Merge", async () => {
              const r = await mergePdfs(selectedIds);
              return `Merged ${selectedIds.length} PDFs → new file (open in viewer above).`;
            })
          }
        >
          Merge
        </button>

        <label className="field-label">
          Pages (e.g. 1-3,7)
          <input
            className="field-input w-32"
            value={pages}
            onChange={(e) => setPages(e.target.value)}
            aria-label="Pages to extract"
          />
        </label>
        <button
          className="btn-secondary"
          disabled={busy !== null || !one}
          onClick={() =>
            void call("Split", async () => {
              const r = await splitPdf(one!, pages);
              return `Extracted pages ${pages} → new file.`;
            })
          }
        >
          Split
        </button>

        <label className="field-label">
          Compression level
          <select
            className="field-input"
            value={level}
            onChange={(e) => setLevel(e.target.value as typeof level)}
            aria-label="Compression level"
          >
            <option value="light">Light</option>
            <option value="standard">Standard</option>
            <option value="strong">Strong</option>
          </select>
        </label>
        <button
          className="btn-secondary"
          disabled={busy !== null || !one}
          onClick={() =>
            void call("Compress", async () => {
              const r = await compressPdf(one!, level);
              return `Compressed ${fmtBytes(r.before_bytes)} → ${fmtBytes(r.after_bytes)}.`;
            })
          }
        >
          Compress
        </button>

        <label className="field-label">
          Convert to
          <select
            className="field-input"
            value={target}
            onChange={(e) => setTarget(e.target.value as typeof target)}
            aria-label="Convert target format"
          >
            <option value="docx">DOCX</option>
            <option value="txt">TXT</option>
            <option value="images">Images (PNG per page)</option>
          </select>
        </label>
        <button
          className="btn-secondary"
          disabled={busy !== null || !one}
          onClick={() =>
            void call("Convert", async () => {
              const r = await convertPdf(one!, target);
              if (r.file_ids && r.file_ids.length > 0) {
                return `Converted to ${r.file_ids.length} images (one per page) — see My Library.`;
              }
              return `Converted to ${target.toUpperCase()} — see My Library.`;
            })
          }
        >
          Convert
        </button>
      </div>

      {busy && (
        <p role="status" aria-busy="true" className="text-sm text-ink/70">
          Running {busy.toLowerCase()}…
        </p>
      )}
      {error && (
        <p role="alert" className="rounded border border-bad/40 bg-badsoft px-3 py-2 text-sm text-bad">
          {error}
        </p>
      )}
    </section>
  );
}

function fmtBytes(b: number): string {
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / (1024 * 1024)).toFixed(1)} MB`;
}
