// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

import { formatDate } from "@/components/dashboard/marker-format";
import { fill } from "@/lib/catalog-strings";
import { daysBetween, REFERENCE_AREAS, webAddress, type Cited, type Item, type Plan, type Reason } from "@/lib/planner";
import {
  areaNames, countedText, leading, preparationLabel, reasonLabel, statusSentence, wordFor, type PlannerText,
} from "@/lib/planner-strings";

export const SUMMARY = "min-h-11 cursor-pointer py-2.5 font-medium underline underline-offset-4";

function originText({ origin, origin_tool }: Cited, t: PlannerText): string {
  return fill(wordFor({ person: t.byPerson, ai: t.byAi }, origin, t), { tool: origin_tool ?? "" });
}

/** The quotation, the source, who proposed it and the review. Stored text is shown as plain text. */
function Evidence({ row, t, fixed }: { row: Cited; t: PlannerText; fixed: boolean }) {
  const { source, review } = row;
  const href = webAddress(source.url);
  return (
    <>
      <p>{t.quote}</p>
      <blockquote className="border-l-4 border-slate-500 pl-3">{row.quote}</blockquote>
      <p>
        {t.source}{" "}
        {href ? (
          <a href={href} rel="noopener noreferrer" className="inline-flex min-h-11 items-center underline">
            {source.name}
          </a>
        ) : (
          source.name
        )}
      </p>
      <p>
        {source.version && `${fill(t.sourceVersion, { version: source.version })} `}
        {fill(t.sourceRead, { date: formatDate(source.retrieved_on, t.lang), licence: source.licence })}
      </p>
      <p>{originText(row, t)}</p>
      <p>
        {fixed && `${t.fixedRule} `}
        {fill(t.reviewed, { tool: review.tool, date: formatDate(review.reviewed_on, t.lang), text: review.text })}
      </p>
      <p>{wordFor({ confirmed: t.confirmed, contested: t.contested }, review.verdict, t)}</p>
      {review.resolved_by && review.resolved_on && (
        <p>{fill(t.resolved, { name: review.resolved_by, date: formatDate(review.resolved_on, t.lang) })}</p>
      )}
    </>
  );
}

function intervalText(reason: Reason, t: PlannerText): string {
  if (reason.interval_days === null) return reason.code === "baseline" ? t.askedOnce : t.noInterval;
  const interval = countedText("interval", reason.interval_days, t);
  return reason.gives_interval ? interval : `${interval} ${t.otherInterval}`;
}

/**
 * Both reasons are about one subject, as the plan counts it: a substance in an intervention, the Safety Core,
 * or one declared test. Two declared tests of a marker have different positions, so they stay apart.
 */
const subjectOf = ({ code, protocol, measure_position, intervention, substance }: Reason): string =>
  JSON.stringify([code, protocol?.id, measure_position, intervention?.protocol_id, intervention?.position, substance?.id]);
const sameUse = (a: Reason, b: Reason): boolean => subjectOf(a) === subjectOf(b);

const areaOf = (reason: Reason): string => reason.rule?.area ?? "";

/** Rows with the same key together, both in the order of their first row. */
function together(reasons: Reason[], key: (reason: Reason) => string): Reason[][] {
  const groups = new Map<string, Reason[]>();
  for (const reason of reasons) groups.set(key(reason), [...(groups.get(key(reason)) ?? []), reason]);
  return [...groups.values()];
}

/** This reason has no date only because another one gives the interval: the date stands there (Q3760). */
const datedByAnother = (reason: Reason, { reasons }: Item): boolean =>
  reason.status === "no_date" &&
  !reason.gives_interval &&
  reasons.some((other) => other.gives_interval && sameUse(other, reason));

function ReasonText({ reason, item, asOf, t }: { reason: Reason; item: Item; asOf: string; t: PlannerText }) {
  return (
    <>
      <p className="font-semibold">
        {reasonLabel(reason, t)}
        {reason.optional && ` · ${t.types.optional}`}
      </p>
      {!datedByAnother(reason, item) && <p>{statusSentence(reason, item, asOf, t)}</p>}
      {reason.protocol && <p>{fill(t.inProtocol, { protocol: reason.protocol.title })}</p>}
      <p>{intervalText(reason, t)}</p>
      {reason.rule && (
        <>
          <p>{fill(t.ruleReason, { text: reason.rule.reason })}</p>
          <Evidence row={reason.rule} t={t} fixed />
        </>
      )}
    </>
  );
}

