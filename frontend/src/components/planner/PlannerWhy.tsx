// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

import { formatDate } from "@/components/dashboard/marker-format";
import { fill } from "@/lib/catalog-strings";
import { webAddress, type Cited, type Item, type Reason } from "@/lib/planner";
import {
  countedText, leading, preparationLabel, reasonLabel, statusSentence, wordFor, type PlannerText,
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
const sameUse = (a: Reason, b: Reason): boolean =>
  a.code === b.code &&
  a.protocol?.id === b.protocol?.id &&
  a.measure_position === b.measure_position &&
  a.intervention?.protocol_id === b.intervention?.protocol_id &&
  a.intervention?.position === b.intervention?.position &&
  a.substance?.id === b.substance?.id;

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

/** Every reason of a test, then its preparation. `id` is that of the first reason, which gives the status. */
export function Why({ item, asOf, id, t }: { item: Item; asOf: string; id: string; t: PlannerText }) {
  return (
    <details>
      <summary className={SUMMARY}>
        {t.why}
        <span className="sr-only">: {item.analyte.name}</span>
      </summary>
      <ul className="space-y-4">
        {item.reasons.map((reason, n) => (
          <li key={n} id={n === 0 ? id : undefined} tabIndex={n === 0 ? -1 : undefined} className="space-y-1">
            <ReasonText reason={reason} item={item} asOf={asOf} t={t} />
          </li>
        ))}
      </ul>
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
