"use client";
/* PageShell v2 — shell halaman non-dashboard: pakai Sidebar/TopBar/MobileDrawer/NewWorkspaceModal
   dashboard-v2 apa adanya (tidak diduplikasi). Auth guard = pola AppShell lama.
   Header root disembunyikan untuk path batch A (components/Header.tsx). */

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useLang } from "@/i18n";
import { useAuth, clearSession } from "@/lib/auth";
import { MobileDrawer, Sidebar } from "@/components/dashboard-v2/Sidebar";
import { TopBar } from "@/components/dashboard-v2/TopBar";
import { NewWorkspaceModal } from "@/components/dashboard-v2/NewWorkspaceModal";
import { useDashboard } from "@/components/dashboard-v2/shared";
import type { Lang as V2Lang } from "@/components/dashboard-v2/i18n";

export function PageShell({ children }: { children: ReactNode }) {
  const { lang, setLang, t } = useLang();
  const { token, ready } = useAuth();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const { state, data, unauthorized } = useDashboard();
  const v2Lang: V2Lang = lang === "ms" ? "bm" : "en";

  useEffect(() => {
    if (ready && !token) router.replace("/login");
  }, [ready, token, router]);
  useEffect(() => {
    if (unauthorized) {
      clearSession();
      router.replace("/login");
    }
  }, [unauthorized, router]);
  // <html lang> ikut toggle (spec §8)
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  if (!ready || !token) {
    return (
      <p role="status" className="py-16 text-center text-[#5C5B53]">
        {t("common.loading")}
      </p>
    );
  }

  const toDash = () => router.push("/dashboard");
  const openModal = () => {
    setMenuOpen(false);
    setModalOpen(true);
  };
  const user = data?.user ?? null;
  const common = { lang: v2Lang, user, userReady: state === "ok", view: "dashboard" as const, onView: toDash, onNewWorkspace: openModal };

  return (
    <div className="v2-shell bg-[#F6F5F0] text-[#1A1A18]">
      <a
        href="#v2-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-[6px] focus:border focus:border-[#0E6F59] focus:bg-[#FFFFFF] focus:px-4 focus:py-2 focus:text-[14px] focus:font-medium focus:text-[#1A1A18]"
      >
        {lang === "en" ? "Skip to main content" : "Langkau ke kandungan utama"}
      </a>
      <MobileDrawer open={menuOpen} onClose={() => setMenuOpen(false)} {...common} />
      <div className="flex min-h-screen">
        <Sidebar {...common} />
        <div className="flex min-w-0 flex-[999_1_560px] flex-col">
          <TopBar lang={v2Lang} onLang={(l) => setLang(l === "bm" ? "ms" : "en")} onMenu={() => setMenuOpen(true)} onAdd={openModal} />
          <main id="v2-main" className="flex-1">
            <div className="mx-auto flex max-w-[1080px] flex-col gap-10 px-5 py-10 min-[600px]:px-8 min-[900px]:px-10">{children}</div>
          </main>
        </div>
      </div>
      <NewWorkspaceModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={(ws) => router.push(`/workspace/${ws.id}`)}
        lang={v2Lang}
        existingTitles={(data?.workspaces ?? []).map((w) => w.name)}
      />
    </div>
  );
}

/** Heading blok halaman: eyebrow mono + H1 Newsreader + lead opsional. */
export function PageHead({ eyebrow, title, lead, actions }: { eyebrow: string; title: string; lead?: string; actions?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <p className="v2-eyebrow">{eyebrow}</p>
        <h1 className="v2-h1 mb-2 mt-2.5">{title}</h1>
        {lead && <p className="v2-lead">{lead}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </header>
  );
}

export function SkeletonRows({ n = 4, label }: { n?: number; label: string }) {
  return (
    <div role="status" aria-busy="true" className="v2-card v2-rows overflow-hidden">
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="flex flex-col gap-2 px-5 py-4">
          <span className="v2-skeleton block h-[22px] w-[60%]" />
          <span className="v2-skeleton block h-[11px] w-[40%]" />
        </div>
      ))}
      <span className="sr-only">{label}</span>
    </div>
  );
}

export function ErrorBlock({ message, onRetry, retryLabel }: { message: string; onRetry?: () => void; retryLabel?: string }) {
  return (
    <div role="alert" className="v2-error px-5 py-4">
      <p className="text-[14px]">{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="v2-btn-secondary mt-3">
          {retryLabel}
        </button>
      )}
    </div>
  );
}
