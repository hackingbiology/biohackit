// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { intakesStrings, type IntakesStrings } from "@/lib/i18n";
import { fetchIntakes, intakeNames, type Intake, type IntakeGroup, type NoSchedule } from "@/lib/intakes";
import { localDate } from "@/lib/today";
import { IntakeRow } from "./IntakeRow";

type Load = "loading" | "error" | "badDate" | "ready";
type Message = "alreadyMarked" | "cleared" | "loadError";
type Reading = { load: Load; groups: IntakeGroup[] };

/** What is never due because it has no schedule, each with the way to add one. */
function NoScheduleSection({ rows, t }: { rows: NoSchedule[]; t: IntakesStrings }) {
  const several = new Set(rows.map((r) => r.protocol)).size > 1;
  return (
    <section aria-labelledby="no-schedule">
      <h2 id="no-schedule" className="mb-2 text-lg font-semibold">
        {t.noSchedule}
      </h2>
      <ul className="space-y-2">
        {rows.map((r) => (
          <li
            key={`${r.protocol}/${r.intervention_key}`}
            className="break-words rounded-lg border border-slate-200 p-3 dark:border-slate-700"
          >
            <p>{r.schedule === "" ? r.intervention : `${r.intervention} — ${r.schedule}`}</p>
            {several && <p className="text-sm">{r.protocol_title}</p>}
            <Link
              href={`/protocols/${r.protocol}`}
              aria-label={`${t.addSchedule}: ${r.intervention}${several ? `, ${r.protocol_title}` : ""}`}
              className="inline-flex min-h-11 items-center underline underline-offset-4"
            >
              {t.addSchedule}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

// Daily check-off of due intakes: read-only plan data, one state per intake.
export default function IntakesPage() {
  const t = intakesStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const [date, setDate] = useState(() => localDate());
  const [load, setLoad] = useState<Load>("loading");
  const [groups, setGroups] = useState<IntakeGroup[]>([]);
  const [noSchedule, setNoSchedule] = useState<NoSchedule[]>([]);
  const [hasSchedule, setHasSchedule] = useState(true);
  const [message, setMessage] = useState<Message | null>(null);
  const messageRef = useRef<HTMLParagraphElement>(null);
  // States saved or cleared (null) in this session, by `mark_url`. A read that finishes later
  // must not overwrite them.
  const saved = useRef(new Map<string, string | null>());
  const shownDate = useRef(date);
  const lastRead = useRef(0);

  // Reads a day and shows it; null when another day or a later read has taken its place.
  const read = useCallback(async (day: string): Promise<Reading | null> => {
    if (day !== shownDate.current) return null;
    lastRead.current += 1;
    const turn = lastRead.current;
    const res = await fetchIntakes(day).catch(() => null);
    if (turn !== lastRead.current) return null;
    if (!res?.data) return { load: res?.status === 400 ? "badDate" : "error", groups: [] };
    const found = res.data.groups.map((g) => ({
      ...g,
      intakes: g.intakes.map((i) => {
        const mine = saved.current.get(i.mark_url);
        return mine === undefined ? i : { ...i, state: mine };
      }),
    }));
    setGroups(found);
    setNoSchedule(res.data.no_schedule);
    setHasSchedule(res.data.has_schedule);
    return { load: "ready", groups: found };
  }, []);

  useEffect(() => {
    shownDate.current = date;
    setLoad("loading");
    setMessage(null);
    void read(date).then((done) => done && setLoad(done.load));
  }, [date, read]);

  // The row that had the focus can be gone after a reload: the message takes it (WCAG 2.4.3).
  useEffect(() => {
    if (message !== null) messageRef.current?.focus();
  }, [message]);

  function onSaved(url: string, state: string | null) {
    saved.current.set(url, state);
    setGroups((all) =>
      all.map((g) => ({
        ...g,
        intakes: g.intakes.map((i) => (i.mark_url === url ? { ...i, state } : i)),
      })),
    );
  }

  // A cleared mark of an earlier plan leaves the list, and the present plan asks the intake again.
  async function onCleared(url: string) {
    setMessage(null);
    onSaved(url, null);
    const done = await read(date);
    if (!done) return;
    if (done.load !== "ready") return setMessage("loadError");
    if (!done.groups.some((g) => g.intakes.some((i) => i.mark_url === url))) setMessage("cleared");
  }

  async function onAlreadyMarked() {
    setMessage(null);
    saved.current.clear();
    const done = await read(date);
    if (done) setMessage(done.load === "ready" ? "alreadyMarked" : "loadError");
  }

  const due = groups
    .map((g) => ({ ...g, intakes: g.intakes.filter((i) => !i.marked_before_change) }))
    .filter((g) => g.intakes.length > 0);
  const before = groups.flatMap((g) => g.intakes.filter((i) => i.marked_before_change));
  const names = intakeNames(
    [...due.flatMap((g) => g.intakes), ...before].map((i) => ({
      mark_url: i.mark_url,
      name: i.intervention,
    })),
    t.occurrence,
  );

  const rows = (intakes: Intake[]) => (
    <ul className="space-y-2">
      {intakes.map((i) => (
        <IntakeRow
          key={i.mark_url}
          t={t}
          intake={i}
          name={names.get(i.mark_url) ?? i.intervention}
          onSaved={onSaved}
          onCleared={onCleared}
          onAlreadyMarked={onAlreadyMarked}
        />
      ))}
    </ul>
  );

  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-4 px-4 py-6 pb-20">
      <h1 className="text-2xl font-bold">{t.title}</h1>
      <p>{t.intro}</p>
      <label className="block font-medium">
        {t.dateLabel}
        <input
          type="date"
          value={date}
          onChange={(e) => e.target.value && setDate(e.target.value)}
          className="mt-1 block min-h-11 rounded border border-slate-700 dark:border-slate-400 px-2"
        />
      </label>
      {message !== null && (
        <p ref={messageRef} tabIndex={-1} role="alert">
          {t[message]}
        </p>
      )}
      {load === "loading" && <p role="status">{t.loading}</p>}
      {load === "error" && <p role="alert">{t.loadError}</p>}
      {load === "badDate" && <p role="alert">{t.badDate}</p>}
      {load === "ready" && due.length === 0 && (
        <p>{noSchedule.length > 0 && !hasSchedule ? t.emptyNoSchedule : t.empty}</p>
      )}
      {load === "ready" &&
        due.map((g, n) => (
          <section key={g.slot} aria-labelledby={`slot-${n}`}>
            <h2 id={`slot-${n}`} className="mb-2 text-lg font-semibold">
              {g.slot === "" ? t.unscheduled : g.slot}
            </h2>
            {rows(g.intakes)}
          </section>
        ))}
      {load === "ready" && before.length > 0 && (
        <section aria-labelledby="before-change">
          <h2 id="before-change" className="mb-2 text-lg font-semibold">
            {t.beforeChange}
          </h2>
          {rows(before)}
        </section>
      )}
      {load === "ready" && noSchedule.length > 0 && <NoScheduleSection rows={noSchedule} t={t} />}
    </main>
  );
}
