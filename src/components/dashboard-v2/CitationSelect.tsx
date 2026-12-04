// RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
"use client";
/* W20: dropdown citation style di-render via createPortal ke document.body
   (spec §5: portal supaya tidak terpotong tepi modal). Listbox pattern a11y:
   button aria-haspopup listbox, ul role=listbox, li role=option, arrow keys.
   Tanpa dep baru. */

import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { CITATION_STYLES, type CitationStyle } from "./modal-i18n";

export function CitationSelect({
  value,
  onChange,
  disabled,
  label,
}: {
  value: CitationStyle;
  onChange: (v: CitationStyle) => void;
  disabled?: boolean;
  label: string;
}): ReactNode {
  const uid = useId();
  const btnRef = useRef<HTMLButtonElement | null>(null);
  const listRef = useRef<HTMLUListElement | null>(null);
  const [open, setOpen] = useState(false);
  const [rect, setRect] = useState<{ top: number; left: number; width: number } | null>(null);

  useEffect(() => {
    if (!open || !btnRef.current) return;
    const measure = () => {
      const r = btnRef.current!.getBoundingClientRect();
      // lebar min 280 atau selebar tombol; jangan melewati viewport kanan
      const width = Math.max(280, r.width);
      setRect({ top: r.bottom + 4, left: Math.min(r.left, window.innerWidth - width - 8), width });
    };
    measure();
    const onDoc = (e: MouseEvent) => {
      if (!btnRef.current?.contains(e.target as Node) && !listRef.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { setOpen(false); btnRef.current?.focus(); }
    };
    window.addEventListener("resize", measure);
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("resize", measure);
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const current = CITATION_STYLES.find((c) => c.value === value) ?? CITATION_STYLES[0]!;

  function onKeyDown(e: React.KeyboardEvent) {
    if (open && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      e.preventDefault();
      (listRef.current?.querySelector<HTMLLIElement>('li[role="option"]'))?.focus();
    }
  }

  const list = open && rect ? createPortal(
    <ul
      ref={listRef}
      id={`${uid}-list`}
      role="listbox"
      aria-label={label}
      style={{ position: "fixed", top: rect.top, left: rect.left, width: rect.width }}
      className="z-[80] max-h-[240px] overflow-y-auto rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] py-1 shadow-[0_6px_18px_rgba(26,26,24,0.10)]"
    >
      {CITATION_STYLES.map((c) => (
        <li
          key={c.value}
          role="option"
          aria-selected={c.value === value}
          tabIndex={-1}
          onClick={() => { onChange(c.value); setOpen(false); btnRef.current?.focus(); }}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onChange(c.value); setOpen(false); btnRef.current?.focus(); }
            else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
              e.preventDefault();
              const items = Array.from(listRef.current!.querySelectorAll<HTMLLIElement>('li[role="option"]'));
              const i = items.indexOf(e.currentTarget as HTMLLIElement);
              const next = e.key === "ArrowDown" ? Math.min(items.length - 1, i + 1) : Math.max(0, i - 1);
              items[next]?.focus();
            }
          }}
          className="flex min-h-[44px] cursor-pointer items-center gap-2 px-3 text-[14px] text-[#1A1A18] hover:bg-[#ECEBE4] focus:w9-focus focus:bg-[#ECEBE4] focus:outline-none"
        >
          {c.label}
          {c.value === value && <span aria-hidden="true" className="ml-auto font-mono text-[11px] text-[#0E6F59]">✓</span>}
        </li>
      ))}
    </ul>,
    document.body,
  ) : null;

  return (
    <>
      <button
        ref={btnRef}
        type="button"
        role="combobox"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? `${uid}-list` : undefined}
        disabled={disabled}
        onClick={() => setOpen((o) => !o)}
        onKeyDown={onKeyDown}
        className="flex h-11 w-full max-w-[280px] cursor-pointer items-center justify-between gap-2 rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 text-[14px] text-[#1A1A18] transition-colors duration-[120ms] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60"
      >
        <span>{current.label}</span>
        <span aria-hidden="true" className="text-[#5C5B53]">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="m6 9 6 6 6-6" /></svg>
        </span>
      </button>
      {list}
    </>
  );
}
