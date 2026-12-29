// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import type { TherapiesStrings } from "@/lib/i18n";
import type { Therapy } from "@/lib/therapies";
import { SessionsPanel } from "./SessionsPanel";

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
