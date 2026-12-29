// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import type { ProtocolStrings } from "@/lib/i18n";
import {
  emptyCycle,
  emptyIntervention,
  emptyMeasure,
  problemOf,
  PURPOSES,
  ROUTES,
  type CycleForm,
  type FormState,
  type InterventionForm,
  type MeasureForm,
  type Problem,
} from "@/lib/protocol-form";
import { ASKED } from "@/components/ProtocolReasonAck";
import type { Acted } from "@/lib/protocols";

const input = "w-full min-h-11 rounded border p-2";
const button = "min-h-11 rounded border px-4 py-2 font-medium";
const ALERT = "pb-alert";

/** The words for a refused or failed save; a 400 is the API's own message. */
export function saveProblem(res: Acted<unknown>, t: ProtocolStrings): string {
  if (res.status === 400 && res.detail.startsWith(ASKED)) return t.ackNeeded;
  if (res.status === 400) return res.detail || t.actionRefused;
  if (res.status === 401 || res.status === 403) return t.actionSignIn;
  if (res.status === 404) return t.protocolGone;
  return t.saveFailed;
}

function problemText(p: Problem, t: ProtocolStrings): string {
  const words = {
    title: t.needTitle,
    name: t.needName,
    source: t.needSource,
    provenance: t.needProvenance,
    loinc: t.needLoinc,
    cycleLabel: t.needCycleLabel,
    days: t.needDays,
  };
  return words[p.code];
}

function Field({
  id,
  label,
  hint,
  invalid,
  children,
}: {
  id: string;
  label: string;
  hint?: string;
  invalid: boolean;
  /** Receives the props that tie the control to its hint and to the alert. */
  children: (props: { id: string; "aria-describedby"?: string; "aria-invalid": boolean }) => ReactNode;
}) {
  const hintId = `${id}-hint`;
  const describedBy = [hint ? hintId : "", invalid ? ALERT : ""].filter(Boolean).join(" ");
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block font-medium">
        {label}
      </label>
      {hint && (
        <p id={hintId} className="text-sm">
          {hint}
        </p>
      )}
      {children({ id, "aria-describedby": describedBy || undefined, "aria-invalid": invalid })}
    </div>
  );
}

const fill = (template: string, n: number): string => template.replace("{n}", String(n + 1));

function replaceAt<T>(list: T[], at: number, patch: Partial<T>): T[] {
  return list.map((item, i) => (i === at ? { ...item, ...patch } : item));
}

const without = <T,>(list: T[], at: number): T[] => list.filter((_, i) => i !== at);

interface RowProps<T> {
  n: number;
  row: T;
  t: ProtocolStrings;
  problem: Problem | null;
  change: (patch: Partial<T>) => void;
  remove: () => void;
}

