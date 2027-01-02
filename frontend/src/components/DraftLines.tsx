// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// The lines of a draft, as text. Nothing here judges a value: no range is compared.

import { validationText } from "@/components/dashboard/marker-format";
import { DraftCorrection, type CorrectionProps } from "@/components/DraftCorrection";
import type { Answers, Draft, DraftLine } from "@/lib/drafts";
import { placeInWords, wordOf, type DraftsText } from "@/lib/drafts-strings";
import { labStrings } from "@/lib/i18n";

export { DRAFT_BUTTON } from "@/components/DraftCorrection";
export const DRAFT_MAIN = "mx-auto max-w-2xl space-y-5 p-4 pb-20 [overflow-wrap:anywhere] sm:p-8";
export const DRAFT_LINK = "inline-flex min-h-11 items-center underline underline-offset-4";
const CARD = "space-y-2 rounded-lg border p-3";

interface Props extends Omit<CorrectionProps, "allowed"> {
  draft: Draft;
  answers: Answers;
  chosen: number[];
  again: number[];
  onChosen: (ids: number[]) => void;
  onAgain: (ids: number[]) => void;
}

/** The place of a report. The name of a result, with its place when the draft holds that name twice; its place when it has none. */
export function lineName(line: DraftLine, draft: Draft, t: DraftsText): string {
  const nameOf = (l: DraftLine) => String(l.values.name || "").trim();
  const reportId = line.kind === "lab_report" ? line.id : line.parent;
  const report = draft.lines.filter((l) => l.kind === "lab_report").findIndex((l) => l.id === reportId);
  if (line.kind === "lab_report") return placeInWords(`lab_reports[${report}]`, t);
  const result = draft.lines.filter((l) => l.parent === line.parent).indexOf(line);
  const place = placeInWords(`lab_reports[${report}].results[${result}]`, t);
  const name = nameOf(line);
  if (!name) return place;
  const same = draft.lines.filter((l) => l.kind === "lab_result" && nameOf(l).toLowerCase() === name.toLowerCase());
  return same.length > 1 ? `${name} (${place})` : name;
}

const stateText = (state: string, t: DraftsText) => t.state.replace("{state}", validationText(state, labStrings[t.lang]));

/** Results already in the record for the marker and day of this line, with another value or unit. */
export function sameDayTexts(line: DraftLine, draft: Draft, answers: Answers, t: DraftsText): string[] {
  return answers.sameDay.filter((row) => row.line === line.id).map((row) => {
    const text = t.sameDay.replace("{value}", () => `${row.value} ${row.unit}`).replace("{name}", () => lineName(line, draft, t));
    return `${text} ${stateText(row.validation_state, t)}`;
  });
}

/** A profile has two units, so its warnings say which one they are about. */
function warningText(kind: DraftLine["kind"], { code, field }: DraftLine["warnings"][number], t: DraftsText): string {
  const text = wordOf(t.codes, code);
  return kind === "profile" ? `${wordOf(t.codes, field)}: ${text}` : text;
}

function Fields({ line, t }: { line: DraftLine; t: DraftsText }) {
  const shown = (name: string, value: string | boolean | null) => {
    if (typeof value === "boolean") return value ? t.yes : t.no;
    return name === "action" && value ? wordOf(t.codes, value) : value || t.notGiven;
  };
  const rows = Object.entries(line.values).map(([name, value]) => [wordOf(t.codes, name), shown(name, value), `${name}-${line.id}`]);
  if (line.origin) rows.push([t.codes.origin, wordOf(t.codes, line.origin)]);
  if (line.kind === "ingredient" || line.kind === "lab_result") {
    rows.push([t.match, (line.substance ?? line.biomarker)?.name ?? t.noMatch]);
  }
  if (line.warnings.length > 0) rows.push([t.toLookAt, line.warnings.map((w) => warningText(line.kind, w, t)).join(" ")]);
  return (
    <dl className="space-y-1">
      {rows.map(([label, text, id]) => (
        <div key={label} id={id}>
          <dt className="inline font-medium">{label}: </dt>
          <dd className="inline">{text}</dd>
        </div>
      ))}
    </dl>
  );
}

