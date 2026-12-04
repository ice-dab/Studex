// RUN_ID=889e5a0c-eedf-48d6-a6d9-8751d34ef3e3
// M3 (E-12/E-14): FE membaca allow-list dari BE GET /api/filetypes (publik,
// tanpa auth). Fetch sekali per modul (cache promise); bila fetch gagal ->
// fallback statis bertanda komentar "offline fallback" di bawah.
import { API_BASE } from "./api";

export interface FiletypesBody {
  document: string[];
  image: string[];
  audio: string[];
  video: string[];
  research_ask: string[];
  converter: string[];
  max_mb: number;
}

// offline fallback (hanya dipakai bila GET /api/filetypes gagal — E-12/E-14)
const FALLBACK: FiletypesBody = {
  document: ["pdf", "md", "txt", "docx", "pptx", "xlsx"],
  image: ["png", "jpg", "jpeg"],
  audio: ["mp3", "wav", "m4a"],
  video: ["mp4"],
  research_ask: ["pdf", "md", "txt", "docx", "pptx", "xlsx"],
  converter: ["pdf", "md", "txt", "docx"],
  max_mb: 25,
};

let cached: Promise<FiletypesBody> | null = null;

function fetchFiletypes(): Promise<FiletypesBody> {
  if (cached) return cached;
  cached = fetch(`${API_BASE}/api/filetypes`)
    .then((r) => {
      if (!r.ok) throw new Error(`filetypes ${r.status}`);
      return r.json() as Promise<FiletypesBody>;
    })
    .catch(() => FALLBACK);
  return cached;
}

// Nilai sinkron untuk validasi waktu-pick (halaman render setelah data siap;
// fallback menutup jendela sebelum fetch selesai). Tidak dipakai untuk
// accept= (dirender dari state hasil fetch).
export const ACCEPTED_EXTS = FALLBACK.research_ask as readonly string[];
export type AcceptedExt = (typeof FALLBACK)["research_ask"][number];
export const MAX_MB = FALLBACK.max_mb;

// Sinkron dengan nilai paling segar yang pernah diterima (module-level,
// diperbarui setiap fetch selesai). ponytail: state modul, bukan context —
// tambahkan re-render global hanya bila ada kebutuhan live-update.
let latest: FiletypesBody = FALLBACK;

export function latestFiletypes(): FiletypesBody {
  return latest;
}

export function loadFiletypes(): Promise<FiletypesBody> {
  return fetchFiletypes().then((body) => {
    latest = body;
    return body;
  });
}

export function acceptAttr(exts: readonly string[]): string {
  return exts.map((e) => `.${e}`).join(",");
}
