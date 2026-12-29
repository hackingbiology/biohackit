// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import type { TherapiesStrings } from "@/lib/i18n";
import { generateSessions, type Therapy } from "@/lib/therapies";
import { fieldClass } from "./fields";

/** Words for a refused request: the API's own plain text for a 400, fixed text for 404 and 429. */
export function refusalText(t: TherapiesStrings, status: number, detail: string): string {
  if (status === 404) return t.sessionGone;
  if (status === 429) return t.tooMany;
  return status === 400 && detail ? detail : t.saveError;
}

/** Create the pending sessions of a date window. Both days are required and nothing is filled in. */
export function GenerateForm({
  t,
  therapy,
  onCreated,
}: {
  t: TherapiesStrings;
  therapy: Therapy;
  onCreated: () => void;
}) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [done, setDone] = useState("");
  const id = `therapy-${therapy.id}`;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setProblem("");
    setDone("");
    if (!from || !to) return setProblem(t.needWindow);
    if (from > to) return setProblem(t.windowReversed);
    setBusy(true);
    try {
      const res = await generateSessions(therapy.id, from, to);
      if (res.data) {
        setDone(res.data.length === 0 ? t.noneInWindow : t.sessionsCreated);
        onCreated();
      } else setProblem(refusalText(t, res.status, res.detail));
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={submit}
      noValidate
      className="space-y-2"
      aria-label={`${t.createLegend} (${therapy.therapy_type_name})`}
    >
      <div className="space-y-1">
        <label htmlFor={`${id}-from`} className="block text-sm font-medium">
          {t.fromDate}
        </label>
        <input id={`${id}-from`} type="date" value={from} onChange={(e) => setFrom(e.target.value)} className={fieldClass} />
      </div>
      <div className="space-y-1">
        <label htmlFor={`${id}-to`} className="block text-sm font-medium">
          {t.toDate}
        </label>
        <input id={`${id}-to`} type="date" value={to} onChange={(e) => setTo(e.target.value)} className={fieldClass} />
      </div>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      <p role="status" className="text-sm">
        {done}
      </p>
      <Button type="submit" disabled={busy} className="min-h-11 w-full">
        {busy ? t.working : t.createSessions} ({therapy.therapy_type_name})
      </Button>
    </form>
  );
}
