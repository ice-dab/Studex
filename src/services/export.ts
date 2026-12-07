import { getExport, getExportPaper } from "@/lib/api";
import type { ExportResponse, Paper } from "@/lib/types";

export function exportResults(format: "md" | "pdf"): Promise<ExportResponse> {
  return getExport(format);
}

/** S1 W4 FIX-3: ekspor SATU paper ini — title/authors/year/doi/url sebagai
 *  query params ke /api/export (kontrak baru BE). Bukan laporan topik. */
export function exportPaper(
  paper: Pick<Paper, "title" | "authors" | "year" | "doi" | "source_url">,
  format: "md" | "pdf",
): Promise<ExportResponse> {
  return getExportPaper(format, {
    title: paper.title,
    authors: paper.authors,
    ...(paper.year ? { year: paper.year } : {}),
    ...(paper.doi ? { doi: paper.doi } : {}),
    ...(paper.source_url ? { url: paper.source_url } : {}),
  });
}
