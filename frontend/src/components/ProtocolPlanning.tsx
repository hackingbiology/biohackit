// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// The planning fields of the protocol form (M05 design 6.1): when a thing is taken, which catalog
// substance it is, the phase, and how often a test is repeated. Nothing is guessed or suggested.

import type { Loaded } from "@/components/ProtocolBits";
import { button, Field, InlineError, input, problemText } from "@/components/ProtocolField";
import type { ProtocolStrings } from "@/lib/i18n";
import {
  PHASES,
  scheduleFor,
  WHENS,
  type InterventionForm,
  type MeasureForm,
  type Problem,
  type When,
} from "@/lib/protocol-form";
import type { Substance } from "@/lib/substances";

/** The catalog as last read, with a way to read it again. */
export type SubstanceList = Loaded<Substance[]> & { retry: () => void };

interface Props<T> {
  n: number;
  row: T;
  t: ProtocolStrings;
  problem: Problem | null;
  change: (patch: Partial<T>) => void;
}

const errorOf = (id: string, problem: Problem | null, t: ProtocolStrings): string | undefined =>
  problem?.field === id ? problemText(problem, t) : undefined;

function Weekdays({ n, row, t, problem, change }: Props<InterventionForm>) {
  const id = (day: number) => `pb-iv-${n}-day-${day}`;
  const error = errorOf(id(1), problem, t);
  const errorId = `pb-iv-${n}-days-error`;
  const toggle = (day: number, on: boolean) =>
    change({ days: on ? [...row.days, day].sort((a, b) => a - b) : row.days.filter((d) => d !== day) });
  return (
    <fieldset className="space-y-1">
      <legend className="font-medium">{t.fieldWeekdays}</legend>
      {t.weekdayNames.map((name, i) => (
        <label key={name} className="flex min-h-11 items-center gap-2">
          <input
            id={id(i + 1)}
            type="checkbox"
            className="h-5 w-5"
            checked={row.days.includes(i + 1)}
            aria-invalid={error !== undefined}
            aria-describedby={error && errorId}
            onChange={(e) => toggle(i + 1, e.target.checked)}
          />
          {name}
        </label>
      ))}
      {error && <InlineError id={errorId} text={error} />}
    </fieldset>
  );
}

function Interval({ n, row, t, problem, change }: Props<InterventionForm>) {
  const everyId = `pb-iv-${n}-every`;
  const firstId = `pb-iv-${n}-first-day`;
  const everyError = errorOf(everyId, problem, t);
  const firstError = errorOf(firstId, problem, t);
  return (
    <>
      <Field id={everyId} label={t.fieldEvery} invalid={everyError !== undefined} error={everyError}>
        {(props) => (
          <input
            {...props}
            type="text"
            inputMode="numeric"
            autoComplete="off"
            value={row.every}
            onChange={(e) => change({ every: e.target.value })}
            className={input}
          />
        )}
      </Field>
      <Field id={firstId} label={t.fieldFirstDay} invalid={firstError !== undefined} error={firstError}>
        {(props) => (
          <input
            {...props}
            type="date"
            value={row.first_day}
            onChange={(e) => change({ first_day: e.target.value })}
            className={input}
          />
        )}
      </Field>
    </>
  );
}

function ScheduleFields(props: Props<InterventionForm>) {
  const { n, row, t, change } = props;
  const words: Record<When, string> = {
    "": t.whenNone,
    daily: t.whenDaily,
    days_of_week: t.whenWeekdays,
    interval: t.whenInterval,
    as_needed: t.whenNeeded,
  };
  return (
    <>
      <Field id={`pb-iv-${n}-when`} label={t.fieldWhen} invalid={false}>
        {(field) => (
          <select
            {...field}
            value={row.when}
            onChange={(e) => change(scheduleFor(e.target.value as When, row))}
            className={input}
          >
            {WHENS.map((w) => (
              <option key={w} value={w}>
                {words[w]}
              </option>
            ))}
          </select>
        )}
      </Field>
      {row.when === "days_of_week" && <Weekdays {...props} />}
      {row.when === "interval" && <Interval {...props} />}
      {row.when !== "" && row.when !== "as_needed" && (
        <Field id={`pb-iv-${n}-times`} label={t.fieldTimes} invalid={false}>
          {(field) => (
            <input
              {...field}
              type="text"
              inputMode="numeric"
              autoComplete="off"
              value={row.times}
              onChange={(e) => change({ times: e.target.value })}
              className={input}
            />
          )}
        </Field>
      )}
    </>
  );
}

