"use client";
/* PageShell v2 — w16v2: chrome (Sidebar/TopBar/Drawer/Modal/auth guard) pindah
   ke AppChrome (components/v2/AppChrome.tsx), dipasang sekali di root layout
   supaya tidak remount tiap navigasi. PageShell tinggal pembungkus konten —
   API halaman (PageHead/SkeletonRows/ErrorBlock) tidak berubah. */

import type { ReactNode } from "react";

export function PageShell({ children }: { children: ReactNode }) {
  return <>{children}</>;
}

/** Heading blok halaman: eyebrow mono + H1 Newsreader + lead opsional. */
export function PageHead({ eyebrow, title, lead, actions }: { eyebrow: string; title: string; lead?: string; actions?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <p className="v2-eyebrow">{eyebrow}</p>
        <h1 className="v2-h1 mb-2 mt-2.5">{title}</h1>
        {lead && <p className="v2-lead">{lead}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </header>
  );
}

export function SkeletonRows({ n = 4, label }: { n?: number; label: string }) {
  return (
    <div role="status" aria-busy="true" className="v2-card v2-rows overflow-hidden">
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="flex flex-col gap-2 px-5 py-4">
          <span className="v2-skeleton block h-[22px] w-[60%]" />
          <span className="v2-skeleton block h-[11px] w-[40%]" />
        </div>
      ))}
      <span className="sr-only">{label}</span>
    </div>
  );
}

export function ErrorBlock({ message, onRetry, retryLabel }: { message: string; onRetry?: () => void; retryLabel?: string }) {
  return (
    <div role="alert" className="v2-error px-5 py-4">
      <p className="text-[14px]">{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="v2-btn-secondary mt-3">
          {retryLabel}
        </button>
      )}
    </div>
  );
}
