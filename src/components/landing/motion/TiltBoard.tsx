"use client";

import { useEffect, useRef } from "react";

// Hero demo panel — 3D perspective TILT (rotateX/rotateY driven by pointer
// position, critically-damped interpolation, reset on leave). Replaces the
// per-element magnetic repulsion: the whole panel rotates as one board with
// the stamp attached, per the reference recording.
// Coarse pointer / reduced-motion / SSR: inert (identity transform).
// ponytail: ceiling is a generic tilt hook; second tilted surface → extract.
const MAX_RX = 7; // rotateX cap, degrees — reference HeroCard spring [7,-7]
const MAX_RY = 9; // rotateY cap, degrees — reference HeroCard spring [-9,9]
const K = 0.08; // interpolation factor per frame — settle ≈1s (reference reset)
const SCALE = 1.02; // board lifts slightly while the pointer is inside
// Board hover: idle 0_2px_8px/0.06 → hovered 0_12px_32px/0.12, 0.4s (className
// supplies the idle shadow; JS only swaps to the stronger one, so hover only
// exists where the rAF tilt loop runs — reduced-motion/touch keep idle).

export function TiltBoard({ children, className = "", testId }: { children: React.ReactNode; className?: string; testId?: string }) {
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
      // Reference (video analysis §3): the side/corner NEAREST the cursor
      // recedes (moves away from the viewer). CSS uses a Y-DOWN right-handed
      // system; with that: positive rotateY pushes the RIGHT edge back, and
      // positive rotateX pushes the TOP edge back. So for a pointer at
      // (px, py) relative to panel center:
      //   pointer right (px>0) → right side recedes → rotateY(+) → +px*MAX
      //   pointer below (py>0) → bottom recedes   → rotateX(−) → −py*MAX
      // Cursor near the search bar (above center) → lateral neutral, top
      // slightly recessed — matches the recording.
      // (Old code negated Y and kept +X — that pulled the near side FORWARD.)
      // Reference HeroCard maps pointer [-0.5,0.5] linearly onto the full
      // rotation span (slope = 2*MAX), so the board reaches ±7/±9 at the
      // edges — the previous px*MAX halved the amplitude.
      s.try_ = px * 2 * MAX_RY;
      s.trx = -py * 2 * MAX_RX;
    };
    const onLeave = () => {
      s.active = false;
      s.trx = 0;
      s.try_ = 0;
    };

    // Hover polish, driven by the same rAF state: shadow strengthening and a
    // small lift come/go with pointer presence, smoothly reset on leave.
    board.style.transition = "box-shadow 400ms ease";
    const applyHover = () => {
      if (s.active) board.style.boxShadow = "0 12px 32px rgba(26,26,26,0.12)";
      else board.style.boxShadow = "";
    };
    let hoverApplied = false;

    let raf = 0;
    const tick = () => {
      // Critically-damped lerp — smooth, no overshoot, ~1s settle (K above).
      s.rx += (s.trx - s.rx) * K;
      s.ry += (s.try_ - s.ry) * K;
      if (Math.abs(s.trx - s.rx) < 0.01 && Math.abs(s.try_ - s.ry) < 0.01) {
        s.rx = s.trx;
        s.ry = s.try_;
      }
      if (s.active || s.rx || s.ry) {
        // Scale leads the rotation and eases back alongside it on leave, so
        // hover is one continuous feel, not a pop.
        const lead = Math.max(Math.abs(s.rx) / MAX_RX, Math.abs(s.ry) / MAX_RY);
        const scale = 1 + (SCALE - 1) * (s.active ? 1 : lead);
        board.style.transform = `scale(${scale.toFixed(4)}) rotateX(${s.rx.toFixed(2)}deg) rotateY(${s.ry.toFixed(2)}deg)`;
      } else {
        board.style.transform = ""; // fully reset → identity
      }
      const wantHover = s.active;
      if (wantHover !== hoverApplied) {
        applyHover();
        hoverApplied = wantHover;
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
      board.style.boxShadow = "";
      board.style.transition = "";
    };
  }, []);

  // Reference DOM: wrapper [perspective:1400px] → tilted card with
  // transform-style:preserve-3d (className carries the card frame styles).
  return (
    <div ref={wrapRef} className="[perspective:1400px]">
      <div
        ref={boardRef}
        data-hero-panel=""
        data-testid={testId}
        className={`relative [transform-style:preserve-3d] will-change-transform ${className}`}
      >
        {children}
      </div>
    </div>
  );
}
