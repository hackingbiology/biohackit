// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { NutritionStrings } from "@/lib/i18n";
import {
  clearDay,
  fetchDay,
  fetchDays,
  saveDay,
  type AdherenceState,
  type Day,
} from "@/lib/nutrition";
import { localDate } from "@/lib/today";

const RECENT_DAYS = 7;

/** The `RECENT_DAYS` days ending on `today`, as [first, last] ISO dates. */
function recentRange(now: Date): [string, string] {
  const first = new Date(now);
  first.setDate(first.getDate() - (RECENT_DAYS - 1));
  return [localDate(first), localDate(now)];
}

type Entry = "loading" | "error" | "none" | "nodate" | Day;

const stateText = (t: NutritionStrings, state: string | null): string =>
  state === null ? t.noEntry : (t.states[state] ?? state);

function RecentDays({ t, days, failed }: { t: NutritionStrings; days: Day[] | null; failed: boolean }) {
  if (failed) return <p>{t.loadError}</p>;
  if (days === null) return <p>{t.loading}</p>;
  return (
    <ul className="space-y-1">
      {days.map((d) => (
        <li key={d.date}>
          <span className="font-medium">{d.date}</span>: {stateText(t, d.state)}
          {d.note ? ` — ${d.note}` : ""}
        </li>
      ))}
    </ul>
  );
}

/** Pick a day, mark it followed or deviated (with a note), or clear it. No row is never shown as a state. */
export function AdherencePanel({ t }: { t: NutritionStrings }) {
  const [day, setDay] = useState("");
  const [entry, setEntry] = useState<Entry>("loading");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [announce, setAnnounce] = useState("");
  const [recent, setRecent] = useState<Day[] | null>(null);
  const [recentFailed, setRecentFailed] = useState(false);
  const [refresh, setRefresh] = useState(0);
  // Counts finished writes: a read started before one must not overwrite what the write stored.
  const writes = useRef(0);
  const dayNow = useRef("");

  // The local date is known only in the browser (the static HTML has none).
  useEffect(() => setDay(localDate()), []);
  useEffect(() => {
    dayNow.current = day;
  }, [day]);

  useEffect(() => {
    setProblem("");
    setAnnounce("");
    if (!day) {
      setEntry("nodate");
      setNote("");
      return;
    }
    let live = true;
    const started = writes.current;
    setEntry("loading");
    setProblem("");
    fetchDay(day)
      .then((res) => {
        if (!live || writes.current !== started) return;
        if (res.data) {
          setEntry(res.data);
          setNote(res.data.note);
        } else {
          setEntry(res.status === 404 ? "none" : "error");
          setNote("");
        }
      })
      .catch(() => live && writes.current === started && setEntry("error"));
    return () => {
      live = false;
    };
  }, [day]);

  useEffect(() => {
    let live = true;
    const [from, to] = recentRange(new Date());
    fetchDays(from, to)
      .then((res) => {
        if (!live) return;
        setRecent(res.data);
        setRecentFailed(res.data === null);
      })
      .catch(() => live && setRecentFailed(true));
    return () => {
      live = false;
    };
  }, [refresh]);

  async function mark(state: AdherenceState) {
    if (!day) return;
    setBusy(true);
    setProblem("");
    setAnnounce("");
    try {
      const res = await saveDay(day, state, state === "deviated" && note.trim() ? note : null);
      if (res.data) {
        if (dayNow.current === day) {
          writes.current += 1;
          setEntry(res.data);
          setNote(res.data.note);
        }
        setAnnounce(t.daySaved);
        setRefresh(refresh + 1);
      } else setProblem(res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  async function clear() {
    if (!day) return;
    setBusy(true);
    setProblem("");
    setAnnounce("");
    try {
      const res = await clearDay(day);
      if (res.status === 204 || res.status === 404) {
        if (dayNow.current === day) {
          writes.current += 1;
          setEntry("none");
          setNote("");
        }
        setAnnounce(t.dayCleared);
        setRefresh(refresh + 1);
      } else setProblem(res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  const blocked = busy || !day || entry === "loading";
  const known = typeof entry === "object";
  let current = "";
  if (entry === "loading") current = t.loading;
  else if (entry === "error") current = t.loadError;
  else if (entry === "none") current = t.noEntry;
  else if (entry === "nodate") current = t.pickDay;
  else current = stateText(t, entry.state);

  return (
    <div className="space-y-4">
      <div className="space-y-1">
        <label htmlFor="nutrition-day" className="block text-sm font-medium">
          {t.day}
        </label>
        <input
          id="nutrition-day"
          type="date"
          value={day}
          onChange={(e) => setDay(e.target.value)}
          aria-describedby="nutrition-day-hint"
          className="block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-base focus:outline-none focus:ring-2 focus:ring-slate-500"
        />
        <p id="nutrition-day-hint" className="text-sm text-slate-600 dark:text-slate-300">
          {t.dayHint}
        </p>
      </div>
      <p data-testid="day-state" aria-live="polite">
        {current}
      </p>
      <div className="space-y-1">
        <label htmlFor="nutrition-note" className="block text-sm font-medium">
          {t.note}
        </label>
        <textarea
          id="nutrition-note"
          rows={3}
          maxLength={500}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          aria-describedby="nutrition-note-hint"
          className="block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-base focus:outline-none focus:ring-2 focus:ring-slate-500"
        />
        <p id="nutrition-note-hint" className="text-sm text-slate-600 dark:text-slate-300">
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
      <div className="flex flex-col gap-2 sm:flex-row">
        <Button disabled={blocked} onClick={() => mark("followed")} className="min-h-11">
          {t.markFollowed}
        </Button>
        <Button disabled={blocked} onClick={() => mark("deviated")} className="min-h-11">
          {t.markDeviated}
        </Button>
        {known && entry.state !== null && (
          <Button
            variant="secondary"
            disabled={blocked}
            onClick={clear}
            className="min-h-11"
          >
            {t.clearDay}
          </Button>
        )}
      </div>
      <section aria-labelledby="nutrition-recent" className="space-y-2">
        <h3 id="nutrition-recent" className="font-semibold">
          {t.recentHeading}
        </h3>
        <RecentDays t={t} days={recent} failed={recentFailed} />
      </section>
    </div>
  );
}
