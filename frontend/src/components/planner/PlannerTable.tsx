// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

import { useState, type ReactNode } from "react";
import { formatDate } from "@/components/dashboard/marker-format";
import { StatusText, SUMMARY, Why } from "@/components/planner/PlannerWhy";
import { fill } from "@/lib/catalog-strings";
import { STATUSES, TYPES, type Item, type Plan } from "@/lib/planner";
import { reasonLabel, wordFor, type PlannerText } from "@/lib/planner-strings";

type Filter = { type: string; status: string };
const KNOWN: Record<keyof Filter, readonly string[]> = { type: TYPES, status: STATUSES };

/** What the address asks for; a word it does not know counts as "All". */
function filterInAddress(): Filter {
  const params = new URLSearchParams(window.location.search);
  const read = (key: keyof Filter) => KNOWN[key].find((value) => value === params.get(key)) ?? "";
  return { type: read("type"), status: read("status") };
}

/** The filter, read from the address and written back to it. The table is never in the static HTML. */
function useFilter(): [Filter, (key: keyof Filter, value: string) => void] {
  const [filter, setFilter] = useState<Filter>(filterInAddress);
  const change = (key: keyof Filter, value: string) => {
    const url = new URL(window.location.href);
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
    window.history.replaceState(null, "", url);
    setFilter((old) => ({ ...old, [key]: value }));
  };
  return [filter, change];
}

interface ChoiceProps {
  id: string;
  label: string;
  all: string;
  values: readonly string[];
  words: Record<string, string>;
  value: string;
  onChange: (value: string) => void;
}

function Choice({ id, label, all, values, words, value, onChange }: ChoiceProps) {
  return (
    <div>
      <label htmlFor={id} className="block font-medium">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="min-h-11 rounded border border-slate-500 bg-background px-3 py-2"
      >
        <option value="">{all}</option>
        {values.map((v) => (
          <option key={v} value={v}>
            {words[v]}
          </option>
        ))}
      </select>
    </div>
  );
}

const NO_REASON = { substance: null, as_ingredient: false, intervention: null };

function Later({ item, t }: { item: Item; t: PlannerText }) {
  if (item.projected_dates.length === 0) return null;
  const reasonOf = (code: string) => reasonLabel(item.reasons.find((r) => r.code === code) ?? { ...NO_REASON, code }, t);
  return (
    <details>
      <summary className={SUMMARY}>
        {t.later}
        <span className="sr-only">: {item.analyte.name}</span>
      </summary>
      <p>{t.laterNote}</p>
      <ul className="mt-2 list-disc space-y-1 pl-5">
        {item.projected_dates.map((p) => (
          <li key={p.date}>
            {fill(t.projected, { date: formatDate(p.date, t.lang) })} · {wordFor(t.types, p.type, t)} · {reasonOf(p.reason)}
          </li>
        ))}
      </ul>
    </details>
  );
}

/** Below `lg` a row is a block and each value carries its heading; the roles keep it a table for screen readers. */
function Cell({ label, children }: { label: string; children: ReactNode }) {
  return (
    <td role="cell" className="block py-1 lg:table-cell lg:p-3 lg:align-top">
      <span aria-hidden="true" className="block text-sm font-medium lg:hidden">
        {label}
      </span>
      {children}
    </td>
  );
}

function Rows({ item, plan, t }: { item: Item; plan: Plan; t: PlannerText }) {
  const { analyte, last_result: last } = item;
  const unconfirmed = plan.gaps.some(
    (g) => g.code === "unconfirmed_result" && g.analyte?.loinc_code === analyte.loinc_code,
  );
  const whyId = `row-${analyte.loinc_code}`;
  return (
    <tbody role="rowgroup" className="mb-4 block rounded border border-slate-500 p-3 lg:table-row-group">
      <tr role="row" className="block lg:table-row">
        <th role="rowheader" scope="row" className="block text-left lg:table-cell lg:p-3 lg:align-top">
          <span className="text-lg">{analyte.name}</span>{" "}
          <span className="block text-sm font-normal">LOINC {analyte.loinc_code}</span>
        </th>
        <Cell label={t.filterType}>{item.types.map((type) => wordFor(t.types, type, t)).join(", ")}</Cell>
        <Cell label={t.filterStatus}>
          <p className="font-semibold">{wordFor(t.statuses, item.status, t)}</p>
          <StatusText item={item} asOf={plan.as_of} whyId={whyId} t={t} />
        </Cell>
        <Cell label={t.date}>
          <p>{item.due_on ? formatDate(item.due_on, t.lang) : t.noDate}</p>
          <Later item={item} t={t} />
        </Cell>
        <Cell label={t.last}>
          {last ? formatDate(last.date, t.lang) : t.noLast}
          {last && unconfirmed && ` (${t.notConfirmed})`}
        </Cell>
      </tr>
      <tr role="row" className="block lg:table-row">
        <td role="cell" colSpan={5} className="block lg:table-cell lg:px-3 lg:pb-3">
          <Why item={item} asOf={plan.as_of} id={whyId} t={t} />
        </td>
      </tr>
    </tbody>
  );
}

export function PlannerTable({ plan, t }: { plan: Plan; t: PlannerText }) {
  const [filter, change] = useFilter();
  const shown = plan.items.filter(
    (item) => (!filter.type || item.types.includes(filter.type)) && (!filter.status || item.status === filter.status),
  );
  const count = fill(t.shown, { n: shown.length, total: plan.items.length });
  const choice = (key: keyof Filter, label: string, words: Record<string, string>) => (
    <Choice
      id={`planner-${key}`}
      label={label}
      all={t.all}
      values={KNOWN[key]}
      words={words}
      value={filter[key]}
      onChange={(value) => change(key, value)}
    />
  );
  return (
    <section aria-labelledby="planner-tests" className="space-y-4">
      <h2 id="planner-tests" className="text-xl font-semibold">
        {t.tableTitle}
      </h2>
      <div className="flex flex-wrap gap-4">
        {choice("type", t.filterType, t.types)}
        {choice("status", t.filterStatus, t.statuses)}
      </div>
      <p role="status">{shown.length === 0 ? t.noMatch : count}</p>
      {shown.length > 0 && (
        <table role="table" className="block w-full border-collapse lg:table">
          <caption className="sr-only">{t.tableTitle}</caption>
          <thead role="rowgroup" className="sr-only lg:not-sr-only">
            <tr role="row">
              {[t.marker, t.filterType, t.filterStatus, t.date, t.last].map((heading) => (
                <th key={heading} role="columnheader" scope="col" className="text-left lg:p-3">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          {shown.map((item) => (
            <Rows key={item.analyte.loinc_code} item={item} plan={plan} t={t} />
          ))}
        </table>
      )}
    </section>
  );
}
