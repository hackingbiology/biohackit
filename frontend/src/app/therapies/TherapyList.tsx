// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import type { TherapiesStrings } from "@/lib/i18n";
import { fetchSessions, type SessionRow, type Therapy } from "@/lib/therapies";

type Sessions =
  | { state: "idle" }
  | { state: "loading"; rows: SessionRow[]; page: number; more: boolean }
  | { state: "error"; rows: SessionRow[]; page: number; more: boolean }
  | { state: "ready"; rows: SessionRow[]; page: number; more: boolean };

/** The stored sessions of one therapy, read-only, one page at a time. An unmarked session shows "No state". */
function SessionsPanel({ t, therapy }: { t: TherapiesStrings; therapy: Therapy }) {
  const [sessions, setSessions] = useState<Sessions>({ state: "idle" });
  const [open, setOpen] = useState(false);
  const id = `therapy-${therapy.id}-sessions`;

  async function load(page: number, before: SessionRow[]) {
    // Page and "more" stay as they were so the "Next sessions" button stays mounted and keeps focus.
    setSessions({ state: "loading", rows: before, page: page - 1, more: true });
    try {
      const res = await fetchSessions(therapy.id, page);
      if (res.data) {
        setSessions({ state: "ready", rows: [...before, ...res.data.results], page, more: res.data.next !== null });
      } else setSessions({ state: "error", rows: before, page: page - 1, more: page > 1 });
    } catch {
      setSessions({ state: "error", rows: before, page: page - 1, more: page > 1 });
    }
  }

  function toggle() {
    const failedFirst = sessions.state === "error" && sessions.page === 0;
    if (!open && (sessions.state === "idle" || failedFirst)) void load(1, []);
    setOpen(!open);
  }

  const rows = sessions.state === "idle" ? [] : sessions.rows;
  return (
    <div className="space-y-2">
      <Button variant="secondary" className="min-h-11" aria-expanded={open} aria-controls={id} onClick={toggle}>
        {open ? t.hideSessions : t.showSessions} ({therapy.therapy_type_name})
      </Button>
      <div id={id} hidden={!open} className="space-y-2">
        <p role="status">
          {sessions.state === "loading"
            ? t.sessionsLoading
            : sessions.state === "error"
              ? t.sessionsError
              : sessions.state === "ready" && rows.length === 0
                ? t.noSessions
                : ""}
        </p>
        {rows.length > 0 && (
          <ul className="space-y-1">
            {rows.map((s) => (
              <li key={s.id}>
                {t.dueOn} {s.due_date} #{s.occurrence_index}: {s.state === null ? t.noState : (t.states[s.state] ?? s.state)}
              </li>
            ))}
          </ul>
        )}
        {sessions.state !== "idle" && sessions.more && sessions.page >= 1 && (
          <Button
            variant="secondary"
            className="min-h-11"
            aria-disabled={sessions.state === "loading"}
            onClick={() => sessions.state !== "loading" && load(sessions.page + 1, rows)}
          >
            {t.nextPage} ({therapy.therapy_type_name})
          </Button>
        )}
      </div>
    </div>
  );
}

/** One therapy: its type, schedule start and the stored values, each with its unit. */
export function TherapyList({ t, therapies }: { t: TherapiesStrings; therapies: Therapy[] }) {
  if (therapies.length === 0) return <p>{t.noTherapies}</p>;
  return (
    <ul className="space-y-4">
      {therapies.map((th) => (
        <li key={th.id} className="space-y-2 rounded-lg border border-slate-200 p-3 dark:border-slate-700">
          <p className="font-medium">
            {th.therapy_type_name}, {t.startsOn} {th.start_date}
          </p>
          {th.values.length === 0 ? (
            <p>{t.noValues}</p>
          ) : (
            <ul>
              {th.values.map((v) => (
                <li key={v.parameter}>
                  {v.parameter}: {v.value} {v.unit}
                </li>
              ))}
            </ul>
          )}
          <SessionsPanel t={t} therapy={th} />
        </li>
      ))}
    </ul>
  );
}
