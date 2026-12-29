// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import type { TherapiesStrings } from "@/lib/i18n";
import { setSessionState, type SessionRow } from "@/lib/therapies";
import { refusalText } from "./GenerateForm";

const STATES = ["done", "partial", "skipped", "missed"] as const;

/** One session with its state and four choices. A state cannot be cleared: the API has no way to do it. */
export function SessionControl({
  t,
  typeName,
  session,
  onSaved,
}: {
  t: TherapiesStrings;
  typeName: string;
  session: SessionRow;
  onSaved: (row: SessionRow) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const name = `${typeName} ${session.due_date} #${session.occurrence_index}`;

  async function pick(state: string) {
    if (busy) return;
    setBusy(true);
    setProblem("");
    try {
      const res = await setSessionState(session.id, state);
      if (res.data) onSaved(res.data);
      else setProblem(refusalText(t, res.status, res.detail));
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <fieldset className="space-y-1" aria-busy={busy}>
      <legend className="text-sm font-medium">{name}</legend>
      <p>
        {session.state === null ? t.noState : (t.states[session.state] ?? session.state)}
        {session.state_set_at && ` (${t.stateSetAt} ${session.state_set_at})`}
      </p>
      <div className="flex flex-wrap gap-2">
        {STATES.map((s) => (
          <button
            key={s}
            type="button"
            aria-pressed={session.state === s}
            aria-disabled={busy}
            onClick={() => void pick(s)}
            className="min-h-11 min-w-11 rounded border px-3 aria-disabled:opacity-50 aria-pressed:bg-neutral-200 aria-pressed:font-semibold dark:aria-pressed:bg-neutral-700"
          >
            {t.states[s]}
          </button>
        ))}
      </div>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
    </fieldset>
  );
}