function Tick({ id, among, onChange, name, label }: {
  id: number;
  among: number[];
  onChange: (ids: number[]) => void;
  name: "line" | "again";
  label: string;
}) {
  const checked = among.includes(id);
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-3 font-semibold">
      <input
        id={`${name}-${id}`}
        type="checkbox"
        checked={checked}
        onChange={() => onChange(checked ? among.filter((x) => x !== id) : [...among, id])}
        aria-describedby={`value-${id} unit-${id} about-${id}`}
        className="h-6 w-6 shrink-0"
      />
      <span className="min-w-0">{label}</span>
    </label>
  );
}

function ResultLine({ line, draft, answers, chosen, again, onChosen, onAgain, busy, onCorrect, onUnsaved, t }: Props & { line: DraftLine }) {
  const allowed = draft.state === "open" && !line.confirmation;
  const named = (text: string) => text.replace("{name}", () => lineName(line, draft, t));
  const mine = (row: { line: number }) => row.line === line.id;
  const duplicates = answers.duplicates.filter(mine);
  return (
    <li className={CARD}>
      {line.confirmation && <p className="font-semibold">{named(t.inRecord)}</p>}
      {allowed && <Tick id={line.id} among={chosen} onChange={onChosen} name="line" label={named(t.choose)} />}
      <div id={`about-${line.id}`}>
        {answers.blocked.filter(mine).map((row) => <p key={row.code}>{wordOf(t.codes, row.code)}</p>)}
        {duplicates.map((row, i) => (
          <p key={i}>{row.validation_state ? `${t.already} ${stateText(row.validation_state, t)}` : t.twin}</p>
        ))}
        {sameDayTexts(line, draft, answers, t).map((text, i) => <p key={i}>{text}</p>)}
      </div>
      {duplicates.length > 0 && <Tick id={line.id} among={again} onChange={onAgain} name="again" label={named(t.again)} />}
      <Fields line={line} t={t} />
      <DraftCorrection {...{ line, allowed, busy, onCorrect, onUnsaved, t }} name={lineName(line, draft, t)} />
    </li>
  );
}

export function DraftReports(props: Props) {
  const { draft, busy, onCorrect, onUnsaved, t } = props;
  const reports = draft.lines.filter((l) => l.kind === "lab_report");
  return reports.map((report) => {
    const name = lineName(report, draft, t);
    const results = draft.lines.filter((l) => l.parent === report.id);
    const allowed = draft.state === "open" && !results.some((l) => l.confirmation);
    return (
      <section key={report.id} aria-labelledby={`report-${report.id}`} className="space-y-3">
        <h2 id={`report-${report.id}`} className="text-lg font-semibold">{name}</h2>
        <Fields line={report} t={t} />
        <DraftCorrection line={report} {...{ name, allowed, busy, onCorrect, onUnsaved, t }} />
        <ul className="space-y-3">
          {results.map((line) => <ResultLine key={line.id} line={line} {...props} />)}
        </ul>
      </section>
    );
  });
}

/** Products or profile: only to look at (design-drafts.md, section 8). */
export function DraftOthers({ draft, kind, title, t }: { draft: Draft; kind: string; title: string; t: DraftsText }) {
  const lines = draft.lines.filter((l) => l.kind === kind);
  if (lines.length === 0) return null;
  return (
    <section aria-labelledby={kind} className="space-y-3">
      <h2 id={kind} className="text-lg font-semibold">{title}</h2>
      <p className="font-semibold">{t.notYet}</p>
      {lines.map((line) => (
        <div key={line.id} className={CARD}>
          <Fields line={line} t={t} />
          {draft.lines.filter((l) => l.parent === line.id).map((ingredient, i) => (
            <div key={ingredient.id} className="border-l-4 pl-3">
              <h3 className="font-medium">{t.codes.ingredients.replace("{n}", String(i + 1))}</h3>
              <Fields line={ingredient} t={t} />
            </div>
          ))}
        </div>
      ))}
    </section>
  );
}
