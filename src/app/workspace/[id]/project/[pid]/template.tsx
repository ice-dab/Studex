"use client";
// RUN_ID=s2ui-20261207-owl: transisi masuk route project (chat + research) —
// fade-rise 200ms cubic-bezier(0.2,0,0,1). Template = remount tiap route
// swap (App Router), jadi scroll chat panjang tidak memicu animasi ulang.
// prefers-reduced-motion: animasi OFF (kelas .fade-rise di globals.css).
export default function ProjectTemplate({ children }: { children: React.ReactNode }) {
  return <div className="fade-rise flex min-h-0 min-w-0 flex-1">{children}</div>;
}