/** Where the date of the test comes from, when the areas of one use give different intervals. */
function dateText(use: Reason[], { due_on, last_result: last }: Item, t: PlannerText): string {
  const dating = use.filter((r) => r.gives_interval && r.due_on === due_on);
  if (!due_on || dating.length === 0) return t.dateElsewhere;
  const counted = dating.filter((r) => last && daysBetween(last.date, due_on) === r.interval_days);
  return counted.length > 0 ? fill(t.dateFrom, { areas: areaNames(counted.map(areaOf), t) }) : t.dateIsStart;
}

/** Says when the areas of one use do not give the same interval. Nothing is averaged or chosen. */
function DifferentIntervals({ use, areas, item, t }: { use: Reason[]; areas: Reason[][]; item: Item; t: PlannerText }) {
  const intervals = areas.map((rows) => rows.find((r) => r.gives_interval)?.interval_days ?? null);
  if (new Set(intervals).size < 2) return null;
  return (
    <p>
      {t.areasDiffer} {dateText(use, item, t)}
    </p>
  );
}

/**
 * The reference areas with no rule among all the reasons of the test. When the age or the sex of the person is
 * not known, a rule may have been left out only for that, so the page does not say that none applies (Q4173).
 */
function AreasWithoutRule({ item, plan, t }: { item: Item; plan: Plan; t: PlannerText }) {
  const without = REFERENCE_AREAS.filter((area) => !item.reasons.some((r) => areaOf(r) === area));
  if (without.length === 0 || !item.reasons.some((r) => r.rule)) return null;
  const undecided = plan.gaps.some((g) => g.code === "missing_profile_field");
  return (
    <div className="mt-4 space-y-2">
      {without.map((area) => (
        <p key={area}>{fill(undecided ? t.areaRuleUndecided : t.noAreaRule, { area: t.areas[area] })}</p>
      ))}
    </div>
  );
}

/** One use of a test: for stored rules, one block for each area. */
function Use({ use, item, asOf, t }: { use: Reason[]; item: Item; asOf: string; t: PlannerText }) {
  const areas = together(use, areaOf);
  return (
    <>
      <ul className="space-y-4">
        {areas.map((rows) => (
          <li key={areaOf(rows[0])} className="space-y-1">
            {rows.map((reason, n) => (
              <ReasonText key={n} reason={reason} item={item} asOf={asOf} t={t} />
            ))}
          </li>
        ))}
      </ul>
      {use[0].rule && <DifferentIntervals use={use} areas={areas} item={item} t={t} />}
    </>
  );
}

/** Every reason of a test, then its preparation. `id` is that of the use whose first reason gives the status. */
export function Why({ item, plan, id, t }: { item: Item; plan: Plan; id: string; t: PlannerText }) {
  return (
    <details>
      <summary className={SUMMARY}>
        {t.why}
        <span className="sr-only">: {item.analyte.name}</span>
      </summary>
      <ul className="space-y-4">
        {together(item.reasons, subjectOf).map((use, n) => (
          <li key={n} id={n === 0 ? id : undefined} tabIndex={n === 0 ? -1 : undefined} className="space-y-2">
            <Use use={use} item={item} asOf={plan.as_of} t={t} />
          </li>
        ))}
      </ul>
      <AreasWithoutRule item={item} plan={plan} t={t} />
      <p className="mt-4 font-semibold">{t.preparation}</p>
      {item.requirements.length === 0 ? (
        <p>{t.noPreparation}</p>
      ) : (
        <ul className="space-y-4">
          {item.requirements.map((r, n) => (
            <li key={n} className="space-y-1">
              <p className="font-medium">{preparationLabel(r, t)}</p>
              <p>{r.text}</p>
              <Evidence row={r} t={t} fixed={false} />
            </li>
          ))}
        </ul>
      )}
    </details>
  );
}

/** Opens the reason before the browser goes to it. */
function openReason(id: string) {
  const reason = document.getElementById(id);
  const details = reason?.closest("details");
  if (details) details.open = true;
  reason?.focus();
}

/** The sentence of a test; an overdue one that rests on a stored rule leads to that rule. */
export function StatusText({ item, asOf, whyId, t }: { item: Item; asOf: string; whyId: string; t: PlannerText }) {
  const reason = leading(item);
  return (
    <>
      <p>{statusSentence(reason, item, asOf, t)}</p>
      {reason.status === "overdue" && reason.rule && (
        <a href={`#${whyId}`} onClick={() => openReason(whyId)} className="inline-flex min-h-11 items-center underline">
          {t.fixedLink}
        </a>
      )}
    </>
  );
}
