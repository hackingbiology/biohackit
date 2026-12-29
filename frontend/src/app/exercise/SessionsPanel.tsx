// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { ExerciseStrings } from "@/lib/i18n";
import {
  SESSION_STATES,
  clearSession,
  fetchSessions,
  saveSession,
  type Session,
  type SessionState,
} from "@/lib/exercise";
import { localDate } from "@/lib/today";

const fieldClass =
  "block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-base focus:outline-none focus:ring-2 focus:ring-slate-500";

const stateText = (t: ExerciseStrings, state: string | null): string =>
  state === null ? t.noState : (t.states[state] ?? state);

/** One session: its stored state (or no state), a note, the four states and clear. Nothing is marked for the user. */
function SessionRow({ t, first, label }: { t: ExerciseStrings; first: Session; label: string }) {
  const [session, setSession] = useState(first);
  const [note, setNote] = useState(first.note);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [announce, setAnnounce] = useState("");
  const noteRef = useRef<HTMLTextAreaElement>(null);
  const id = `exercise-${first.kind}-${first.occurrence_index}`;

  async function mark(state: SessionState) {
    setBusy(true);
    setProblem("");
    setAnnounce("");
    try {
      const res = await saveSession(session, state, note.trim() ? note : null);
      if (res.data) {
        setSession(res.data);
        setNote(res.data.note);
        setAnnounce(t.sessionSaved);
      } else setProblem(res.status === 404 ? t.notDue : res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  async function clear() {
    setBusy(true);
    setProblem("");
    setAnnounce("");
    try {
      const res = await clearSession(session);
      if (res.status === 204 || res.status === 404) {
        setSession({ ...session, state: null, note: "", state_set_at: null });
        setNote("");
        setAnnounce(t.sessionCleared);
        // Clear disables itself now: keep keyboard focus on a stable control (WCAG 2.4.3).
        noteRef.current?.focus();
      } else setProblem(res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="space-y-3 rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <p className="font-medium">
        {label}: <span data-testid={`${id}-state`}>{stateText(t, session.state)}</span>
      </p>
      <div className="space-y-1">
        <label htmlFor={`${id}-note`} className="block text-sm font-medium">
          {t.note} ({label})
        </label>
        <textarea
          id={`${id}-note`}
          ref={noteRef}
          rows={2}
          maxLength={500}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          aria-describedby={`${id}-note-hint`}
          className={fieldClass}
        />
        <p id={`${id}-note-hint`} className="text-sm text-slate-600 dark:text-slate-300">
          {t.noteHint}
        </p>
      </div>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      <p role="status" className="text-sm">
        {announce}
      </p>
      <div className="grid grid-cols-2 gap-2 sm:flex">
        {SESSION_STATES.map((s) => (
          <Button
            key={s}
            variant={session.state === s ? "primary" : "secondary"}
            aria-pressed={session.state === s}
            aria-label={`${t.states[s]} (${label})`}
            aria-disabled={busy}
            onClick={() => !busy && mark(s)}
            className={`min-h-11 ${busy ? "opacity-50" : ""}`}
          >
            {t.states[s]}
          </Button>
        ))}
        <Button
            variant="ghost"
            aria-label={`${t.clear} (${label})`}
            disabled={busy || session.state === null}
            onClick={clear}
            className="min-h-11"
          >
            {t.clear}
          </Button>
      </div>
    </li>
  );
}

type Load = "nodate" | "loading" | "error" | Session[];

/** The sessions of one day as the API lists them; a day with none says so. A session never marked has no state. */
export function SessionsPanel({ t, version }: { t: ExerciseStrings; version: number }) {
  const [day, setDay] = useState("");
  const [load, setLoad] = useState<Load>("nodate");

  // The local date is known only in the browser (the static HTML has none).
  useEffect(() => setDay(localDate()), []);

  useEffect(() => {
    if (!day) {
      setLoad("nodate");
      return;
    }
    let live = true;
    setLoad("loading");
    fetchSessions(day)
      .then((res) => live && setLoad(res.data ?? "error"))
      .catch(() => live && setLoad("error"));
    return () => {
      live = false;
    };
  }, [day, version]);

  const rows = Array.isArray(load) ? load : [];
  const perKind = (kind: string) => rows.filter((s) => s.kind === kind).length;
  let body: React.ReactNode;
  if (load === "nodate") body = <p>{t.pickDay}</p>;
  else if (load === "loading") body = <p>{t.loading}</p>;
  else if (load === "error") body = <p>{t.loadError}</p>;
  else if (load.length === 0) body = <p>{t.noSessions}</p>;
  else
    body = (
      <ul className="space-y-3">
        {load.map((s) => (
          <SessionRow
            key={`${s.date}-${s.kind}-${s.occurrence_index}`}
            t={t}
            first={s}
            label={
              perKind(s.kind) > 1
                ? `${t.kinds[s.kind] ?? s.kind}, ${t.occurrence} ${s.occurrence_index}`
                : (t.kinds[s.kind] ?? s.kind)
            }
          />
        ))}
      </ul>
    );

  return (
    <div className="space-y-4">
      <div className="space-y-1">
        <label htmlFor="exercise-day" className="block text-sm font-medium">
          {t.day}
        </label>
        <input
          id="exercise-day"
          type="date"
          value={day}
          onChange={(e) => setDay(e.target.value)}
          aria-describedby="exercise-day-hint"
          className={fieldClass}
        />
        <p id="exercise-day-hint" className="text-sm text-slate-600 dark:text-slate-300">
          {t.dayHint}
        </p>
      </div>
      {body}
    </div>
  );
}
