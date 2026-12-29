// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import type { NutritionStrings } from "@/lib/i18n";
import { fetchTdee, type Missing } from "@/lib/nutrition";

type State = "loading" | "error" | Missing[];

/** The TDEE read: never a number (Q153), only the API's list of missing inputs as words. */
export function TdeePanel({ t }: { t: NutritionStrings }) {
  const [state, setState] = useState<State>("loading");

  useEffect(() => {
    let live = true;
    fetchTdee()
      .then((res) => live && setState(res.data ? res.data.missing : "error"))
      .catch(() => live && setState("error"));
    return () => {
      live = false;
    };
  }, []);

  if (state === "loading") return <p>{t.loading}</p>;
  if (state === "error") return <p>{t.loadError}</p>;
  return (
    <div className="space-y-2">
      <p className="font-medium">{t.tdeeNone}</p>
      <p>{t.tdeeMissingIntro}</p>
      <ul className="list-disc space-y-1 pl-5">
        {state.map((m) => (
          <li key={m.code}>
            {m.message}
            {m.fields && m.fields.length > 0 ? ` ${t.tdeeFields} ${m.fields.map((f) => t.profileFields[f] ?? f).join(", ")}.` : ""}
          </li>
        ))}
      </ul>
    </div>
  );
}
