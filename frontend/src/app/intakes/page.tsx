// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState } from "react";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { intakesStrings } from "@/lib/i18n";
import { fetchIntakes, intakeNames, type IntakeGroup } from "@/lib/intakes";
import { localDate } from "@/lib/today";
import { IntakeRow } from "./IntakeRow";

type Load = "loading" | "error" | "badDate" | "ready";

// Daily check-off of due intakes: read-only plan data, one state per intake.
export default function IntakesPage() {
  const t = intakesStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const [date, setDate] = useState(() => localDate());
  const [load, setLoad] = useState<Load>("loading");
  const [groups, setGroups] = useState<IntakeGroup[]>([]);
  // States saved or cleared (null) in this session, by `mark_url`. A read that finishes later
  // must not overwrite them.
  const saved = useRef(new Map<string, string | null>());

  useEffect(() => {
    let live = true;
    setLoad("loading");
    fetchIntakes(date)
      .then((res) => {
        if (!live) return;
        if (res.data) {
          setGroups(
            res.data.groups.map((g) => ({
              ...g,
              intakes: g.intakes.map((i) => {
                const mine = saved.current.get(i.mark_url);
                return mine === undefined ? i : { ...i, state: mine };
              }),
            })),
          );
          setLoad("ready");
        } else setLoad(res.status === 400 ? "badDate" : "error");
      })
      .catch(() => live && setLoad("error"));
    return () => {
      live = false;
    };
  }, [date]);

  function onSaved(url: string, state: string | null) {
    saved.current.set(url, state);
    setGroups((all) =>
      all.map((g) => ({
        ...g,
        intakes: g.intakes.map((i) => (i.mark_url === url ? { ...i, state } : i)),
      })),
    );
  }

  const names = intakeNames(
    groups.flatMap((g) => g.intakes.map((i) => ({ mark_url: i.mark_url, name: i.intervention }))),
    t.occurrence,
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
      {load === "loading" && <p role="status">{t.loading}</p>}
      {load === "error" && <p role="alert">{t.loadError}</p>}
      {load === "badDate" && <p role="alert">{t.badDate}</p>}
      {load === "ready" && groups.length === 0 && <p>{t.empty}</p>}
      {load === "ready" &&
        groups.map((g, n) => (
          <section key={g.slot} aria-labelledby={`slot-${n}`}>
            <h2 id={`slot-${n}`} className="mb-2 text-lg font-semibold">
              {g.slot === "" ? t.unscheduled : g.slot}
            </h2>
            <ul className="space-y-2">
              {g.intakes.map((i) => (
                <IntakeRow
                  key={i.mark_url}
                  t={t}
                  intake={i}
                  name={names.get(i.mark_url) ?? i.intervention}
                  onSaved={onSaved}
                />
              ))}
            </ul>
          </section>
        ))}
    </main>
  );
}
