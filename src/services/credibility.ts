import { postCredibility } from "@/lib/api";
import type { CredibilityResult, Paper } from "@/lib/types";

export function checkCredibility(
  paper: Omit<Paper, "credibility">,
): Promise<CredibilityResult> {
  return postCredibility(paper);
}
