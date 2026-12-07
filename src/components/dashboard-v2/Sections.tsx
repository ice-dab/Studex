// RUN_ID=213c3166-a8ed-4d02-98da-b91c5edc52a3
"use client";
/* Sections konten dashboard per spec §5.4 (Welcome), §5.5 (Your workspaces),
   §5.6 (Recent research), §5.7 (status badge), §7 (skeleton/error/scroll-reveal).
   Data dari GET /api/dashboard via useDashboard() di DashboardApp. */

import Link from "next/link";
import { COPY, pick, type Lang } from "./i18n";
import { eyebrowDate, relDate, statusKind, useReveal, type DashData, type DashProject } from "./shared";
import { wsTypeLabel } from "./wsTypeLabel";

// ---- §5.4 Welcome ----
export function Welcome({ lang, firstName, nameIsEmailDerived, loading }: { lang: Lang; firstName: string | null; nameIsEmailDerived?: boolean; loading: boolean }) {
  const name = firstName ?? "there";
  // QA-030: nama turunan email (belum ada display_name/name) -> sapaan netral.
  const title = nameIsEmailDerived
    ? pick(lang, COPY.welcome.title).replace(", {name}.", ".").replace(", {name}", "")
    : pick(lang, COPY.welcome.title).replace("{name}", name);
  return (
    <section aria-labelledby="welcome-h">
      {/* QA-030: greeting tanpa email local-part — bila nama turunan email (belum
          ada display_name / name), sapaan netral, bukan "fe-full-1796448507". */}
      <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#5C5B53]">{eyebrowDate(new Date(), lang)}</p>
      <h1 id="welcome-h" className="w9-h1 mt-2.5 mb-2 font-serif text-[36px] leading-[1.08] tracking-[-0.02em] text-[#1A1A18] min-[900px]:text-[48px]">
        {loading ? <span className="v2-skeleton block h-[48px] w-[420px] max-w-full" /> : title}
        {loading && <span className="sr-only">Loading</span>}
      </h1>
      <p className="max-w-[560px] text-[16px] leading-[1.5] text-[#3F3E38]">
        {loading ? <span className="v2-skeleton block h-[24px] w-[380px] max-w-full" /> : pick(lang, COPY.welcome.lead)}
      </p>
    </section>
  );
}

