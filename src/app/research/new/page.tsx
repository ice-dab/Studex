"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useLang } from "@/i18n";
import { ApiError, postResearchRun, postResearchStart } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { AppShell } from "@/components/AppShell";

const PURPOSES = [
  { value: "assignment", titleKey: "res.purposeAssignment", descKey: "res.purposeAssignmentDesc" },
  { value: "literature_review", titleKey: "res.purposeLit", descKey: "res.purposeLitDesc" },
  { value: "thesis_chapter", titleKey: "res.purposeThesis", descKey: "res.purposeThesisDesc" },
  { value: "presentation", titleKey: "res.purposePresentation", descKey: "res.purposePresentationDesc" },
] as const;

export default function NewResearchPage() {
  const { t } = useLang();
  const router = useRouter();
  const [purpose, setPurpose] = useState<string>("");
  const [phase, setPhase] = useState<"choose" | "starting" | "running">("choose");
  const [error, setError] = useState<string | null>(null);
  const [topicId, setTopicId] = useState<string | null>(null);

  const start = async (e: React.FormEvent) => {
    e.preventDefault();
    setPhase("starting");
    setError(null);
    try {
      const topic = await postResearchStart(purpose);
      setTopicId(topic.id);
      setPhase("running");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      if (err instanceof ApiError && err.status === 400) setError(t("res.errProfile"));
      else setError(t("res.errGeneric"));
      setPhase("choose");
    }
  };

  const run = async () => {
    if (!topicId) return;
    setPhase("running");
    setError(null);
    try {
      await postResearchRun(topicId);
      router.push(`/research/${topicId}`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        clearSession();
        router.replace("/login");
        return;
      }
      if (err instanceof ApiError && err.status === 400) {
        setError(t("res.errProfile"));
        setPhase("choose");
        return;
      }
      // Retrieval may partially fail server-side; the topic page shows whatever real state resulted.
      router.push(`/research/${topicId}`);
    }
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <h1 className="font-serif text-2xl font-bold">{t("res.title")}</h1>

        {phase === "choose" && (
          <form onSubmit={start} className="flex flex-col gap-6">
            <fieldset className="flex flex-col gap-3">
              <legend className="mb-1 font-semibold">{t("res.purposeQ")}</legend>
              <div role="radiogroup" aria-label={t("res.purposeQ")} className="flex flex-col gap-2">
                {PURPOSES.map((p) => (
                  <label
                    key={p.value}
                    className={`flex min-h-[44px] cursor-pointer flex-col gap-1 rounded border p-4 ${
                      purpose === p.value ? "border-teal bg-teal-soft" : "border-ink/30 bg-white"
                    }`}
                  >
                    <span className="flex items-center gap-3">
                      <input
                        type="radio"
                        name="purpose"
                        value={p.value}
                        checked={purpose === p.value}
                        onChange={() => setPurpose(p.value)}
                      />
                      <span className="font-medium">{t(p.titleKey)}</span>
                    </span>
                    <span className="text-sm text-ink/70">{t(p.descKey)}</span>
                  </label>
                ))}
              </div>
            </fieldset>

            <section className="card p-4">
              <h2 className="font-semibold">{t("res.deliverables")}</h2>
              <ul className="mt-2 flex flex-col gap-1 text-sm text-ink/80">
                {["res.del1", "res.del2", "res.del3", "res.del4", "res.del5"].map((k) => (
                  <li key={k}>{t(k)}</li>
                ))}
              </ul>
            </section>

            {error && (
              <p role="alert" className="rounded border border-bad/40 bg-badsoft px-3 py-2 text-bad">
                {error}
              </p>
            )}

            <button type="submit" className="btn-primary w-fit" disabled={!purpose}>
              {t("res.start")}
            </button>
          </form>
        )}

        {phase === "starting" && (
          <p role="status" className="text-sm text-ink/70">
            {t("res.starting")}
          </p>
        )}

        {phase === "running" && (
          <div className="card flex flex-col gap-4 p-6">
            <p role="status" className="text-sm text-ink/70">
              {t("res.running")}
            </p>
            <p className="text-sm text-ink/60">{t("res.runningHint")}</p>
            <button onClick={run} className="btn-primary w-fit">
              {t("res.openResults")}
            </button>
          </div>
        )}
      </div>
    </AppShell>
  );
}
