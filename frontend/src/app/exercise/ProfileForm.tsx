// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { ExerciseStrings } from "@/lib/i18n";
import {
  KINDS,
  MODES,
  fetchProfile,
  saveProfile,
  type Cadence,
  type Kind,
  type Mode,
  type Profile,
  type ProfileInput,
} from "@/lib/exercise";

const fieldClass =
  "block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-base focus:outline-none focus:ring-2 focus:ring-slate-500";

/** The typed text of one kind's schedule; `mode` "" means no schedule. */
interface Plan {
  mode: Mode | "";
  times: string;
  days: number[];
  interval: string;
}

interface Fields {
  done: Record<Kind, boolean>;
  hiit: boolean;
  plans: Record<Kind, Plan>;
  start: string;
}

const NO_PLAN: Plan = { mode: "", times: "1", days: [], interval: "" };
const BLANK: Fields = {
  done: { strength: false, cardio: false, mobility: false },
  hiit: false,
  plans: { strength: NO_PLAN, cardio: NO_PLAN, mobility: NO_PLAN },
  start: "",
};

const planOf = (cadence: Cadence | null): Plan =>
  cadence === null
    ? NO_PLAN
    : {
        mode: cadence.mode,
        times: String(cadence.times_per_day),
        days: cadence.days_of_week ?? [],
        interval: cadence.interval_days === null ? "" : String(cadence.interval_days),
      };

const fieldsOf = (p: Profile): Fields => ({
  done: { strength: p.strength, cardio: p.cardio, mobility: p.mobility },
  hiit: p.hiit,
  plans: {
    strength: planOf(p.strength_cadence),
    cardio: planOf(p.cardio_cadence),
    mobility: planOf(p.mobility_cadence),
  },
  start: p.start_date ?? "",
});

/** A whole number is sent as a number; any other text is sent as typed so the API refuses it in words. */
const numberOrText = (text: string): number | string => (/^\d+$/.test(text.trim()) ? Number(text) : text.trim());

/** A schedule only for an activity that is ticked and has a mode; the part its mode does not use is null. */
function cadenceOf(done: boolean, plan: Plan): Cadence | null {
  if (!done || plan.mode === "") return null;
  return {
    mode: plan.mode,
    times_per_day: numberOrText(plan.times),
    days_of_week: plan.mode === "days_of_week" ? plan.days : null,
    interval_days: plan.mode === "interval" ? numberOrText(plan.interval) : null,
  };
}

function inputOf(f: Fields): ProfileInput {
  const cadences = {
    strength_cadence: cadenceOf(f.done.strength, f.plans.strength),
    cardio_cadence: cadenceOf(f.done.cardio, f.plans.cardio),
    mobility_cadence: cadenceOf(f.done.mobility, f.plans.mobility),
  };
  const planned = Object.values(cadences).some((c) => c !== null);
  return { ...f.done, hiit: f.hiit, ...cadences, start_date: planned && f.start ? f.start : null };
}

type Load = "loading" | "ready" | "error";

function Schedule({
  t,
  kind,
  plan,
  onChange,
}: {
  t: ExerciseStrings;
  kind: Kind;
  plan: Plan;
  onChange: (plan: Plan) => void;
}) {
  const id = `exercise-${kind}`;
  return (
    <fieldset className="space-y-3 border-l-2 border-slate-300 pl-3 dark:border-slate-600">
      <legend className="text-sm font-medium">
        {t.schedule}: {t.kinds[kind]}
      </legend>
      <div className="space-y-1">
        <label htmlFor={`${id}-mode`} className="block text-sm font-medium">
          {t.schedule} ({t.kinds[kind]})
        </label>
        <select
          id={`${id}-mode`}
          value={plan.mode}
          onChange={(e) => onChange({ ...plan, mode: e.target.value as Plan["mode"] })}
          className={fieldClass}
        >
          <option value="">{t.modeNone}</option>
          {MODES.map((m) => (
            <option key={m} value={m}>
              {t.modes[m]}
            </option>
          ))}
        </select>
      </div>
      {plan.mode !== "" && (
        <div className="space-y-1">
          <label htmlFor={`${id}-times`} className="block text-sm font-medium">
            {t.timesPerDay} ({t.kinds[kind]})
          </label>
          <input
            id={`${id}-times`}
            inputMode="numeric"
            autoComplete="off"
            value={plan.times}
            onChange={(e) => onChange({ ...plan, times: e.target.value })}
            className={fieldClass}
          />
        </div>
      )}
      {plan.mode === "days_of_week" && (
        <fieldset className="space-y-1">
          <legend className="text-sm font-medium">
            {t.weekdays} ({t.kinds[kind]})
          </legend>
          {t.weekdayNames.map((name, i) => (
            <label key={name} className="flex min-h-11 items-center gap-2">
              <input
                type="checkbox"
                className="h-5 w-5"
                checked={plan.days.includes(i + 1)}
                onChange={(e) =>
                  onChange({
                    ...plan,
                    days: e.target.checked
                      ? [...plan.days, i + 1].sort((a, b) => a - b)
                      : plan.days.filter((d) => d !== i + 1),
                  })
                }
              />
              {name}
            </label>
          ))}
        </fieldset>
      )}
      {plan.mode === "interval" && (
        <div className="space-y-1">
          <label htmlFor={`${id}-interval`} className="block text-sm font-medium">
            {t.intervalDays} ({t.kinds[kind]})
          </label>
          <input
            id={`${id}-interval`}
            inputMode="numeric"
            autoComplete="off"
            value={plan.interval}
            onChange={(e) => onChange({ ...plan, interval: e.target.value })}
            className={fieldClass}
          />
        </div>
      )}
    </fieldset>
  );
}

