import { getExport } from "@/lib/api";
import type { ExportResponse } from "@/lib/types";

export function exportResults(format: "md" | "pdf"): Promise<ExportResponse> {
  return getExport(format);
}
