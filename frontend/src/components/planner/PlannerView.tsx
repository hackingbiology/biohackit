// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

// The plan of the signed-in person (M05 design 6.6): what to do first, what could not be checked, every
// test, then within how many days tests are grouped, the only thing that can be changed here. All the sentences are built by code from the codes of the API.

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { formatDate } from "@/components/dashboard/marker-format";
import { PlannerGrouping, Trouble } from "@/components/planner/PlannerGrouping";
import { PlannerTable } from "@/components/planner/PlannerTable";
import { StatusText, Why } from "@/components/planner/PlannerWhy";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { fill } from "@/lib/catalog-strings";
import { fetchPlan, isAllOnTime, type Gap, type Plan, type PlanOutcome, type Problem } from "@/lib/planner";
import { gapSentence, plannerStrings, type PlannerText } from "@/lib/planner-strings";
import type { Protocol } from "@/lib/protocols";

const LINK = "inline-flex min-h-11 items-center underline underline-offset-4";

const FIRST = [
  { status: "overdue", icon: "⚠", edge: "border-red-700 dark:border-red-400" },
  { status: "to_do_now", icon: "➜", edge: "border-orange-700 dark:border-orange-400" },
] as const;

function DoFirst({ plan, t }: { plan: Plan; t: PlannerText }) {
  const cards = FIRST.flatMap((look) =>
    plan.items.filter((item) => item.status === look.status).map((item) => ({ ...look, item })),
  );
  if (cards.length === 0) return null;
  return (
    <section aria-labelledby="planner-first" className="space-y-3">
      <h2 id="planner-first" className="text-xl font-semibold">
        {t.first}
      </h2>
      <ul className="space-y-3">
        {cards.map(({ item, status, icon, edge }) => {
          const whyId = `first-${item.analyte.loinc_code}`;
          return (
            <li key={whyId} className={`rounded border-2 border-l-8 p-3 ${edge}`}>
              <h3 className="text-lg font-semibold">{item.analyte.name}</h3>
              <p className="font-semibold">
                <span aria-hidden="true">{icon} </span>
                {t.statuses[status]}
              </p>
              <StatusText item={item} asOf={plan.as_of} whyId={whyId} t={t} />
              <Why item={item} asOf={plan.as_of} id={whyId} t={t} />
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** Where the person can settle the point, if there is such a page. */
function gapLink({ code, interventions, result }: Gap, t: PlannerText): { href: string; label: string } | null {
  if (code === "unconfirmed_result" && result) return { href: `/labs/reports/${result.report}`, label: t.checkIt };
  if (interventions.length === 0) return null;
  const href = `/protocols/${interventions[0].protocol_id}`;
  if (code === "not_linked") return { href, label: t.linkIt };
  return code === "no_phase" ? { href, label: t.declareIt } : null;
}

function Gaps({ plan, t }: { plan: Plan; t: PlannerText }) {
  if (plan.gaps.length === 0) return null;
  return (
    <section aria-labelledby="planner-gaps" className="space-y-3">
      <h2 id="planner-gaps" className="text-xl font-semibold">
        {t.gapsTitle}
      </h2>
      <ul className="list-disc space-y-2 pl-5">
        {plan.gaps.map((gap, n) => {
          const link = gapLink(gap, t);
          return (
            <li key={n}>
              <p id={`gap-${n}`}>{gapSentence(gap, plan, t)}</p>
              {link && (
                <Link href={link.href} aria-describedby={`gap-${n}`} className={LINK}>
                  {link.label}
                </Link>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

interface PlanProps {
  plan: Plan;
  protocols: Protocol[];
  t: PlannerText;
}

/** Why the plan holds no test. */
function NoTest({ plan, protocols, t }: PlanProps) {
  const active = protocols.filter((p) => p.state === "active");
  if (active.length === 0) {
    return (
      <div>
        <p>{t.noActive}</p>
        <Link href="/protocols/new" className={LINK}>
          {t.describe}
        </Link>
      </div>
    );
  }
  if (plan.gaps.some((g) => g.code === "unknown_code")) return <p>{t.nonePlanned}</p>;
  return (
    <div>
      <p>{t.noTest}</p>
      <Link href={active.length === 1 ? `/protocols/${active[0].id}` : "/protocols"} className={LINK}>
        {t.addTest}
      </Link>
    </div>
  );
}

function PlanText({ plan, protocols, t }: PlanProps) {
  return (
    <>
      <p>{fill(t.asOf, { date: formatDate(plan.as_of, t.lang) })}</p>
      <DoFirst plan={plan} t={t} />
      <Gaps plan={plan} t={t} />
      {isAllOnTime(plan) && <p className="font-semibold">{t.allOnTime}</p>}
      {plan.items.length > 0 ? (
        <PlannerTable plan={plan} t={t} />
      ) : (
        <NoTest plan={plan} protocols={protocols} t={t} />
      )}
    </>
  );
}

export function PlannerView() {
  const t = plannerStrings[useBrowserLocale()];
  useDocumentTitle(`${t.title} — biohack.it`);
  const [load, setLoad] = useState<PlanOutcome | { kind: "loading" }>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    let live = true;
    const show = (outcome: PlanOutcome) => {
      if (live) setLoad(outcome);
    };
    fetchPlan().then(show, () => show({ kind: "error" }));
    return () => {
      live = false;
    };
  }, [attempt]);

  function retry() {
    setLoad({ kind: "loading" });
    setAttempt((n) => n + 1);
    // The button goes away: the focus must not be lost with it.
    heading.current?.focus();
  }

  /** The plan on the page stays until the new one is there, and also when it does not come. */
  async function readAgain(): Promise<Problem | null> {
    const outcome = await fetchPlan().catch((): PlanOutcome => ({ kind: "error" }));
    if (outcome.kind !== "ok") return outcome.kind;
    setLoad(outcome);
    return null;
  }

  return (
    <main lang={t.lang} className="mx-auto max-w-5xl space-y-6 break-words p-4 pb-20 sm:p-8">
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-bold">
        {t.title}
      </h1>
      {load.kind === "loading" && <p role="status">{t.loading}</p>}
      {load.kind !== "loading" && load.kind !== "ok" && (
        <Trouble kind={load.kind} failed={t.failed} onRetry={retry} t={t} />
      )}
      {load.kind === "ok" && (
        <>
          <PlanText plan={load.plan} protocols={load.protocols} t={t} />
          <PlannerGrouping readPlan={readAgain} t={t} />
        </>
      )}
    </main>
  );
}
