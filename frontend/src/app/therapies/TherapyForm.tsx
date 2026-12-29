// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import type { Cadence, Mode } from "@/lib/exercise";
import { MODES } from "@/lib/exercise";
import type { TherapiesStrings } from "@/lib/i18n";
import { createTherapy, type TherapyType, type ValueRow } from "@/lib/therapies";
import { fieldClass } from "./fields";

interface Typed {
  value: string;
  unit: string;
}

/** A whole number is sent as a number; any other text is sent as typed so the API refuses it in words. */
const numberOrText = (text: string): number | string => (/^\d+$/.test(text.trim()) ? Number(text) : text.trim());

/**
 * Only the entered values are sent, each with the unit the user typed. A value without a unit is never sent:
 * the form blocks it. A parameter left empty stores nothing, and no value is ever filled in.
 */
function valuesOf(type: TherapyType, typed: Typed[]): ValueRow[] {
  return type.parameters.flatMap((p, i) =>
    typed[i]?.value.trim() ? [{ parameter: p.name, value: typed[i].value.trim(), unit: typed[i].unit.trim() }] : [],
  );
}

/** Index of the first parameter that has a value but no unit, or -1. */
const firstMissingUnit = (type: TherapyType, typed: Typed[]): number =>
  type.parameters.findIndex((_, i) => typed[i]?.value.trim() && !typed[i].unit.trim());

