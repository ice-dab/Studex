import { postSearch } from "@/lib/api";
import { cachedSearch } from "@/lib/redis";
import type { SearchResponse } from "@/lib/types";

export function searchPapers(query: string): Promise<SearchResponse> {
  return cachedSearch(query, () => postSearch(query)).then((r) => r.data);
}
