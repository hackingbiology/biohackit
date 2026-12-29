// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { CheckStrings } from "@/lib/i18n";
import type { ExtractionItem, Substance } from "@/lib/substances";
import { fieldClass } from "../../therapies/fields";

interface Props {
  t: CheckStrings;
  item: ExtractionItem;
  /** null when the catalog could not be read: names can still be left out. */
  substances: Substance[] | null;
  /** True while a call runs or after the list is saved. */
  locked: boolean;
  onCorrect: (item: ExtractionItem, substance: number) => void;
  onLeaveOut: (item: ExtractionItem) => void;
}

/** One submitted name: its status as the API gave it, and the controls to decide it while it is not understood. */
export function CheckItem({ t, item, substances, locked, onCorrect, onLeaveOut }: Props) {
  const [chosen, setChosen] = useState("");
  const [bad, setBad] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const focusId = useRef<string | null>(null);
  const nameOf = (id: number | null) => substances?.find((s) => s.id === id)?.name ?? `#${id}`;
  const prefix = `check-${item.id}`;

  useEffect(() => {
    if (focusId.current) document.getElementById(focusId.current)?.focus();
    focusId.current = null;
  }, [confirming]);

  const correct = () => {
    if (locked) return;
    if (chosen === "") {
      setBad(true);
      document.getElementById(`${prefix}-substance`)?.focus();
      return;
    }
    setBad(false);
    onCorrect(item, Number(chosen));
  };
  const askLeaveOut = (on: boolean) => {
    focusId.current = on ? `${prefix}-confirm` : `${prefix}-leave`;
    setConfirming(on);
  };

  return (
    <li className="space-y-2 break-words rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <p className="font-medium">{item.submitted_name}</p>
      {item.status === "resolved" && (
        <p>
          {t.recognisedAs} {nameOf(item.substance)}
        </p>
      )}
      {item.status === "not_understood" && item.decision === "corrected" && (
        <p>
          {t.correctedTo} {nameOf(item.decided_substance)}
        </p>
      )}
      {item.status === "not_understood" && item.decision === "left_out" && <p>{t.leftOut}</p>}
      {item.status === "not_understood" && item.decision === "" && (
        <>
          <p>{t.notUnderstood}</p>
          {substances !== null && (
            <div className="space-y-1">
              <label htmlFor={`${prefix}-substance`} className="block text-sm font-medium">
                {t.chooseLabel}
                <span className="sr-only"> ({item.submitted_name})</span>
              </label>
              <select
                id={`${prefix}-substance`}
                value={chosen}
                onChange={(e) => setChosen(e.target.value)}
                aria-invalid={bad ? true : undefined}
                aria-describedby={bad ? `${prefix}-problem` : undefined}
                className={fieldClass}
              >
                <option value="">{t.chooseSubstance}</option>
                {substances.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              {bad && (
                <p id={`${prefix}-problem`} role="alert" className="text-sm text-red-700 dark:text-red-300">
                  {t.needSubstance}
                </p>
              )}
              <Button type="button" variant="secondary" aria-disabled={locked} onClick={correct} className="min-h-11 aria-disabled:opacity-50">
                {t.correctButton}
                <span className="sr-only"> ({item.submitted_name})</span>
              </Button>
            </div>
          )}
          {confirming ? (
            <div role="group" aria-label={t.confirmLeaveOut} className="space-y-2">
              <p>{t.confirmLeaveOut}</p>
              <div className="flex flex-wrap gap-2">
                <Button
                  id={`${prefix}-confirm`}
                  type="button"
                  aria-disabled={locked}
                  onClick={() => !locked && onLeaveOut(item)}
                  className="min-h-11 aria-disabled:opacity-50"
                >
                  {t.confirmYes}
                  <span className="sr-only"> ({item.submitted_name})</span>
                </Button>
                <Button type="button" variant="secondary" onClick={() => askLeaveOut(false)} className="min-h-11">
                  {t.cancel}
                </Button>
              </div>
            </div>
          ) : (
            <Button
              id={`${prefix}-leave`}
              type="button"
              variant="secondary"
              aria-disabled={locked}
              onClick={() => !locked && askLeaveOut(true)}
              className="min-h-11 aria-disabled:opacity-50"
            >
              {t.leaveOutButton}
              <span className="sr-only"> ({item.submitted_name})</span>
            </Button>
          )}
        </>
      )}
    </li>
  );
}
