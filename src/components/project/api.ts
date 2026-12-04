// RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
// M7b: panggilan Research Assistant per-dokumen (endpoint lama POST /api/research/ask).
import { ApiError, API_BASE } from "@/lib/api";

export interface AssistCitation { page: number; snippet: string; segment_index: number }
export interface AssistAnswer { answer: string; mode: "ilmu" | "extractive"; citations: AssistCitation[] }

export async function askDocument(fileId: string, question: string): Promise<AssistAnswer> {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("studex-token") : null;
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api/research/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: JSON.stringify({ file_id: fileId, question }),
    });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!res.ok) throw new ApiError(res.status, `ask ${res.status}`);
  return (await res.json()) as AssistAnswer;
}