/** Set up a therapy of one of the user's types: cadence, start date and, per parameter, a value with its unit. */
export function TherapyForm({
  t,
  types,
  onAdded,
}: {
  t: TherapiesStrings;
  types: TherapyType[];
  onAdded: () => Promise<void>;
}) {
  const [typeId, setTypeId] = useState("");
  const [typed, setTyped] = useState<Typed[]>([]);
  const [mode, setMode] = useState<Mode | "">("");
  const [times, setTimes] = useState("1");
  const [days, setDays] = useState<number[]>([]);
  const [interval, setInterval] = useState("");
  const [start, setStart] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [done, setDone] = useState(false);
  const [badUnit, setBadUnit] = useState(-1);

  if (types.length === 0) return <p>{t.needType}</p>;
  const type = types.find((x) => String(x.id) === typeId);

  const pickType = (id: string) => {
    setTypeId(id);
    const next = types.find((x) => String(x.id) === id);
    setTyped((next?.parameters ?? []).map(() => ({ value: "", unit: "" })));
    setDone(false);
    setBadUnit(-1);
    setProblem("");
  };
  const editTyped = (i: number, change: Partial<Typed>) => {
    setTyped(typed.map((x, at) => (at === i ? { ...x, ...change } : x)));
    if (i === badUnit && change.unit?.trim()) {
      setBadUnit(-1);
      setProblem("");
    }
  };

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setProblem("");
    setDone(false);
    setBadUnit(-1);
    if (!type) return setProblem(t.chooseType);
    if (mode === "") return setProblem(t.needMode);
    if (mode === "days_of_week" && days.length === 0) return setProblem(t.needDays);
    if (!start) return setProblem(t.needStart);
    const missing = firstMissingUnit(type, typed);
    if (missing >= 0) {
      setBadUnit(missing);
      setProblem(`${t.needUnitFor} ${type.parameters[missing].name}.`);
      document.getElementById(`therapy-unit-${missing}`)?.focus();
      return;
    }
    const values = valuesOf(type, typed);
    const cadence: Cadence = {
      mode,
      times_per_day: numberOrText(times),
      days_of_week: mode === "days_of_week" ? days : null,
      interval_days: mode === "interval" ? numberOrText(interval) : null,
    };
    setBusy(true);
    try {
      const res = await createTherapy({ therapy_type: type.id, cadence, start_date: start, values });
      if (res.data) {
        pickType("");
        setDone(true);
        await onAdded();
      } else setProblem(res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <div className="space-y-1">
        <label htmlFor="therapy-type" className="block text-sm font-medium">
          {t.therapyType}
        </label>
        <select id="therapy-type" value={typeId} onChange={(e) => pickType(e.target.value)} className={fieldClass}>
          <option value="">{t.chooseType}</option>
          {types.map((x) => (
            <option key={x.id} value={x.id}>
              {x.name}
            </option>
          ))}
        </select>
      </div>
      <div className="space-y-1">
        <label htmlFor="therapy-mode" className="block text-sm font-medium">
          {t.cadenceMode}
        </label>
        <select
          id="therapy-mode"
          value={mode}
          onChange={(e) => setMode(e.target.value as Mode | "")}
          className={fieldClass}
        >
          <option value="">{t.chooseType}</option>
          {MODES.map((m) => (
            <option key={m} value={m}>
              {t.modes[m]}
            </option>
          ))}
        </select>
      </div>
      {mode !== "" && (
        <div className="space-y-1">
          <label htmlFor="therapy-times" className="block text-sm font-medium">
            {t.timesPerDay}
          </label>
          <input
            id="therapy-times"
            inputMode="numeric"
            autoComplete="off"
            value={times}
            onChange={(e) => setTimes(e.target.value)}
            className={fieldClass}
          />
        </div>
      )}
      {mode === "days_of_week" && (
        <fieldset className="space-y-1">
          <legend className="text-sm font-medium">{t.weekdays}</legend>
          {t.weekdayNames.map((name, i) => (
            <label key={name} className="flex min-h-11 items-center gap-2">
              <input
                type="checkbox"
                className="h-5 w-5"
                checked={days.includes(i + 1)}
                onChange={(e) =>
                  setDays(e.target.checked ? [...days, i + 1].sort((a, b) => a - b) : days.filter((d) => d !== i + 1))
                }
              />
              {name}
            </label>
          ))}
        </fieldset>
      )}
      {mode === "interval" && (
        <div className="space-y-1">
          <label htmlFor="therapy-interval" className="block text-sm font-medium">
            {t.intervalDays}
          </label>
          <input
            id="therapy-interval"
            inputMode="numeric"
            autoComplete="off"
            value={interval}
            onChange={(e) => setInterval(e.target.value)}
            className={fieldClass}
          />
        </div>
      )}
      <div className="space-y-1">
        <label htmlFor="therapy-start" className="block text-sm font-medium">
          {t.startDate}
        </label>
        <input
          id="therapy-start"
          type="date"
          value={start}
          onChange={(e) => setStart(e.target.value)}
          className={fieldClass}
        />
      </div>
      {type && type.parameters.length > 0 && (
        <fieldset className="space-y-3">
          <legend className="text-sm font-medium">{t.valuesLegend}</legend>
          <p className="text-sm text-slate-600 dark:text-slate-300">{t.valuesHint}</p>
          {type.parameters.map((p, i) => (
            <div key={p.name} className="space-y-2 border-l-2 border-slate-300 pl-3 dark:border-slate-600">
              <div className="space-y-1">
                <label htmlFor={`therapy-value-${i}`} className="block text-sm font-medium">
                  {t.value}: {p.name}
                </label>
                <input
                  id={`therapy-value-${i}`}
                  inputMode="text"
                  autoComplete="off"
                  value={typed[i]?.value ?? ""}
                  onChange={(e) => editTyped(i, { value: e.target.value })}
                  className={fieldClass}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor={`therapy-unit-${i}`} className="block text-sm font-medium">
                  {t.unit}: {p.name}
                </label>
                <input
                  id={`therapy-unit-${i}`}
                  autoComplete="off"
                  value={typed[i]?.unit ?? ""}
                  onChange={(e) => editTyped(i, { unit: e.target.value })}
                  aria-invalid={badUnit === i ? true : undefined}
                  aria-describedby={
                    badUnit === i ? `therapy-unit-${i}-hint therapy-problem` : `therapy-unit-${i}-hint`
                  }
                  className={fieldClass}
                />
                <p id={`therapy-unit-${i}-hint`} className="text-sm text-slate-600 dark:text-slate-300">
                  {t.definedUnit} {p.unit}
                </p>
              </div>
            </div>
          ))}
        </fieldset>
      )}
      {problem && (
        <p id="therapy-problem" role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      <p role="status" className="text-sm">
        {done ? t.therapyAdded : ""}
      </p>
      <Button type="submit" disabled={busy} className="min-h-11 w-full">
        {busy ? t.working : t.addTherapy}
      </Button>
    </form>
  );
}
