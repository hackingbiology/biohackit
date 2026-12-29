// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import type { ProtocolStrings } from "@/lib/i18n";

/** The API names the field of a refusal: `acknowledge: <statement>` (docs/api-protocols.md). */
export const ASKED = "acknowledge: ";

export interface ReasonAck {
  reason: string;
  setReason: (text: string) => void;
  /** The reason was left empty on the last try; the field is marked invalid. */
  missing: boolean;
  /** The checkbox is shown: the page knows it is needed, or the API asked. */
  asked: boolean;
  statement: string;
  /** What the statement was captured for (see `extras`); empty when none. */
  askedKey: string;
  checked: boolean;
  setChecked: (now: boolean) => void;
  /** Null when the reason is given; otherwise marks the field and returns what to say and where to go. */
  check: (text: string, field: string) => { text: string; field: string } | null;
  /** The reason, plus `acknowledge: true` only when the box is shown and the user ticked it. */
  extras: (key?: string) => { reason: string; acknowledge?: true };
  /** Learns from a refusal whether the API asks for the acknowledgment; `key` identifies what was sent. */
  refused: (detail: string, key?: string) => void;
  /** Forgets a captured statement and tick, because the protocol or the target changed. */
  reset: () => void;
  /** After a success the next change starts again with an empty reason and an unticked box. */
  clear: () => void;
}

/** `expected`: the page already knows the move needs the acknowledgment (research level or an animal-derived item). */
export function useReasonAck(expected: boolean): ReasonAck {
  const [reason, setReason] = useState("");
  const [missing, setMissing] = useState(false);
  const [apiAsked, setApiAsked] = useState(false);
  const [statement, setStatement] = useState("");
  const [checked, setChecked] = useState(false);
  const [askedKey, setAskedKey] = useState("");
  const asked = expected || apiAsked;
  return {
    reason,
    setReason,
    missing,
    asked,
    statement,
    askedKey,
    checked,
    setChecked,
    check(text, field) {
      const empty = reason.trim() === "";
      setMissing(empty);
      return empty ? { text, field } : null;
    },
    extras(key = "") {
      const body: { reason: string; acknowledge?: true } = { reason: reason.trim() };
      // Only the API's own statement, shown for the same content, makes the box an acknowledgment.
      if (asked && checked && statement !== "" && key === askedKey) body.acknowledge = true;
      return body;
    },
    refused(detail, key = "") {
      if (!detail.startsWith(ASKED)) return;
      setAskedKey(key);
      setApiAsked(true);
      setStatement(detail.slice(ASKED.length));
      setChecked(false);
    },
    reset() {
      setChecked(false);
      setApiAsked(false);
      setStatement("");
      setAskedKey("");
    },
    clear() {
      setReason("");
      setChecked(false);
      setApiAsked(false);
      setStatement("");
      setAskedKey("");
    },
  };
}

interface Props {
  state: ReasonAck;
  t: ProtocolStrings;
  /** Id prefix of the fields; the reason field is `<prefix>-reason`. */
  prefix: string;
  /** Id of the alert that carries the message about the reason. */
  errorId: string;
}

/** The required reason and, when asked, the acknowledgment with the API's statement. */
export function ReasonAckFields({ state, t, prefix, errorId }: Props) {
  const hintId = `${prefix}-reason-hint`;
  const statementId = `${prefix}-ack-statement`;
  return (
    <>
      <div className="space-y-1">
        <label htmlFor={`${prefix}-reason`} className="block font-medium">
          {t.reasonLabel}
        </label>
        <p id={hintId} className="text-sm">
          {t.reasonHint}
        </p>
        <textarea
          id={`${prefix}-reason`}
          rows={3}
          required
          aria-required="true"
          aria-invalid={state.missing}
          aria-describedby={state.missing ? `${hintId} ${errorId}` : hintId}
          value={state.reason}
          onChange={(e) => state.setReason(e.target.value)}
          className="w-full rounded border p-2"
        />
      </div>
      {state.asked && (
        <div className="space-y-1">
          <p id={statementId}>{state.statement === "" ? t.ackExpected : state.statement}</p>
          {state.statement !== "" && (
            <label className="flex items-start gap-2 py-1">
              <input
                id={`${prefix}-ack`}
                type="checkbox"
                checked={state.checked}
                onChange={(e) => state.setChecked(e.target.checked)}
                aria-describedby={statementId}
                className="mt-1 h-5 w-5"
              />
              <span>{t.ackLabel}</span>
            </label>
          )}
        </div>
      )}
    </>
  );
}
