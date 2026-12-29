// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { exerciseStrings } from "@/lib/i18n";
import { useState } from "react";
import { ProfileForm } from "./ProfileForm";
import { SessionsPanel } from "./SessionsPanel";

// Exercise (M04 TG-j part 2): the declared activity profile and the day's sessions, marked by the user.
// No sets, load, duration, intensity or MET exist here. IT/ZH fall back to EN, so the content carries lang="en" (WCAG 3.1.2).
export default function ExercisePage() {
  const t = exerciseStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const [version, setVersion] = useState(0);
  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-8 p-4 pb-20 sm:p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p>{t.intro}</p>
      </div>
      <section aria-labelledby="exercise-profile" className="space-y-3">
        <h2 id="exercise-profile" className="text-xl font-semibold">
          {t.profileHeading}
        </h2>
        <ProfileForm t={t} onSaved={() => setVersion((v) => v + 1)} />
      </section>
      <section aria-labelledby="exercise-sessions" className="space-y-3">
        <h2 id="exercise-sessions" className="text-xl font-semibold">
          {t.sessionsHeading}
        </h2>
        <SessionsPanel t={t} version={version} />
      </section>
    </main>
  );
}