function InterventionRow({ n, row, t, problem, change, remove }: RowProps<InterventionForm>) {
  const id = (name: string) => `pb-iv-${n}-${name}`;
  const bad = (name: string) => problem?.field === id(name);
  const text = (name: "amount" | "unit" | "schedule" | "formulation") =>
    function TextInput(props: object) {
      return (
        <input {...props} type="text" value={row[name]} onChange={(e) => change({ [name]: e.target.value })} className={input} />
      );
    };
  const routes: Record<string, string> = {
    oral: t.routeOral,
    sublingual: t.routeSublingual,
    topical: t.routeTopical,
    intranasal: t.routeIntranasal,
    inhaled: t.routeInhaled,
    subcutaneous: t.routeSubcutaneous,
    intramuscular: t.routeIntramuscular,
    other: t.routeOther,
  };
  return (
    <fieldset className="space-y-3 rounded border p-3">
      <legend className="px-1 font-semibold">{fill(t.interventionLegend, n)}</legend>
      <Field id={id("name")} label={t.colName} invalid={bad("name")}>
        {(props) => (
          <input {...props} type="text" value={row.name} onChange={(e) => change({ name: e.target.value })} className={input} />
        )}
      </Field>
      <Field id={id("amount")} label={t.colAmount} hint={t.amountHint} invalid={false}>
        {text("amount")}
      </Field>
      <Field id={id("unit")} label={t.colUnit} hint={t.unitHint} invalid={false}>
        {text("unit")}
      </Field>
      <Field id={id("schedule")} label={t.colSchedule} invalid={false}>
        {text("schedule")}
      </Field>
      <Field id={id("basis")} label={t.fieldBasis} invalid={false}>
        {(props) => (
          <select
            {...props}
            value={row.basis}
            onChange={(e) => change({ basis: e.target.value as InterventionForm["basis"] })}
            className={input}
          >
            <option value="absolute">{t.basisAbsolute}</option>
            <option value="per_body_weight">{t.basisPerBodyWeight}</option>
          </select>
        )}
      </Field>
      <Field id={id("provenance")} label={t.fieldProvenance} invalid={bad("provenance")}>
        {(props) => (
          <select
            {...props}
            value={row.provenance}
            onChange={(e) => change({ provenance: e.target.value as InterventionForm["provenance"] })}
            className={input}
          >
            <option value="">{t.provenanceNone}</option>
            <option value="human-derived">{t.provenanceHuman}</option>
            <option value="animal-derived">{t.provenanceAnimal}</option>
          </select>
        )}
      </Field>
      <Field id={id("source")} label={t.fieldProvenanceSource} invalid={bad("source")}>
        {(props) => (
          <input
            {...props}
            type="text"
            value={row.provenance_source}
            onChange={(e) => change({ provenance_source: e.target.value })}
            className={input}
          />
        )}
      </Field>
      <Field id={id("route")} label={t.fieldRoute} invalid={false}>
        {(props) => (
          <select {...props} value={row.route} onChange={(e) => change({ route: e.target.value })} className={input}>
            <option value="">{t.routeNone}</option>
            {ROUTES.map((r) => (
              <option key={r} value={r}>
                {routes[r]}
              </option>
            ))}
          </select>
        )}
      </Field>
      <Field id={id("formulation")} label={t.colFormulation} invalid={false}>
        {text("formulation")}
      </Field>
      <button type="button" onClick={remove} className={button}>
        {fill(t.removeIntervention, n)}
      </button>
    </fieldset>
  );
}

function MeasureRow({ n, row, t, problem, change, remove }: RowProps<MeasureForm>) {
  const purposes = { efficacy: t.purposeEfficacy, safety: t.purposeSafety, baseline: t.purposeBaseline };
  return (
    <fieldset className="space-y-3 rounded border p-3">
      <legend className="px-1 font-semibold">{fill(t.measureLegend, n)}</legend>
      <Field id={`pb-ms-${n}-code`} label={t.fieldLoinc} hint={t.loincHint} invalid={problem?.field === `pb-ms-${n}-code`}>
        {(props) => (
          <input
            {...props}
            type="text"
            value={row.loinc_code}
            onChange={(e) => change({ loinc_code: e.target.value })}
            className={input}
          />
        )}
      </Field>
      <Field id={`pb-ms-${n}-purpose`} label={t.fieldPurpose} invalid={false}>
        {(props) => (
          <select
            {...props}
            value={row.purpose}
            onChange={(e) => change({ purpose: e.target.value as MeasureForm["purpose"] })}
            className={input}
          >
            {PURPOSES.map((p) => (
              <option key={p} value={p}>
                {purposes[p]}
              </option>
            ))}
          </select>
        )}
      </Field>
      <button type="button" onClick={remove} className={button}>
        {fill(t.removeMeasure, n)}
      </button>
    </fieldset>
  );
}

