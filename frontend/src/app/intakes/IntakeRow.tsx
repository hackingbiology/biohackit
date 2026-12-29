// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useId, useState } from "react";
import type { IntakesStrings } from "@/lib/i18n";
import { INTAKE_STATES, isIntakeState, setIntakeState, type Intake, type IntakeState } from "@/lib/intakes";

const PLAIN_AMOUNT = /^\d+(\.\d+)?$/;
const INPUT = "mt-1 block min-h-11 w-full rounded border border-slate-700 dark:border-slate-400 px-2";

function refusalText(t: IntakesStrings, status: number, detail: string): string {
  if (status === 404) return t.gone;
  if (status === 429) return t.tooMany;
  if (status !== 400) return t.saveError;
  if (detail.startsWith("an amount needs") || detail.startsWith("a unit needs")) return t.needUnit;
  if (detail.startsWith("amount ")) return t.badAmount;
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
  onSaved,
}: {
  t: IntakesStrings;
  intake: Intake;
  onSaved: (id: number, state: string) => void;
}) {
  const uid = useId();
  const [choice, setChoice] = useState<string | null>(intake.state);
  const [amount, setAmount] = useState("");
  const [unit, setUnit] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [justSaved, setJustSaved] = useState(false);

  async function save(state: IntakeState, entered?: { amount: string; unit: string }) {
    if (busy) return;
    const before = choice;
    setChoice(state);
    setBusy(true);
    setProblem("");
    setJustSaved(false);
    try {
      const res = await setIntakeState(intake.id, { state, ...entered });
      if (res.data) {
        onSaved(intake.id, state);
        setJustSaved(true);
      } else {
        setChoice(before);
        setProblem(refusalText(t, res.status, res.detail));
      }
    } catch {
      setChoice(before);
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
      <p className="font-semibold">{intake.intervention}</p>
      <p className="text-sm">
        {t.doseLabel}: {doseText(t, intake)}
      </p>
      <p className="text-sm">
        {t.slotLabel}: {intake.slot === "" ? t.unscheduled : intake.slot}
      </p>
      <p role="status" className="text-sm">
        {saved}
        {justSaved && ` — ${t.saved}`}
      </p>
      <fieldset className="mt-2 space-y-1" aria-busy={busy}>
        <legend className="text-sm font-medium">
          {t.stateLegend}: {intake.intervention}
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
      <button
        type="button"
        aria-disabled={busy}
        onClick={saveChoice}
        className="mt-2 min-h-11 min-w-11 rounded border border-slate-700 dark:border-slate-400 px-3 aria-disabled:opacity-50"
      >
        {t.save}
      </button>
      {problem && (
        <p role="alert" className="mt-2 text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
    </li>
  );
}
