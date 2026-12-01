"use client";

import { useEffect, useRef } from "react";

// Hero demo panel — 3D perspective TILT (rotateX/rotateY driven by pointer
// position, critically-damped interpolation, reset on leave). Replaces the
// per-element magnetic repulsion: the whole panel rotates as one board with
// the stamp attached, per the reference recording.
// Coarse pointer / reduced-motion / SSR: inert (identity transform).
// ponytail: ceiling is a generic tilt hook; second tilted surface → extract.
const MAX_DEG = 7; // rotation cap, degrees

export function TiltBoard({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const boardRef = useRef<HTMLDivElement>(null);
  const state = useRef({ rx: 0, ry: 0, trx: 0, try_: 0, active: false });

  useEffect(() => {
    const wrap = wrapRef.current;
    const board = boardRef.current;
    if (!wrap || !board) return;
    if (window.matchMedia("(pointer: coarse)").matches) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const s = state.current;
    const onMove = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      const r = wrap.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return;
      // -1..1 across the panel; center = neutral.
      const px = (e.clientX - r.left) / r.width - 0.5;
      const py = (e.clientY - r.top) / r.height - 0.5;
      s.active = true;
      // Pointer right → panel turns its left side toward viewer (negative Y rot);
      // pointer down → top edge leans away (positive X rot). Matches reference.
      s.try_ = -px * MAX_DEG;
      s.trx = py * MAX_DEG;
    };
    const onLeave = () => {
      s.active = false;
      s.trx = 0;
      s.try_ = 0;
    };

    let raf = 0;
    const tick = () => {
      // Critically-damped spring (k=0.12) — smooth, no overshoot.
      s.rx += (s.trx - s.rx) * 0.12;
      s.ry += (s.try_ - s.ry) * 0.12;
      if (Math.abs(s.trx - s.rx) < 0.01 && Math.abs(s.try_ - s.ry) < 0.01) {
        s.rx = s.trx;
        s.ry = s.try_;
      }
      if (s.active || s.rx || s.ry) {
        board.style.transform = `rotateX(${s.rx.toFixed(2)}deg) rotateY(${s.ry.toFixed(2)}deg)`;
      } else {
        board.style.transform = ""; // fully reset → identity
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
      board.style.transform = "";
    };
  }, []);

  return (
    <div ref={wrapRef} className={className} style={{ perspective: "1100px" }}>
      <div
        ref={boardRef}
        data-hero-panel=""
        className="relative [transform-style:preserve-3d] will-change-transform"
      >
        {children}
      </div>
    </div>
  );
}
