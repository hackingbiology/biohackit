// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { TherapiesStrings } from "@/lib/i18n";
import { fetchSessions, type SessionRow, type Therapy } from "@/lib/therapies";
import { GenerateForm } from "./GenerateForm";
import { SessionControl } from "./SessionControl";

type Sessions =
  | { state: "idle" }
  | { state: "loading"; rows: SessionRow[]; page: number; more: boolean }
  | { state: "error"; rows: SessionRow[]; page: number; more: boolean }
  | { state: "ready"; rows: SessionRow[]; page: number; more: boolean };

/** Create the sessions of a window and mark each stored session, one page at a time. An unmarked session shows "No state". */
export function SessionsPanel({ t, therapy }: { t: TherapiesStrings; therapy: Therapy }) {
  const [sessions, setSessions] = useState<Sessions>({ state: "idle" });
  const [open, setOpen] = useState(false);
  const [announce, setAnnounce] = useState("");
  // A page read that started before a save must not overwrite what the save stored.
  const writes = useRef(0);
  const reads = useRef(0);
  const saved = useRef(new Map<number, { row: SessionRow; at: number }>());
  const id = `therapy-${therapy.id}-sessions`;

  async function load(page: number, before: SessionRow[]) {
    // Page and "more" stay as they were so the "Next sessions" button stays mounted and keeps focus.
    setSessions({ state: "loading", rows: before, page: page - 1, more: true });
    const started = writes.current;
    reads.current += 1;
    const mine = reads.current;
    setAnnounce("");
    const newest = (row: SessionRow) => {
      const mine = saved.current.get(row.id);
      return mine && mine.at > started ? mine.row : row;
    };
    try {
      const res = await fetchSessions(therapy.id, page);
      if (mine !== reads.current) return;
      if (res.data) {
        const rows = [...before, ...res.data.results].map(newest);
        setSessions({ state: "ready", rows, page, more: res.data.next !== null });
      } else setSessions({ state: "error", rows: before, page: page - 1, more: page > 1 });
    } catch {
      if (mine !== reads.current) return;
      setSessions({ state: "error", rows: before, page: page - 1, more: page > 1 });
    }
  }

  function toggle() {
    const failedFirst = sessions.state === "error" && sessions.page === 0;
    if (!open && (sessions.state === "idle" || failedFirst)) void load(1, []);
    setOpen(!open);
  }

  function onSaved(row: SessionRow) {
    writes.current += 1;
    saved.current.set(row.id, { row, at: writes.current });
    setAnnounce(`${t.stateSaved} ${therapy.therapy_type_name} ${row.due_date} #${row.occurrence_index}, ${row.state === null ? t.noState : (t.states[row.state] ?? row.state)} ${t.stateSetAt} ${row.state_set_at}`);
    setSessions((s) => (s.state === "idle" ? s : { ...s, rows: s.rows.map((x) => (x.id === row.id ? row : x)) }));
  }

  const rows = sessions.state === "idle" ? [] : sessions.rows;
  return (
    <div className="space-y-2">
      <Button variant="secondary" className="min-h-11" aria-expanded={open} aria-controls={id} onClick={toggle}>
        {open ? t.hideSessions : t.showSessions} ({therapy.therapy_type_name})
      </Button>
      <div id={id} hidden={!open} className="space-y-3">
        <GenerateForm t={t} therapy={therapy} onCreated={() => void load(1, [])} />
        <p role="status">
          {sessions.state === "loading"
            ? t.sessionsLoading
            : sessions.state === "error"
              ? t.sessionsError
              : sessions.state === "ready" && rows.length === 0
                ? t.noSessions
                : announce}
        </p>
        {rows.length > 0 && (
          <ul className="space-y-2">
            {rows.map((s) => (
              <li key={s.id}>
                <SessionControl t={t} typeName={therapy.therapy_type_name} session={s} onSaved={onSaved} />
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