/** The declared activities, an optional schedule for each, and one start date; the API's refusal is shown in words. */
export function ProfileForm({ t, onSaved }: { t: ExerciseStrings; onSaved: () => void }) {
  const [load, setLoad] = useState<Load>("loading");
  const [declared, setDeclared] = useState(false);
  const [fields, setFields] = useState<Fields>(BLANK);
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let live = true;
    fetchProfile()
      .then((res) => {
        if (!live) return;
        if (res.data) {
          setFields(fieldsOf(res.data));
          setDeclared(true);
          setLoad("ready");
        } else setLoad(res.status === 404 ? "ready" : "error");
      })
      .catch(() => live && setLoad("error"));
    return () => {
      live = false;
    };
  }, []);

  const edit = (next: Fields) => {
    setFields(next);
    setSaved(false);
  };

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setProblem("");
    setSaved(false);
    setSaving(true);
    try {
      const res = await saveProfile(inputOf(fields));
      if (res.data) {
        setFields(fieldsOf(res.data));
        setDeclared(true);
        setSaved(true);
        onSaved();
      } else setProblem(res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setSaving(false);
    }
  }

  if (load === "loading") return <p>{t.loading}</p>;
  if (load === "error") return <p>{t.loadError}</p>;
  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      {!declared && <p>{t.noProfile}</p>}
      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">{t.activitiesLegend}</legend>
        {KINDS.map((kind) => (
          <div key={kind} className="space-y-3">
            <label className="flex min-h-11 items-center gap-2">
              <input
                id={`exercise-do-${kind}`}
                type="checkbox"
                className="h-5 w-5"
                checked={fields.done[kind]}
                onChange={(e) => edit({ ...fields, done: { ...fields.done, [kind]: e.target.checked } })}
              />
              {t.kinds[kind]}
            </label>
            {fields.done[kind] && (
              <Schedule
                t={t}
                kind={kind}
                plan={fields.plans[kind]}
                onChange={(plan) => edit({ ...fields, plans: { ...fields.plans, [kind]: plan } })}
              />
            )}
          </div>
        ))}
        <label className="flex min-h-11 items-center gap-2">
          <input
            id="exercise-hiit"
            type="checkbox"
            className="h-5 w-5"
            checked={fields.hiit}
            onChange={(e) => edit({ ...fields, hiit: e.target.checked })}
          />
          {t.hiit}
        </label>
      </fieldset>
      <div className="space-y-1">
        <label htmlFor="exercise-start" className="block text-sm font-medium">
          {t.startDate}
        </label>
        <input
          id="exercise-start"
          type="date"
          value={fields.start}
          onChange={(e) => edit({ ...fields, start: e.target.value })}
          aria-describedby="exercise-start-hint"
          className={fieldClass}
        />
        <p id="exercise-start-hint" className="text-sm text-slate-600 dark:text-slate-300">
          {t.scheduleHint} {t.startDateHint}
        </p>
      </div>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      <p role="status" className="text-sm">
        {saved ? t.profileSaved : ""}
      </p>
      <Button type="submit" disabled={saving} className="min-h-11 w-full">
        {saving ? t.saving : t.saveProfile}
      </Button>
    </form>
  );
}
