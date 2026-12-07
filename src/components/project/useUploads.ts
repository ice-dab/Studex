"use client";
// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7c: unggah/hapus dokumen proyek + allow-list dari GET /api/filetypes (lib/accepted).
import { useCallback, useEffect, useRef, useState } from "react";
import { ACCEPTED_EXTS, MAX_MB, loadFiletypes } from "@/lib/accepted";
import { detachProjectFile, uploadProjectFile, type WsDocument } from "@/lib/workspace";
import { ApiError } from "@/lib/api";
import { formatSize, uploadErrorCode, validateUpload } from "./logic";
import { C, tr, type L } from "./copy";

export function useUploads(opts: {
  lang: L; wid: string; pid: string | undefined; reload: () => Promise<void>; onAuthError: (e: unknown) => boolean;
}) {
  const { lang, wid, pid, reload, onAuthError } = opts;
  const [exts, setExts] = useState<readonly string[]>(ACCEPTED_EXTS);
  const [maxMb, setMaxMb] = useState<number>(MAX_MB);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [removingId, setRemovingId] = useState<string | null>(null);
  const busyRef = useRef(false);

  useEffect(() => {
    let alive = true;
    loadFiletypes()
      .then((b) => { if (alive) { setExts(b.research_ask); setMaxMb(b.max_mb); setReady(true); } })
      .catch(() => { if (alive) setReady(true); });
    return () => { alive = false; };
  }, []);

  const upload = useCallback(async (files: FileList | File[] | null) => {
    const list = files ? Array.from(files) : [];
    if (!list.length || busyRef.current) return;
    setError(null);
    for (const f of list) {
      const bad = validateUpload(f.name, f.size, exts, maxMb);
      if (bad) {
        setError(bad.code === "type"
          ? `${tr(lang, C.errType)}${bad.ext ? ` .${bad.ext}` : ""}. ${tr(lang, C.errAllowed)} ${exts.map((x) => x.toUpperCase()).join(", ")}`
          : `${tr(lang, C.errSize)} ${maxMb}MB (${formatSize(f.size)})`);
        return;
      }
    }
    busyRef.current = true;
    setBusy(true);
    try {
      for (const f of list) await uploadProjectFile(wid, pid ?? "general", f);
      await reload();
    } catch (e) {
      if (!onAuthError(e)) {
        const k = uploadErrorCode(e instanceof ApiError ? e.status : null);
        setError(tr(lang, k === "offline" ? C.errOfflineUp : k === "rejected" ? C.errRejected : C.errUpload));
      }
      await reload().catch(() => {});
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }, [exts, maxMb, lang, wid, pid, reload, onAuthError]);

  const remove = useCallback(async (d: WsDocument) => {
    if (removingId || !window.confirm(tr(lang, C.confirmRemove))) return;
    setRemovingId(d.id);
    try {
      await detachProjectFile(wid, pid ?? "general", d.id);
      await reload();
    } catch (e) {
      if (!onAuthError(e)) setError(tr(lang, C.errServer));
    } finally {
      setRemovingId(null);
    }
  }, [removingId, lang, wid, pid, reload, onAuthError]);

  return { exts, maxMb, ready, busy, error, setError, removingId, upload, remove };
}
