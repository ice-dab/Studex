// RUN_ID=67cc0ac8-5776-4856-a467-e9185d2f3454
// Single source of truth for client-accepted upload extensions (BUG 5).
// BE /files/upload (workspace.ALLOWED_EXTS) accepts pptx; /ask accepts pptx.
// xlsx intentionally excluded: no backend handler.
export const ACCEPTED_EXTS = ["pdf", "md", "txt", "docx", "pptx"] as const;
export type AcceptedExt = (typeof ACCEPTED_EXTS)[number];
