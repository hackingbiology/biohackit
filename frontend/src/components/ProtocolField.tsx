// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import type { ReactNode } from "react";
import type { ProtocolStrings } from "@/lib/i18n";
import type { Problem } from "@/lib/protocol-form";

export const input = "w-full min-h-11 rounded border p-2";
export const button = "min-h-11 rounded border px-4 py-2 font-medium";
/** Id of the message above the save button. */
export const ALERT = "pb-alert";

export function problemText(p: Problem, t: ProtocolStrings): string {
  const words = {
    title: t.needTitle,
    name: t.needName,
    source: t.needSource,
    provenance: t.needProvenance,
    loinc: t.needLoinc,
    cycleLabel: t.needCycleLabel,
    days: t.needDays,
    firstDay: t.needFirstDay,
    weekday: t.needWeekday,
    interval: t.needInterval,
  };
  return words[p.code];
}

/** The words of a problem beside its field; an alert, because the field may already have the focus. */
export function InlineError({ id, text }: { id: string; text: string }) {
  return (
    <p id={id} role="alert" className="font-semibold text-red-800 dark:text-red-300">
      {text}
    </p>
  );
}

export function Field({
  id,
  label,
  hint,
  invalid,
  error,
  children,
}: {
  id: string;
  label: string;
  hint?: string;
  invalid: boolean;
  /** Words shown beside the field; without them an invalid field points to the message above the save button. */
  error?: string;
  /** Receives the props that tie the control to its hint and to the message. */
  children: (props: { id: string; "aria-describedby"?: string; "aria-invalid": boolean }) => ReactNode;
}) {
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const message = error ? errorId : ALERT;
  const describedBy = [hint ? hintId : "", invalid ? message : ""].filter(Boolean).join(" ");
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
      {error && <InlineError id={errorId} text={error} />}
    </div>
  );
}
