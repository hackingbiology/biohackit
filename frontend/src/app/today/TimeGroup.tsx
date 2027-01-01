// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useId, useRef, type ReactNode } from "react";
import { Button } from "@/components/ui/Button";
import type { TodayStrings } from "@/lib/i18n";

/** What the last action on a time of day did; `n` is the number the server gave. */
export type Notice =
  | { kind: "marked" | "undone"; n: number }
  | { kind: "failed" | "tooMany" };

interface Props {
  /** The words of the plan; null for intakes without a set time, which get no button. */
  time: string | null;
  /** How many intakes one action would mark, and how many the group lists. */
  unmarked: number;
  total: number;
  notice: Notice | null;
  canUndo: boolean;
  markBusy: boolean;
  undoBusy: boolean;
  onMark: () => void;
  onUndo: () => void;
  t: TodayStrings;
  tooMany: string;
  /** The rows of the intakes. */
  children: ReactNode;
}

/** The intakes of one time of day, with one action for all those not marked yet. */
export function TimeGroup(props: Props) {
  const { time, unmarked, total, notice, t } = props;
  const headingId = useId();
  const noticeRef = useRef<HTMLParagraphElement>(null);

  // The button that was pressed is gone after a success: the message takes the focus
  // (WCAG 2.4.3). After a failure the button is still there and keeps it.
  useEffect(() => {
    if (notice?.kind === "marked" || notice?.kind === "undone") noticeRef.current?.focus();
  }, [notice]);

  const label = (unmarked === total ? t.markAll : t.markOthers).replace("{n}", String(unmarked));
  return (
    <section aria-labelledby={headingId} className="mb-4">
      <h3 id={headingId} className="mb-2 break-words font-semibold">
        {time ?? t.noSetTime}
      </h3>
      {time !== null && (
        <div className="mb-2">
          <p ref={noticeRef} tabIndex={-1} role="status">
            {notice?.kind === "marked" && t.groupMarked.replace("{n}", String(notice.n))}
            {notice?.kind === "undone" && t.groupUndone.replace("{n}", String(notice.n))}
          </p>
          {(notice?.kind === "failed" || notice?.kind === "tooMany") && (
            <p role="alert">{notice.kind === "failed" ? t.markError : props.tooMany}</p>
          )}
          {props.canUndo && (
            <Button
              variant="secondary"
              className="mt-2 min-h-11 min-w-11"
              aria-label={`${t.undo}: ${time}`}
              aria-disabled={props.undoBusy}
              onClick={props.onUndo}
            >
              {t.undo}
            </Button>
          )}
          {unmarked >= 2 && (
            <Button
              className="mt-2 min-h-11 max-w-full"
              aria-label={`${label}: ${time}`}
              aria-disabled={props.markBusy}
              onClick={props.onMark}
            >
              {label}
            </Button>
          )}
        </div>
      )}
      <ul className="space-y-2">{props.children}</ul>
    </section>
  );
}
