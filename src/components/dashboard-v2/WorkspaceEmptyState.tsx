// RUN_ID=e01a9337-c756-4ecb-8559-67193795949d
"use client";
/* Post-create empty state per docs/MODAL-NEW-WORKSPACE-SPEC.md §POST-CREATE:
   heading serif "Add your first project." + 1 baris penjelas (chapter contoh)
   + tombol primary "Add project" (placeholder no-op).
   Journal → "Add your first entry." / "Add entry" (adaptasi Entries/Entry).
   Dipakai di src/app/workspace/[id]/page.tsx saat projects.length === 0. */

import { MODAL_COPY } from "./modal-i18n";
import { pick, type Lang } from "./i18n";
import { V2Icon } from "./icons";

export function WorkspaceEmptyState({
  lang,
  isJournal,
  onAdd,
}: {
  lang: Lang;
  isJournal: boolean;
  onAdd: () => void;
}) {
  const t = (pair: readonly [string, string]) => pick(lang, pair);
  const heading = isJournal
    ? t(EMPTY_CPY.headingJournal)
    : t(EMPTY_CPY.heading);
  const body = isJournal
    ? t(EMPTY_CPY.bodyJournal)
    : t(EMPTY_CPY.body);
  const cta = isJournal ? t(MODAL_COPY.ctaJournal) : t(MODAL_COPY.cta);
  return (
    <div className="rounded-[12px] border border-dashed border-[#B9B7AB] bg-[#FFFFFF]/40 px-6 py-8">
      <V2Icon name="book" size={28} strokeWidth={1.5} className="mb-3 text-[#0E6F59]" />
      <p className="font-serif text-[24px] leading-[1.2] text-[#1A1A18]">{heading}</p>
      <p className="mt-2 max-w-[520px] text-[14.5px] leading-[1.5] text-[#3F3E38]">{body}</p>
      <button
        type="button"
        onClick={onAdd}
        className="focus-visible:w9-focus mt-5 flex h-11 cursor-pointer items-center gap-2 rounded-[8px] border border-[#0E6F59] bg-[#0E6F59] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:border-[#0B594A] hover:bg-[#0B594A]"
      >
        {cta}
      </button>
      <p className="mt-3 text-[12.5px] text-[#5C5B53]">{/* placeholder CTA — form project out of scope */}</p>
    </div>
  );
}

const EMPTY_CPY = {
  heading: ["Add your first project.", "Tambah projek pertama anda."],
  headingJournal: ["Add your first entry.", "Tambah entri pertama anda."],
  body: [
    "Projects can be chapters of a long work — Chapter 1, Chapter 2, Chapter 3 — or separate tasks and assignments inside this workspace.",
    "Projek boleh jadi bab bagi kerja panjang — Bab 1, Bab 2, Bab 3 — atau tugasan berasingan di dalam ruang kerja ini.",
  ],
  bodyJournal: [
    "Entries are dated pieces of ongoing work — reflections, notes, or drafts added over time inside this journal.",
    "Entri ialah kerja berterusan bertarikh — refleksi, nota atau draf yang ditambah dari masa ke semasa dalam jurnal ini.",
  ],
} as const;
