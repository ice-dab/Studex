"use client";

import { useEffect, useRef } from "react";

// Footer horizontal text reveal, scroll-linked left->right, reversible.
// clip-path inset driven by scroll progress of the wrapping block; transform-free
// so no layout shift. Reduced-motion / no-JS => fully visible.
// ponytail: if a second section needs scroll-linked reveal, generalize into
// a useScrollProgress hook + this component consuming it.
export function ScrollRevealText({ as: Tag = "p", className = "", children }: { as?: "p" | "h2" | "span"; className?: string; children: React.ReactNode }) {
  const ref = useRef<HTMLParagraphElement | HTMLHeadingElement | HTMLSpanElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let raf = 0;
    const update = () => {
      raf = 0;
      const r = el.getBoundingClientRect();
      const vh = window.innerHeight;
      // Progress 0 when the block's bottom hits the viewport bottom,
      // 1 when its bottom reaches ~25% above the fold.
      const total = r.bottom - vh;
      const span = vh * 0.75;
      const p = Math.min(1, Math.max(0, 1 - (total + 0) / span));
      el.style.clipPath = p >= 1 ? "none" : `inset(0 ${((1 - p) * 100).toFixed(3)}% 0 0)`;
    };
    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (raf) cancelAnimationFrame(raf);
      el.style.clipPath = "";
    };
  }, []);

  return (
    <Tag ref={ref as React.Ref<HTMLParagraphElement>} className={className} style={{ clipPath: "inset(0 100% 0 0)" }}>
      {children}
    </Tag>
  );
}
