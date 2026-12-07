"use client";
// RUN_ID=s1b-20261207-owl
// S1b #4: TypewriterText — render teks huruf-per-huruf. splitAnswer/citation-parse
// tetap atas teks PENUH di Bubble; di sini komponen hanya memotong tampilan.
// Reset hanya bila `text` berubah; key by message id di parent mencegah ketik ulang.
// prefers-reduced-motion: matchMedia dibaca SEKALI via useState initializer
// (bukan ref — react-hooks/refs), nilai stabil seumur komponen.
import { useEffect, useRef, useState } from "react";
import {
  TYPEWRITER_INTERVAL_MS,
  sliceVisible,
  typewriterStep,
} from "./typewriter";

export function TypewriterText({ text }: { text: string }) {
  const [reduced] = useState(() =>
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const [visible, setVisible] = useState(() =>
    reduced ? text.length : Math.min(text.length, typewriterStep(text.length)),
  );
  const prevText = useRef(text);

  useEffect(() => {
    if (prevText.current !== text) {
      prevText.current = text;
      setVisible(reduced ? text.length : Math.min(text.length, typewriterStep(text.length)));
      return;
    }
    if (reduced) return;
    if (visible >= text.length) return;
    const id = window.setInterval(() => {
      setVisible((v) => {
        const next = v + typewriterStep(text.length);
        if (next >= text.length) {
          window.clearInterval(id);
          return text.length;
        }
        return next;
      });
    }, TYPEWRITER_INTERVAL_MS);
    return () => window.clearInterval(id);
    // visible sengaja bukan dep: interval menaikkan visible; effect berhenti
    // saat visible mencapai panjang penuh (cek di atas + clearInterval di tick).
  }, [text, visible, reduced]);

  return <>{sliceVisible(text, reduced ? text.length : visible)}</>;
}
