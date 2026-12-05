// RUN_ID=34f672ef-04a4-4920-81e9-1e160d5d5ef2
// QA-006 fase 1: endpoint laporan CSP (report-only). Menyimpan laporan
// pelanggaran ke log server — dasar keputusan enforce di docs/csp-migration.md.
// ponytail: log-only, tanpa DB; fase 2 bisa naikkan ke agregasi.
import { NextRequest, NextResponse } from "next/server";

export async function POST(req: NextRequest) {
  const body = await req.text();
  console.log("[csp-report]", body.slice(0, 2000));
  // 204: browser tidak perlu body; menghindari retry.
  return new NextResponse(null, { status: 204 });
}
