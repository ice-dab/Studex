"use client";

import { useEffect, useRef } from "react";

// Hero board magnetic/repulsion field — zero deps.
// Elements near cursor repel, far elements attract slightly; spring back on leave.
// Transform-only (GPU), rAF-capped, pointer coarse / reduced-motion => inert.
// ponytail: ceiling is a generic reusable magnetic hook; move there when a
// second surface needs the same field.
export function MagneticField({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const nodesRef = useRef<{ el: HTMLElement; x: number; y: number; ox: number; oy: number; tx: number; ty: number; depth: number }[]>([]);

  useEffect(() => {
    const wrap = wrapRef.current;
    if (!wrap) return;
    if (window.matchMedia("(pointer: coarse)").matches) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    nodesRef.current = Array.from(wrap.querySelectorAll<HTMLElement>("[data-magnetic]")).map((el) => {
      const r = el.getBoundingClientRect();
      const w = wrap.getBoundingClientRect();
      // Center cached relative to the (untransformed) wrapper so page scroll
      // can be re-added on each move via the wrapper's live rect.
      return { el, x: 0, y: 0, ox: r.left + r.width / 2 - w.left, oy: r.top + r.height / 2 - w.top, tx: 0, ty: 0, depth: Number(el.dataset.magnetic) || 1 };
    });
    if (!nodesRef.current.length) return;

    const onMove = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      const w = wrap.getBoundingClientRect();
      for (const n of nodesRef.current) {
        const dx = n.ox + w.left - e.clientX;
        const dy = n.oy + w.top - e.clientY;
        const dist = Math.hypot(dx, dy) || 1;
        const u = dx / dist;
        const v = dy / dist;
        // Repulsion dominates within ~140px (quadratic falloff); a weak
        // attraction beyond that gently leans distant elements toward the cursor.
        const near = Math.max(0, 1 - dist / 140);
        const far = 1 - near;
        const push = near * near * 10 * n.depth;
        const pull = far * far * 1.6 * n.depth;
        n.tx = u * (push - pull * 0.5);
        n.ty = v * (push - pull * 0.5);
      }
    };
    const onLeave = () => {
      for (const n of nodesRef.current) {
        n.tx = 0;
        n.ty = 0;
      }
    };

    let raf = 0;
    const tick = () => {
      for (const n of nodesRef.current) {
        // Critically-damped spring (k=0.14) — smooth, no oscillation or overshoot.
        n.x += (n.tx - n.x) * 0.14;
        n.y += (n.ty - n.y) * 0.14;
        if (Math.abs(n.tx - n.x) < 0.01 && Math.abs(n.ty - n.y) < 0.01) {
          n.x = n.tx;
          n.y = n.ty;
        }
        n.el.style.transform = n.x || n.y ? `translate3d(${n.x.toFixed(2)}px,${n.y.toFixed(2)}px,0)` : "";
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);

    wrap.addEventListener("pointermove", onMove);
    wrap.addEventListener("pointerleave", onLeave);
    return () => {
      cancelAnimationFrame(raf);
      wrap.removeEventListener("pointermove", onMove);
      wrap.removeEventListener("pointerleave", onLeave);
      for (const n of nodesRef.current) n.el.style.transform = "";
    };
  }, []);

  return (
    <div ref={wrapRef} className={className}>
      {children}
    </div>
  );
}
