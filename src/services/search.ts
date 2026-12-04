import { postSearch } from "@/lib/api";
import type { SearchResponse } from "@/lib/types";

// M8-B1: cache Upstash dihapus dari jalur klien. Modul redis server-only tanpa env
// UPSTASH_REDIS_REST_* di browser -> melempar -> errorKind "server" ("Something went
// wrong") walau POST /api/search 200. Backend sudah punya cache sendiri.
export function searchPapers(query: string): Promise<SearchResponse> {
  return postSearch(query);
}
