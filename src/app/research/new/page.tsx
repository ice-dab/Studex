"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useLang } from "@/i18n";
import { useT } from "@/i18n/w12b";
import { ApiError, getHealth, postResearchRun, postResearchStart } from "@/lib/api";
import { clearSession } from "@/lib/auth";
import { ErrorBlock, PageHead, PageShell } from "@/components/v2/PageShell";

const PURPOSES = [
  { value: "assignment", titleKey: "res.purposeAssignment", descKey: "res.purposeAssignmentDesc" },
  { value: "literature_review", titleKey: "res.purposeLit", descKey: "res.purposeLitDesc" },
  { value: "thesis_chapter", titleKey: "res.purposeThesis", descKey: "res.purposeThesisDesc" },
  { value: "presentation", titleKey: "res.purposePresentation", descKey: "res.purposePresentationDesc" },
] as const;

export default function NewResearchPage() {
  const { t } = useLang();
  const x = useT().t;
  const router = useRouter();
  const [purpose, setPurpose] = useState<string>("");
  const [phase, setPhase] = useState<"choose" | "starting" | "running">("choose");
  const [error, setError] = useState<string | null>(null);
  const [topicId, setTopicId] = useState<string | null>(null);

  useEffect(() => {
    getHealth().catch(() => setError(x("new.offline")));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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
      else if (!(err instanceof ApiError)) setError(x("new.offline"));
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
    <PageShell>
      <PageHead eyebrow={x("eyebrow.new")} title={t("res.title")} lead={x("new.lead")} />

      {phase === "choose" && (
        <form onSubmit={start} className="flex flex-col gap-8">
          <fieldset className="flex flex-col gap-3">
            <legend className="v2-eyebrow mb-3">{x("new.step")}</legend>
            <p className="v2-h3 mb-1">{t("res.purposeQ")}</p>
            <div role="radiogroup" aria-label={t("res.purposeQ")} className="grid gap-3 min-[700px]:grid-cols-2">
              {PURPOSES.map((p) => (
                <label key={p.value} className="v2-chip !items-start !px-4 !py-4" data-on={purpose === p.value} style={{ flexDirection: "column", gap: 4 }}>
                  <span className="flex items-center gap-3">
                    <input
                      type="radio"
                      name="purpose"
                      value={p.value}
                      checked={purpose === p.value}
                      onChange={() => setPurpose(p.value)}
                      className="v2-check"
                    />
                    <span className="text-[16px] font-medium">{t(p.titleKey)}</span>
                  </span>
                  <span className="text-[14px] font-normal text-[var(--ink-2)]">{t(p.descKey)}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <section className="v2-card p-5" aria-labelledby="nr-del">
            <h2 id="nr-del" className="v2-eyebrow">{x("new.deliverables")}</h2>
            <ul className="v2-rows mt-3 flex flex-col text-[16px] text-[var(--ink-2)]">
              {["res.del1", "res.del2", "res.del3", "res.del4", "res.del5"].map((k) => (
                <li key={k} className="py-2.5">{t(k)}</li>
              ))}
            </ul>
          </section>

          {error && <ErrorBlock message={error} />}

          <button type="submit" className="v2-btn w-fit" disabled={!purpose}>
            {t("res.start")}
          </button>
        </form>
      )}

      {phase === "starting" && (
        <div role="status" aria-busy="true" className="v2-card flex flex-col gap-3 p-5">
          <span className="v2-skeleton block h-[22px] w-[50%]" />
          <span className="v2-skeleton block h-[11px] w-[30%]" />
          <p className="v2-body">{x("new.starting")}</p>
        </div>
      )}

      {phase === "running" && (
        <div className="v2-card flex flex-col gap-4 p-6">
          <p className="v2-eyebrow">{x("new.runStep")}</p>
          <p role="status" className="v2-h3">{t("res.running")}</p>
          <p className="v2-body">{t("res.runningHint")}</p>
          <button onClick={run} className="v2-btn w-fit">
            {t("res.openResults")}
          </button>
        </div>
      )}
    </PageShell>
  );
}
