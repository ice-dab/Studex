export interface Paper {
  id: string;
  title: string;
  authors: string[];
  year: number;
  citation_count: number;
  is_retracted: boolean;
  doi: string | null;
  source_url: string | null;
  credibility: CredibilityResult;
}

export interface CredibilityResult {
  score: number;
  citation_band: "low" | "medium" | "high";
  retracted: boolean;
  predatory_flags: string[];
  metadata_complete: boolean;
  reasons: string[];
  narrative: string;
}

export interface SearchRequest {
  query: string;
}

export interface SearchResponse {
  query: string;
  results: Paper[];
}

export interface HealthResponse {
  status: string;
}

export interface ExportResponse {
  filename: string;
  content: string;
}
