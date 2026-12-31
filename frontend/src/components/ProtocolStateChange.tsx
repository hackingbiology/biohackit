// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { saveProblem } from "@/components/ProtocolForm";
import { ReasonAckFields, useReasonAck } from "@/components/ProtocolReasonAck";
import { stateWords } from "@/components/ProtocolBits";
import type { ProtocolStrings } from "@/lib/i18n";
import { patchProtocol, type Protocol } from "@/lib/protocols";

type State = Protocol["state"];

/** The moves the API allows (docs/api-protocols.md); completed has none. */
const NEXT: Record<State, State[]> = {
  draft: ["active"],
  active: ["paused", "completed"],
  paused: ["active", "completed"],
  completed: [],
};

interface Props {
  protocol: Protocol;
  t: ProtocolStrings;
  /** Receives the protocol as saved; its `version` is the new history row. */
  onSaved: (saved: Protocol) => void;
}

const ERROR = "state-error";

/** The API asks for the acknowledgment when a move to active meets research level or an animal-derived item. */
function mayNeedAck(p: Protocol, target: State): boolean {
  return target === "active" && (p.level === "research" || p.interventions.some((i) => i.provenance === "animal-derived"));
}

/** The place of the first intervention by interval without a first day, or -1: only a draft may lack it. */
const lacksFirstDay = (p: Protocol): number =>
  p.interventions.findIndex((i) => i.cadence?.mode === "interval" && !i.cadence_start);

export function ProtocolStateChange({ protocol, t, onSaved }: Props) {
  const options = NEXT[protocol.state];
  const [chosen, setChosen] = useState<State | "">("");
  const target = chosen !== "" && options.includes(chosen) ? chosen : (options[0] ?? "active");
  // A draft is edited in place, so the version number does not change: key on what the API judges.
  const content = JSON.stringify([protocol.level, protocol.interventions]);
  const [error, setError] = useState("");
  const ra = useReasonAck(mayNeedAck(protocol, target));
  const { reset } = ra;
  // A statement captured for other content must not be acknowledged here.
  useEffect(() => {
    reset();
    // The sentence tells the user to read a statement and tick a box that are now gone.
    setError((e) => (e === t.ackNeeded ? "" : e));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [protocol.id, protocol.latest_version, content, target]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const alert = useRef<HTMLParagraphElement | null>(null);

  function refuse(text: string, field?: string) {
    setError(text);
    if (field) document.getElementById(field)?.focus();
    else queueMicrotask(() => alert.current?.focus());
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setStatus("");
    if (protocol.state === "draft" && protocol.level === "") {
      refuse(t.needLevelFirst);
      return;
    }
    const dayless = lacksFirstDay(protocol);
    if (dayless >= 0) {
      refuse(t.needFirstDayFirst.replace("{n}", String(dayless + 1)));
      return;
    }
    const missing = ra.check(t.reasonRequired, "state-reason");
    if (missing) {
      refuse(missing.text, missing.field);
      return;
    }
    setBusy(true);
    setError("");
    try {
      const res = await patchProtocol(String(protocol.id), { state: target, ...ra.extras() });
      if (res.data) {
        ra.clear();
        setChosen("");
        setStatus(t.stateChanged);
        onSaved(res.data);
      } else {
        ra.refused(res.detail);
        refuse(saveProblem(res, t));
      }
    } catch {
      refuse(t.saveFailed);
    } finally {
      setBusy(false);
    }
  }

  if (options.length === 0 && status === "") return null;
  const words = stateWords(t);
  return (
    <section aria-labelledby="state-heading" className="space-y-3">
      <h2 id="state-heading" className="text-xl font-semibold">
        {t.stateChangeHeading}
      </h2>
      <p>{protocol.state === "draft" ? t.leaveDraftIntro : t.stateChangeIntro}</p>
      {options.length > 0 && (
        <form onSubmit={submit} noValidate className="space-y-3">
          <div className="space-y-1">
            <label htmlFor="state-target" className="block font-medium">
              {t.stateTargetLabel}
            </label>
            <select
              id="state-target"
              value={target}
              onChange={(e) => setChosen(e.target.value as State)}
              className="w-full min-h-11 rounded border p-2"
            >
              {options.map((s) => (
                <option key={s} value={s}>
                  {words[s]}
                </option>
              ))}
            </select>
          </div>
          <ReasonAckFields state={ra} t={t} prefix="state" errorId={ERROR} />
          <p id={ERROR} ref={alert} tabIndex={-1} role="alert" className="font-semibold text-red-800 dark:text-red-300">
            {error}
          </p>
          <button type="submit" disabled={busy} className="min-h-11 rounded border px-4 py-2 font-medium">
            {busy ? t.working : t.stateChangeButton}
          </button>
        </form>
      )}
      <p role="status" aria-live="polite" className="font-semibold">
        {status}
      </p>
    </section>
  );
}