function CycleRow({ n, row, t, problem, change, remove }: RowProps<CycleForm>) {
  const days = (name: "on_days" | "off_days", slot: string, label: string) => (
    <Field id={`pb-cy-${n}-${slot}`} label={label} invalid={problem?.field === `pb-cy-${n}-${slot}`}>
      {(props) => (
        <input
          {...props}
          type="text"
          inputMode="numeric"
          value={row[name]}
          onChange={(e) => change({ [name]: e.target.value })}
          className={input}
        />
      )}
    </Field>
  );
  return (
    <fieldset className="space-y-3 rounded border p-3">
      <legend className="px-1 font-semibold">{fill(t.cycleLegend, n)}</legend>
      <Field id={`pb-cy-${n}-label`} label={t.fieldCycleLabel} invalid={problem?.field === `pb-cy-${n}-label`}>
        {(props) => (
          <input {...props} type="text" value={row.label} onChange={(e) => change({ label: e.target.value })} className={input} />
        )}
      </Field>
      {days("on_days", "on", t.fieldOnDays)}
      {days("off_days", "off", t.fieldOffDays)}
      <button type="button" onClick={remove} className={button}>
        {fill(t.removeCycle, n)}
      </button>
    </fieldset>
  );
}

/** A removed row takes the focus with it: move it to the section's "Add" button, which stays. */
function focusLater(id: string) {
  queueMicrotask(() => document.getElementById(id)?.focus());
}

function Goals({ goals, set, t }: { goals: string[]; set: (g: string[]) => void; t: ProtocolStrings }) {
  return (
    <fieldset className="space-y-3">
      <legend className="text-lg font-semibold">{t.fieldGoals}</legend>
      {goals.map((goal, n) => (
        <div key={n} className="space-y-1">
          <label htmlFor={`pb-goal-${n}`} className="block font-medium">
            {fill(t.goalLabel, n)}
          </label>
          <input
            id={`pb-goal-${n}`}
            type="text"
            value={goal}
            onChange={(e) => set(goals.map((g, i) => (i === n ? e.target.value : g)))}
            className={input}
          />
          <button type="button" onClick={() => {
              set(without(goals, n));
              focusLater("pb-add-goal");
            }} className={button}>
            {fill(t.removeGoal, n)}
          </button>
        </div>
      ))}
      <button id="pb-add-goal" type="button" onClick={() => set([...goals, ""])} className={button}>
        {t.addGoal}
      </button>
    </fieldset>
  );
}

interface Props {
  /** Starting values: empty for a new draft, the saved draft for an edit. */
  start: FormState;
  t: ProtocolStrings;
  submitLabel: string;
  /** Called with the form that passed the checks; returns the text of a refusal, or null when it worked. */
  onSubmit: (form: FormState) => Promise<string | null>;
  /** Text for the polite status region, set by the parent after a success. */
  status: string;
  idPrefix: string;
  /** The level of the section headings: one below the heading above the form. */
  Heading: "h2" | "h3";
  /** The form as last saved: "not chosen" is offered only while its level is empty. Defaults to `start`. */
  baseline?: FormState;
  /** Extra checks run after the form's own; a refusal says what to show and which field to focus. */
  check?: () => { text: string; field: string } | null;
  /** Called after each edit of the form; true when it dropped a captured acknowledgment, so the sentence asking for it goes too. */
  onEdit?: (form: FormState) => boolean;
  /** Extra fields (reason, acknowledgment), placed before the messages. */
  children?: ReactNode;
}

