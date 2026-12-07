// RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
"use client";
/* W20: combobox bahasa output — cari + ketik bebas (bahasa apa pun), quick
   pick EN/BM (spec §5). a11y: role="combobox" aria-expanded aria-controls,
   listbox + option role, Escape tutup, pilihan via klik/Enter. Tanpa dep baru. */

import { useId, useRef, useState, type ReactNode } from "react";

const QUICK_PICKS = [
  { value: "en", label: ["English", "English"] },
  { value: "ms", label: ["Bahasa Melayu", "Bahasa Melayu"] },
] as const;

export function LanguageCombobox({
  lang,
  value,
  onChange,
  disabled,
  placeholder,
  note,
  quickPickLabel,
}: {
  lang: "en" | "bm";
  value: string;
  onChange: (v: string) => void;
  disabled?: boolean;
  placeholder: string;
  note: string;
  quickPickLabel: string;
}): ReactNode {
  const uid = useId();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);
  const listRef = useRef<HTMLUListElement | null>(null);

  // kandidat: quick pick (label cocok dengan query) + teks query sendiri
  const lc = query.trim().toLowerCase();
  const picks = QUICK_PICKS.filter((p) => p.label[0].toLowerCase().includes(lc) || p.label[1].toLowerCase().includes(lc));
  const showTyped = lc !== "" && !picks.some((p) => p.value === lc);
  const typedOpt = { value: query.trim(), label: query.trim() };

  function select(v: string, label: string) {
    onChange(v === "en" || v === "ms" ? v : label);
    setOpen(false);
    setQuery("");
    inputRef.current?.focus();
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Escape" && open) {
      e.stopPropagation(); // jangan tutup modal induk
      setOpen(false);
    } else if (e.key === "ArrowDown" && open) {
      e.preventDefault();
      (listRef.current?.querySelector<HTMLLIElement>('li[role="option"]'))?.focus();
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (open) {
        if (picks.length > 0) select(picks[0]!.value, picks[0]!.label[0]);
        else if (showTyped) select(typedOpt.value, typedOpt.label);
      } else {
        // ketik bebas: Enter langsung set nilai teks
        const v = query.trim();
        if (v) select(v, v);
      }
    }
  }

  return (
    <div className="relative">
      <input
        ref={inputRef}
        type="text"
        role="combobox"
        aria-expanded={open}
        aria-controls={`${uid}-list`}
        aria-autocomplete="list"
        autoComplete="off"
        disabled={disabled}
        value={open ? query : value}
        placeholder={placeholder}
        onFocus={() => { if (!disabled) setOpen(true); }}
        onBlur={() => { setTimeout(() => setOpen(false), 120); }}
        onChange={(e) => { setQuery(e.target.value); setOpen(true); if (e.target.value.trim()) onChange(e.target.value.trim()); }}
        onKeyDown={onKeyDown}
        className="h-11 w-full max-w-[280px] cursor-text rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] px-3 text-[14px] text-[#1A1A18] transition-colors duration-[120ms] placeholder:text-[#5C5B53] hover:border-[#B9B7AB] focus:w9-focus focus:border-[#0E6F59] disabled:cursor-not-allowed disabled:opacity-60"
      />
      {open && (
        <ul
          ref={listRef}
          id={`${uid}-list`}
          role="listbox"
          aria-label={quickPickLabel}
          className="absolute left-0 top-[46px] z-20 w-[min(280px,100%)] overflow-hidden rounded-[8px] border border-[#DCDAD0] bg-[#FFFFFF] py-1 shadow-[0_6px_18px_rgba(26,26,24,0.10)]"
        >
          {picks.map((p) => (
            <li key={p.value} role="option" aria-selected={value === p.value} tabIndex={-1}
              onClick={() => select(p.value, p.label[0])}
              onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(p.value, p.label[0]); } }}
              className="flex min-h-[44px] cursor-pointer items-center gap-2 px-3 text-[14px] text-[#1A1A18] hover:bg-[#ECEBE4] focus:w9-focus focus:bg-[#ECEBE4] focus:outline-none"
            >
              {p.label[lang === "bm" ? 1 : 0]}
              {value === p.value && <span aria-hidden="true" className="ml-auto font-mono text-[11px] text-[#0E6F59]">✓</span>}
            </li>
          ))}
          {showTyped && (
            <li role="option" aria-selected={false} tabIndex={-1}
              onClick={() => select(typedOpt.value, typedOpt.label)}
              onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(typedOpt.value, typedOpt.label); } }}
              className="flex min-h-[44px] cursor-pointer items-center gap-2 border-t border-[#E6E4DA] px-3 text-[14px] text-[#1A1A18] hover:bg-[#ECEBE4] focus:w9-focus focus:bg-[#ECEBE4] focus:outline-none"
            >
              <span className="truncate">{typedOpt.label}</span>
            </li>
          )}
        </ul>
      )}
      <p className="mt-1.5 text-[12.5px] leading-[1.4] text-[#5C5B53]">{note}</p>
    </div>
  );
}
