// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

// Within how many days the person groups tests (M05 design 6.6, point 3). The number is saved by the API, and the
// page then reads the plan again: nothing of the plan is computed here.

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { InlineError } from "@/components/ProtocolField";
import { fill } from "@/lib/catalog-strings";
import { daysTyped, fetchSetting, saveSetting, type Problem, type SettingOutcome } from "@/lib/planner";
import type { PlannerText } from "@/lib/planner-strings";

const LINK = "inline-flex min-h-11 items-center underline underline-offset-4";
const BUTTON = "min-h-11 rounded border border-current px-4 py-2 font-semibold";
const FIELD = "planner-days";

interface TroubleProps {
  kind: Problem;
  /** What did not work, for a failure without words of its own. */
  failed: string;
  lead?: string;
  onRetry?: () => void;
  t: PlannerText;
}

/** A failure in words, with the way out of it. */
export function Trouble({ kind, failed, lead, onRetry, t }: TroubleProps) {
  return (
    <div role="alert" className="space-y-3">
      {lead && <p>{lead}</p>}
      {kind === "signIn" ? (
        <p>
          {t.signedOut}{" "}
          <Link href="/sign-in?next=%2Fplanner" className={LINK}>
            {t.signIn}
          </Link>
        </p>
      ) : (
        <p>{kind === "tooMany" ? t.tooMany : failed}</p>
      )}
      {onRetry && kind !== "signIn" && (
        <button type="button" onClick={onRetry} className={BUTTON}>
          {t.retry}
        </button>
      )}
    </div>
  );
}

type Saving =
  | { kind: "idle" | "saving" | "saved" | "invalid" }
  | { kind: "failed" | "oldPlan"; problem: Problem };

interface FormProps {
  stored: number | null;
  /** Reads the plan again; the problem when it could not, else null. */
  readPlan: () => Promise<Problem | null>;
  t: PlannerText;
}

function GroupingForm({ stored, readPlan, t }: FormProps) {
  const [chosen, setChosen] = useState(stored);
  const [text, setText] = useState(stored === null ? "" : String(stored));
  const [saving, setSaving] = useState<Saving>({ kind: "idle" });
  const field = useRef<HTMLInputElement>(null);
  const message = useRef<HTMLParagraphElement>(null);
  const busy = saving.kind === "saving";
  const invalid = saving.kind === "invalid";
  const [before, after] = t.groupWithin.split("{n}");

  function refuse() {
    setSaving({ kind: "invalid" });
    field.current?.focus();
  }

  async function showNewPlan() {
    setSaving({ kind: "saving" });
    const problem = await readPlan();
    setSaving(problem ? { kind: "oldPlan", problem } : { kind: "saved" });
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    const days = daysTyped(text);
    if (days === null) return refuse();
    setSaving({ kind: "saving" });
    const outcome = await saveSetting(days).catch((): SettingOutcome => ({ kind: "error" }));
    if (outcome.kind === "invalid") return refuse();
    if (outcome.kind !== "ok") return setSaving({ kind: "failed", problem: outcome.kind });
    setChosen(outcome.days);
    setText(String(outcome.days));
    await showNewPlan();
  }

  function retryPlan() {
    // The button goes away: the focus goes to the message that takes its place.
    message.current?.focus();
    void showNewPlan();
  }

  return (
    <form onSubmit={save} noValidate className="space-y-3">
      {chosen === null && <p>{t.groupNotChosen}</p>}
      <div className="flex flex-wrap items-center gap-2">
        <label id={`${FIELD}-before`} htmlFor={FIELD} className="font-medium">
          {before.trim()}
        </label>
        <input
          ref={field}
          id={FIELD}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          value={text}
          readOnly={busy}
          onChange={(e) => {
            setText(e.target.value);
            // That the page still shows the earlier plan stays true while the person types.
            setSaving((old) => (old.kind === "oldPlan" ? old : { kind: "idle" }));
          }}
          aria-labelledby={`${FIELD}-before ${FIELD}-after`}
          aria-describedby={`${invalid ? `${FIELD}-error ` : ""}${FIELD}-help`}
          aria-invalid={invalid}
          className="min-h-11 w-20 rounded border border-slate-500 bg-background px-3 py-2"
        />
        <span id={`${FIELD}-after`} className="font-medium">
          {after.trim()}
        </span>
      </div>
      {invalid && <InlineError id={`${FIELD}-error`} text={t.groupError} />}
      <p id={`${FIELD}-help`}>
        {t.groupHelp} {fill(t.groupForNow, { status: t.statuses.coming_up })}
      </p>
      <button type="submit" aria-disabled={busy} className={BUTTON}>
        {t.save}
      </button>
      <p ref={message} role="status" tabIndex={-1}>
        {busy && t.saving}
        {saving.kind === "saved" && t.saved}
      </p>
      {saving.kind === "failed" && <Trouble kind={saving.problem} failed={t.saveFailed} t={t} />}
      {saving.kind === "oldPlan" && (
        <Trouble kind={saving.problem} lead={t.savedOldPlan} failed={t.failed} onRetry={retryPlan} t={t} />
      )}
    </form>
  );
}

export function PlannerGrouping({ readPlan, t }: Omit<FormProps, "stored">) {
  const [load, setLoad] = useState<SettingOutcome | { kind: "loading" }>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    let live = true;
    const show = (outcome: SettingOutcome) => {
      if (live) setLoad(outcome);
    };
    fetchSetting().then(show, () => show({ kind: "error" }));
    return () => {
      live = false;
    };
  }, [attempt]);

  function retry() {
    setLoad({ kind: "loading" });
    setAttempt((n) => n + 1);
    heading.current?.focus();
  }

  return (
    <section aria-labelledby="planner-grouping" className="space-y-3">
      <h2 ref={heading} id="planner-grouping" tabIndex={-1} className="text-xl font-semibold">
        {t.grouping}
      </h2>
      {load.kind === "loading" && <p role="status">{t.loading}</p>}
      {load.kind === "ok" && <GroupingForm stored={load.days} readPlan={readPlan} t={t} />}
      {load.kind !== "loading" && load.kind !== "ok" && (
        <Trouble
          kind={load.kind === "invalid" ? "error" : load.kind}
          failed={t.groupFailed}
          onRetry={retry}
          t={t}
        />
      )}
    </section>
  );
}
