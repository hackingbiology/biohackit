// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useId, useRef, useState } from "react";
import type { IntakesStrings } from "@/lib/i18n";
import {
  clearIntakeState,
  INTAKE_STATES,
  isIntakeState,
  setIntakeState,
  type Intake,
  type IntakeState,
} from "@/lib/intakes";

const PLAIN_AMOUNT = /^\d+(\.\d+)?$/;
const INPUT = "mt-1 block min-h-11 w-full rounded border border-slate-700 dark:border-slate-400 px-2";
const BUTTON =
  "min-h-11 min-w-11 rounded border border-slate-700 dark:border-slate-400 px-3 aria-disabled:opacity-50";

function refusalText(t: IntakesStrings, status: number, detail: string): string {
  if (status === 404) return t.gone;
  if (status === 429) return t.tooMany;
  if (status !== 400) return t.saveError;
  if (detail.startsWith("an amount needs") || detail.startsWith("a unit needs")) return t.needUnit;
  if (detail.startsWith("amount ")) return t.badAmount;
  if (detail.startsWith("a day can be logged")) return t.dayTooOld;
  if (detail.startsWith("a day that has not come")) return t.dayNotYet;
  return t.saveError;
}

function doseText(t: IntakesStrings, intake: Intake): string {
  const { amount, unit, basis } = intake.dose;
  if (amount === "") return t.noDose;
  const text = `${amount} ${unit}`.trim();
  return basis === "per_body_weight" ? `${text} (${t.perBodyWeight})` : text;
}

/** One due intake: its dose and slot come from the plan; only the state (and a partial amount) is chosen. */
export function IntakeRow({
  t,
  intake,
  name,
  onSaved,
  onCleared,
  onAlreadyMarked,
}: {
  t: IntakesStrings;
  intake: Intake;
  /** The intervention, with a number when other intakes of the day have the same name. */
  name: string;
  onSaved: (url: string, state: string | null) => void;
  onCleared: (url: string) => void;
  /** The same intake has a mark under another version of the plan: the page reads the day again. */
  onAlreadyMarked: () => void;
}) {
  const uid = useId();
  const statusRef = useRef<HTMLParagraphElement>(null);
  const [choice, setChoice] = useState<string | null>(intake.state);
  const [amount, setAmount] = useState("");
  const [unit, setUnit] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [notice, setNotice] = useState("");

  // A reload can bring another stored state for this row.
  useEffect(() => setChoice(intake.state), [intake.state]);

  async function save(state: IntakeState, entered?: { amount: string; unit: string }) {
    if (busy) return;
    const before = choice;
    setChoice(state);
    setBusy(true);
    setProblem("");
    setNotice("");
    try {
      const res = await setIntakeState(intake.mark_url, { state, ...entered });
      if (res.data) {
        onSaved(intake.mark_url, state);
        setNotice(t.saved);
      } else {
        setChoice(before);
        if (res.status === 409) onAlreadyMarked();
        else setProblem(refusalText(t, res.status, res.detail));
      }
    } catch {
      setChoice(before);
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  async function clear() {
    if (busy) return;
    setBusy(true);
    setProblem("");
    setNotice("");
    try {
      const res = await clearIntakeState(intake.mark_url);
      if (res.status === 204) {
        // The Clear button unmounts: keep the focus in the row (WCAG 2.4.3).
        statusRef.current?.focus();
        onCleared(intake.mark_url);
        setChoice(null);
        setAmount("");
        setUnit("");
        setNotice(t.cleared);
      } else setProblem(refusalText(t, res.status, res.detail));
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  function saveChoice() {
    if (busy) return;
    if (choice === null || !isIntakeState(choice)) return setProblem(t.chooseFirst);
    if (choice !== "partial") return void save(choice);
    const a = amount.trim();
    const u = unit.trim();
    if (a === "" && u === "") return void save("partial");
    if (a === "" || !PLAIN_AMOUNT.test(a)) return setProblem(t.badAmount);
    if (u === "") return setProblem(t.needUnit);
    return void save("partial", { amount: a, unit: u });
  }

  const saved = intake.state === null ? t.notMarked : (t.states[intake.state] ?? intake.state);
  return (
    <li className="rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <p className="font-semibold">{name}</p>
      <p className="text-sm">
        {t.doseLabel}: {doseText(t, intake)}
      </p>
      <p className="text-sm">
        {t.slotLabel}: {intake.slot === "" ? t.unscheduled : intake.slot}
      </p>
      <p ref={statusRef} tabIndex={-1} role="status" className="text-sm">
        {saved}
        {notice && ` — ${notice}`}
      </p>
      <fieldset className="mt-2 space-y-1" aria-busy={busy}>
        <legend className="text-sm font-medium">
          {t.stateLegend}: {name}
        </legend>
        {INTAKE_STATES.map((s) => (
          <label key={s} className="flex min-h-11 items-center gap-2">
            <input
              type="radio"
              name={`${uid}-state`}
              value={s}
              checked={choice === s}
              aria-disabled={busy}
              className="h-6 w-6"
              onChange={() => {
                if (!busy) setChoice(s);
              }}
            />
            {t.states[s]}
          </label>
        ))}
      </fieldset>
      {choice === "partial" && (
        <div className="mt-2 space-y-2">
          <label className="block text-sm">
            {t.amountLabel}
            <input
              inputMode="decimal"
              className={INPUT}
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
          </label>
          <label className="block text-sm">
            {t.unitLabel}
            <input className={INPUT} value={unit} onChange={(e) => setUnit(e.target.value)} />
          </label>
          <p className="text-sm">{t.amountHint}</p>
        </div>
      )}
      <div className="mt-2 flex flex-wrap gap-2">
        <button type="button" aria-disabled={busy} onClick={saveChoice} className={BUTTON}>
          {t.save}
        </button>
        {intake.state !== null && (
          <button
            type="button"
            aria-label={`${t.clear}: ${name}`}
            aria-disabled={busy}
            onClick={clear}
            className={BUTTON}
          >
            {t.clear}
          </button>
        )}
      </div>
      {problem && (
        <p role="alert" className="mt-2 text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
    </li>
  );
}