/** What there is to say about the catalog; empty when the list is there to choose from. */
function catalogNote({ load, data }: SubstanceList, t: ProtocolStrings): string {
  if (load === "loading") return t.loading;
  if (data === null) return t.substancesFailed;
  return data.length === 0 ? t.substancesEmpty : "";
}

function SubstanceField({
  n,
  row,
  t,
  change,
  substances,
}: Omit<Props<InterventionForm>, "problem"> & { substances: SubstanceList }) {
  const id = `pb-iv-${n}-substance`;
  const rows = substances.data ?? [];
  // A saved link stays chosen while the list is not there, or does not hold it.
  const unlisted = row.substance_id !== "" && !rows.some((s) => String(s.id) === row.substance_id);
  const failed = substances.load !== "loading" && substances.data === null;
  return (
    <div className="space-y-2">
      <Field id={id} label={t.fieldSubstance} hint={t.substanceHint} invalid={false}>
        {(field) => (
          <select
            {...field}
            aria-describedby={`${field["aria-describedby"]} ${id}-note`}
            value={row.substance_id}
            onChange={(e) => change({ substance_id: e.target.value })}
            className={input}
          >
            <option value="">{t.substanceNone}</option>
            {unlisted && <option value={row.substance_id}>{t.substanceSaved.replace("{id}", row.substance_id)}</option>}
            {rows.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        )}
      </Field>
      <p id={`${id}-note`} role="status">
        {catalogNote(substances, t)}
      </p>
      {failed && (
        <button
          type="button"
          onClick={() => {
            // The button goes away when the list arrives, so the focus moves to what stays.
            document.getElementById(id)?.focus();
            substances.retry();
          }}
          className={button}
        >
          {t.substancesRetry}
        </button>
      )}
    </div>
  );
}

export function InterventionPlanning({
  substances,
  ...props
}: Props<InterventionForm> & { substances: SubstanceList }) {
  const { n, row, t, change } = props;
  const phases = { initiation: t.phaseInitiation, titration: t.phaseTitration, maintenance: t.phaseMaintenance };
  return (
    <>
      <ScheduleFields {...props} />
      <SubstanceField n={n} row={row} t={t} change={change} substances={substances} />
      <Field id={`pb-iv-${n}-phase`} label={t.fieldPhase} hint={t.phaseHint} invalid={false}>
        {(field) => (
          <select
            {...field}
            value={row.phase}
            onChange={(e) => change({ phase: e.target.value as InterventionForm["phase"] })}
            className={input}
          >
            <option value="">{t.phaseNone}</option>
            {PHASES.map((p) => (
              <option key={p} value={p}>
                {phases[p]}
              </option>
            ))}
          </select>
        )}
      </Field>
      <p className="text-sm">{t.planningPublic}</p>
    </>
  );
}

export function MeasurePlanning({ n, row, t, problem, change }: Props<MeasureForm>) {
  const id = `pb-ms-${n}-repeat`;
  const error = errorOf(id, problem, t);
  return (
    <>
      <Field id={id} label={t.fieldRepeat} hint={t.repeatHint} invalid={error !== undefined} error={error}>
        {(field) => (
          <input
            {...field}
            type="text"
            inputMode="numeric"
            autoComplete="off"
            value={row.repeat}
            onChange={(e) => change({ repeat: e.target.value })}
            className={input}
          />
        )}
      </Field>
      <label className="flex min-h-11 items-center gap-2">
        <input
          type="checkbox"
          className="h-5 w-5"
          checked={row.optional}
          onChange={(e) => change({ optional: e.target.checked })}
        />
        {t.fieldOptionalTest}
      </label>
    </>
  );
}
