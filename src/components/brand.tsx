import React from "react";

/**
 * Situdex brand (concept-2: buku terbuka + lensa riset).
 * Symbol inline SVG (teal #0E6F59, aksen #A3291F); wordmark font-serif dengan
 * "ex" merah tua. Pakai <BrandLogo> (simbol+wordmark) bila ruang lebar,
 * <BrandIcon> bila sempit. path data identik dengan src/brand/logo-symbol.svg.
 */
const SYMBOL_PATHS = (
  <>
    <circle cx="64" cy="42" r="26" fill="none" stroke="currentColor" strokeWidth="7" />
    <line x1="64" y1="68" x2="64" y2="80" stroke="currentColor" strokeWidth="7" strokeLinecap="round" />
    <circle cx="55" cy="35" r="5.5" fill="var(--brand-accent, #A3291F)" />
    <path d="M62 74 C48 66 32 66 20 72 L20 108 C32 102 48 102 62 110 Z" fill="currentColor" />
    <path d="M66 74 C80 66 96 66 108 72 L108 108 C96 102 80 102 66 110 Z" fill="currentColor" />
  </>
);

export function BrandIcon({ size = 24, className }: { size?: number; className?: string }) {
  return (
    <svg
      viewBox="0 0 128 128"
      width={size}
      height={size}
      className={className}
      role="img"
      aria-label="Situdex"
      focusable="false"
      style={{ color: "var(--brand-teal, #0E6F59)" }}
    >
      {SYMBOL_PATHS}
    </svg>
  );
}

export function BrandWordmark({ className }: { className?: string }) {
  return (
    <span className={className}>
      Situd<span style={{ color: "var(--brand-accent, #A3291F)" }}>ex</span>
    </span>
  );
}

export function BrandLogo({
  height = 24,
  className,
  gap = 8,
}: {
  height?: number;
  className?: string;
  gap?: number;
}) {
  return (
    <span className={`inline-flex items-center ${className ?? ""}`} style={{ gap }}>
      <BrandIcon size={height} />
      <span
        className="font-serif font-semibold"
        style={{ fontSize: height * 0.9, lineHeight: 1, color: "var(--brand-teal, #0E6F59)" }}
      >
        Situd<span style={{ color: "var(--brand-accent, #A3291F)" }}>ex</span>
      </span>
    </span>
  );
}