export function ProtocolForm({ start, t, submitLabel, onSubmit, status, idPrefix, Heading, baseline, check, onEdit, children }: Props) {
  const [form, setForm] = useState<FormState>(start);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const alert = useRef<HTMLParagraphElement | null>(null);
  const set = (patch: Partial<FormState>) => setForm((now) => ({ ...now, ...patch }));

  useEffect(() => {
    // The sentence tells the user to read a statement and tick a box that are now gone.
    if (onEdit?.(form)) setError((e) => (e === t.ackNeeded ? "" : e));
    // Runs on a change of the form only; `onEdit` and `t` are read as of that render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const found = problemOf(form);
    setProblem(found);
    if (found) {
      setError(problemText(found, t));
      document.getElementById(found.field)?.focus();
      return;
    }
    const extra = check?.() ?? null;
    if (extra) {
      setError(extra.text);
      document.getElementById(extra.field)?.focus();
      return;
    }
    setBusy(true);
    setError("");
    try {
      const refusal = await onSubmit(form);
      if (refusal !== null) {
        setError(refusal);
        queueMicrotask(() => alert.current?.focus());
      }
    } catch {
      setError(t.saveFailed);
      queueMicrotask(() => alert.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  const levelId = `${idPrefix}-level`;
  return (
    <form onSubmit={submit} noValidate className="space-y-5">
      <Field id="pb-title" label={t.fieldTitle} invalid={problem?.code === "title"}>
        {(props) => (
          <input
            {...props}
            type="text"
            required
            aria-required="true"
            value={form.title}
            onChange={(e) => set({ title: e.target.value })}
            className={input}
          />
        )}
      </Field>
      <Field id={levelId} label={t.fieldLevel} hint={t.levelHint} invalid={false}>
        {(props) => (
          <select
            {...props}
            value={form.level}
            onChange={(e) => set({ level: e.target.value as FormState["level"] })}
            className={input}
          >
            {(baseline ?? start).level === "" && <option value="">{t.levelNone}</option>}
            <option value="medical">{t.levelMedical}</option>
            <option value="research">{t.levelResearch}</option>
          </select>
        )}
      </Field>
      <Goals goals={form.goals} set={(goals) => set({ goals })} t={t} />
      <section className="space-y-3" aria-labelledby={`${idPrefix}-iv`}>
        <Heading id={`${idPrefix}-iv`} className="text-lg font-semibold">
          {t.interventionsHeading}
        </Heading>
        {form.interventions.map((row, n) => (
          <InterventionRow
            key={n}
            n={n}
            row={row}
            t={t}
            problem={problem}
            change={(patch) => set({ interventions: replaceAt(form.interventions, n, patch) })}
            remove={() => {
              set({ interventions: without(form.interventions, n) });
              focusLater("pb-add-iv");
            }}
          />
        ))}
        <button id="pb-add-iv" type="button" onClick={() => set({ interventions: [...form.interventions, emptyIntervention()] })} className={button}>
          {t.addIntervention}
        </button>
      </section>
      <section className="space-y-3" aria-labelledby={`${idPrefix}-ms`}>
        <Heading id={`${idPrefix}-ms`} className="text-lg font-semibold">
          {t.measuresHeading}
        </Heading>
        {form.measures.map((row, n) => (
          <MeasureRow
            key={n}
            n={n}
            row={row}
            t={t}
            problem={problem}
            change={(patch) => set({ measures: replaceAt(form.measures, n, patch) })}
            remove={() => {
              set({ measures: without(form.measures, n) });
              focusLater("pb-add-ms");
            }}
          />
        ))}
        <button id="pb-add-ms" type="button" onClick={() => set({ measures: [...form.measures, emptyMeasure()] })} className={button}>
          {t.addMeasure}
        </button>
      </section>
      <section className="space-y-3" aria-labelledby={`${idPrefix}-cy`}>
        <Heading id={`${idPrefix}-cy`} className="text-lg font-semibold">
          {t.cyclesHeading}
        </Heading>
        {form.cycles.map((row, n) => (
          <CycleRow
            key={n}
            n={n}
            row={row}
            t={t}
            problem={problem}
            change={(patch) => set({ cycles: replaceAt(form.cycles, n, patch) })}
            remove={() => {
              set({ cycles: without(form.cycles, n) });
              focusLater("pb-add-cy");
            }}
          />
        ))}
        <button id="pb-add-cy" type="button" onClick={() => set({ cycles: [...form.cycles, emptyCycle()] })} className={button}>
          {t.addCycle}
        </button>
      </section>
      {children}
      {/* Both live regions stay in the page, so a screen reader announces what is put into them. */}
      <p id={ALERT} ref={alert} tabIndex={-1} role="alert" className="font-semibold text-red-800 dark:text-red-300">
        {error}
      </p>
      <p role="status" aria-live="polite" className="font-semibold">
        {status}
      </p>
      <button type="submit" disabled={busy} className={button}>
        {busy ? t.working : submitLabel}
      </button>
    </form>
  );
}