// ---- §5.5 Your workspaces ----
export function YourWorkspaces({ lang, data, state, onRetry, creating, onNew, onNewProject }: {
  lang: Lang;
  data: DashData | null;
  state: "loading" | "ok" | "error";
  onRetry: () => void;
  creating: boolean;
  onNew: () => void;
  onNewProject?: () => void;
}) {
  const revealRef = useReveal();
  const visible = data ? data.workspaces.slice(0, 3) : [];
  return (
    <section ref={revealRef.ref} id="workspaces" data-reveal aria-labelledby="ws-h" className="w9-reveal">
      {/* wl-20261206-owl: id anchor — dashboard#workspaces scroll dari "View all" / eksternal. */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="ws-h" className="font-serif text-[28px] leading-[1.2] tracking-[-0.01em] text-[#1A1A18]">{pick(lang, COPY.ws.title)}</h2>
        <div className="flex items-center gap-5">
          {onNewProject && (
            <button
              type="button"
              onClick={onNewProject}
              className="inline-flex min-h-[44px] cursor-pointer items-center text-[13.5px] font-medium text-[#0E6F59] underline-offset-2 hover:underline focus-visible:w9-focus"
            >
              {pick(lang, COPY.ws.newProject)}
            </button>
          )}
          <button
            type="button"
            onClick={onNew}
            disabled={creating}
            className="inline-flex min-h-[44px] cursor-pointer items-center text-[13.5px] font-medium text-[#0E6F59] underline-offset-2 hover:underline focus-visible:w9-focus disabled:opacity-60"
          >
            {creating ? pick(lang, COPY.misc.loading) : pick(lang, COPY.ws.new)}
          </button>
          <Link href="/workspace" className="inline-flex min-h-[44px] items-center text-[13.5px] font-medium text-[#0E6F59] underline-offset-2 hover:underline focus-visible:w9-focus">
            {pick(lang, COPY.ws.viewall)}
          </Link>
        </div>
      </div>

      {state === "loading" && (
        <div role="status" aria-busy="true" className="mt-5 grid grid-cols-2 gap-4 min-[1025px]:grid-cols-3">
          {Array.from({ length: 3 }, (_, i) => (
            <div key={i} className="flex flex-col gap-3.5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] p-5">
              <span className="w9-skeleton block h-[11px] w-[72px]" />
              <span className="w9-skeleton block h-[26px] w-[80%]" />
              <span className="w9-skeleton mt-auto block h-[12px] w-[60%]" />
              <span className="sr-only">Loading</span>
            </div>
          ))}
        </div>
      )}

      {state === "error" && <ErrorCard lang={lang} onRetry={onRetry} />}

      {state === "ok" && data && visible.length === 0 && (
        <div className="mt-5 grid grid-cols-1 gap-4 min-[600px]:grid-cols-2 min-[1025px]:grid-cols-3">
          <div className="flex flex-col items-start gap-4 rounded-[12px] border border-dashed border-[#B9B7AB] bg-[#FFFFFF]/40 p-5 min-[1025px]:col-span-3">
            <p className="font-serif text-[22px] leading-[1.2] text-[#1A1A18]">{pick(lang, COPY.empty.ws)}</p>
            <button type="button" onClick={onNew} disabled={creating} className="flex h-11 cursor-pointer items-center gap-2 rounded-[8px] border border-[#0E6F59] bg-[#0E6F59] px-3.5 text-[13.5px] font-medium text-white transition-colors duration-[120ms] hover:border-[#0B594A] hover:bg-[#0B594A] focus-visible:w9-focus disabled:opacity-60">
              {pick(lang, COPY.ws.new).replace("+ ", "")}
            </button>
          </div>
        </div>
      )}

      {state === "ok" && visible.length > 0 && (
        <ul className="mt-5 grid grid-cols-1 gap-4 min-[600px]:grid-cols-2 min-[1025px]:grid-cols-3">
          {visible.map((w) => (
            <li key={w.id}>
              <Link
                href={`/workspace/${w.id}`}
                className="flex h-full min-h-[120px] flex-col gap-3.5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] p-5 text-inherit no-underline transition-colors duration-[120ms] hover:border-[#1A1A18] focus-visible:w9-focus"
              >
                <span className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#5C5B53]">{wsTypeLabel(w.type, lang) ?? "Workspace"}</span>
                <span className="font-serif text-[22px] leading-[1.2] text-[#1A1A18]">{w.name}</span>
                <span className="mt-auto font-mono text-[12px] text-[#5C5B53]">
                  {pick(lang, COPY.ws.meta).replace("{n}", String(w.project_count)).replace("{date}", relDate(w.updated_at, lang))}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

// ---- §5.6 Recent research ----
const BADGE_STYLE: Record<string, string> = {
  ok: "bg-[#EAF4F0] text-[#0E6F59] border-[#9CCBBE]",
  warn: "bg-[#FBF3DF] text-[#8A5A00] border-[#E3C98A]",
  bad: "bg-[#FBECEA] text-[#A3291F] border-[#E2A9A3]",
  idle: "bg-[#F0EFE8] text-[#4A4940] border-[#CFCDC2]",
};

export function statusLabel(status: string | null, lang: Lang): string {
  if (status === "verified") return pick(lang, COPY.status.verified);
  if (status === "completed") return pick(lang, COPY.status.completed);
  if (status === "in_review") return pick(lang, COPY.status.review);
  if (status === "needs_check") return pick(lang, COPY.status.check);
  return pick(lang, COPY.status.draft); // null -> "Draft"
}

export function StatusBadge({ status, lang }: { status: string | null; lang: Lang }) {
  const kind = statusKind(status);
  return (
    <span className={`inline-flex w-fit items-center gap-1.5 whitespace-nowrap rounded-[99px] border px-[9px] py-[3px] font-mono text-[11px] uppercase tracking-[0.06em] ${BADGE_STYLE[kind]}`}>
      <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-current" />
      {statusLabel(status, lang)}
    </span>
  );
}

function projectHref(p: DashProject): string {
  return `/workspace/${p.workspace_id}/project/${p.id}`;
}

export function RecentResearch({ lang, data, state, onRetry }: {
  lang: Lang;
  data: DashData | null;
  state: "loading" | "ok" | "error";
  onRetry: () => void;
}) {
  const revealRef = useReveal();
  const rows = data ? data.recent_projects.slice(0, 5) : [];
  return (
    <section ref={revealRef.ref} data-reveal aria-labelledby="recent-h" className="w9-reveal">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="recent-h" className="font-serif text-[28px] leading-[1.2] tracking-[-0.01em] text-[#1A1A18]">{pick(lang, COPY.recent.title)}</h2>
        <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#5C5B53]">{pick(lang, COPY.recent.eyebrow)}</p>
      </div>

      {state === "loading" && (
        <div role="status" aria-busy="true" className="mt-5 overflow-hidden rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF]">
          {Array.from({ length: 5 }, (_, i) => (
            <div key={i} className={`flex flex-wrap items-center gap-x-6 gap-y-2 px-5 py-4 ${i > 0 ? "border-t border-[#E6E4DA]" : ""}`}>
              <span className="flex w-full min-[600px]:w-auto min-[600px]:flex-[3_1_280px] flex-col gap-2">
                <span className="w9-skeleton block h-[22px] w-[70%]" />
                <span className="w9-skeleton block h-[11px] w-[45%]" />
              </span>
              <span className="w9-skeleton block h-[11px] w-full min-[600px]:w-auto min-[600px]:flex-[2_1_200px]" />
              <span className="w9-skeleton block h-[22px] w-[110px] rounded-[99px]" />
              <span className="sr-only">Loading</span>
            </div>
          ))}
        </div>
      )}

      {state === "error" && <ErrorCard lang={lang} onRetry={onRetry} />}

      {state === "ok" && data && rows.length === 0 && (
        <div className="mt-5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] px-5 py-6">
          <p className="font-serif text-[22px] leading-[1.2] text-[#1A1A18]">{pick(lang, COPY.empty.recent)}</p>
          <p className="mt-1.5 text-[14px] leading-[1.45] text-[#3F3E38]">
            {lang === "en" ? "Projects you open will show up here." : "Projek yang anda buka akan muncul di sini."}
            {/* w11: link /research/new lama dihapus (nav sekarang buka modal); teks saja */}
          </p>
        </div>
      )}

      {state === "ok" && rows.length > 0 && (
        <div className="mt-5 overflow-hidden rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF]">
          <div className="hidden gap-x-6 py-3 px-5 max-[599px]:hidden min-[600px]:flex">
            <span className="w9-eyebrow min-[600px]:flex-[3_1_280px]">{pick(lang, COPY.recent.col.project)}</span>
            <span className="w9-eyebrow w-full min-[600px]:w-auto min-[600px]:flex-[2_1_200px]">{pick(lang, COPY.recent.col.purpose)}</span>
            <span className="w9-eyebrow min-[600px]:flex-[0_0_120px]">{pick(lang, COPY.recent.col.status)}</span>
          </div>
          <ul>
            {rows.map((p, i) => (
              <li key={p.id}>
                <Link
                  href={projectHref(p)}
                  className={`flex flex-wrap items-center gap-x-6 gap-y-2 px-5 py-4 no-underline transition-colors duration-[120ms] hover:bg-[#ECEBE4] focus-visible:w9-focus ${i > 0 ? "border-t border-[#E6E4DA]" : ""}`}
                >
                  <span className="min-w-0 min-[600px]:flex-[3_1_280px]">
                    <span className="block font-serif text-[18px] leading-[1.3] text-[#1A1A18]">{p.name}</span>
                    <span className="mt-1 block font-mono text-[11px] text-[#5C5B53]">
                      {p.workspace_name} · {relDate(p.last_opened_at ?? p.updated_at, lang)}
                    </span>
                  </span>
                  <span className="min-w-0 min-[600px]:flex-[2_1_200px]">
                    {/* ponytail: label kolom hanya muncul <600px — upgrade: tabel semantic bila butuh sort */}
                    <span className="w9-eyebrow mb-1 block min-[600px]:hidden">{pick(lang, COPY.recent.col.purpose)}</span>
                    <span className="w9-clamp2 block text-[14px] leading-[1.45] text-[#3F3E38]">{p.purpose ?? "—"}</span>
                  </span>
                  <span className="min-[600px]:flex-[0_0_120px]">
                    <span className="w9-eyebrow mb-1 block min-[600px]:hidden">{pick(lang, COPY.recent.col.status)}</span>
                    <StatusBadge status={p.status} lang={lang} />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

// ---- §7 error per-section ----
export function ErrorCard({ lang, onRetry }: { lang: Lang; onRetry: () => void }) {
  return (
    <div role="alert" className="mt-5 rounded-[12px] border border-[#DCDAD0] bg-[#FFFFFF] p-5">
      <p className="font-serif text-[22px] leading-[1.2] text-[#1A1A18]">{pick(lang, COPY.misc.errorTitle)}</p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-4 flex h-11 cursor-pointer items-center rounded-[8px] border border-[#1A1A18] bg-[#FFFFFF] px-3.5 text-[13.5px] font-medium text-[#1A1A18] transition-colors duration-[120ms] hover:bg-[#ECEBE4] focus-visible:w9-focus"
      >
        {pick(lang, COPY.misc.tryAgain)}
      </button>
    </div>
  );
}
