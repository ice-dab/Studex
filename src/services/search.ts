import { postSearch } from "@/lib/api";
import type { SearchResponse } from "@/lib/types";

export function searchPapers(query: string): Promise<SearchResponse> {
  return postSearch(query);
}
