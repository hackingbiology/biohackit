// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useCallback, useEffect, useState } from "react";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { therapiesStrings } from "@/lib/i18n";
import { fetchTherapies, fetchTypes, type Therapy, type TherapyType } from "@/lib/therapies";
import { TherapyForm } from "./TherapyForm";
import { TherapyList } from "./TherapyList";
import { TypeForm } from "./TypeForm";

type Loaded = { state: "loading" } | { state: "error" } | { state: "ready"; types: TherapyType[]; therapies: Therapy[] };

// Therapies (M04 TG-g part 2a): the user's own therapy types, their set-up therapies and stored sessions.
// No default value, range or dose exists here. IT/ZH fall back to EN, so the content carries lang="en" (WCAG 3.1.2).
export default function TherapiesPage() {
  const t = therapiesStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const [loaded, setLoaded] = useState<Loaded>({ state: "loading" });

  const load = useCallback(async () => {
    try {
      const [types, therapies] = await Promise.all([fetchTypes(), fetchTherapies()]);
      if (types.data && therapies.data) setLoaded({ state: "ready", types: types.data, therapies: therapies.data });
      else setLoaded({ state: "error" });
    } catch {
      setLoaded({ state: "error" });
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-8 p-4 pb-20 sm:p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p>{t.intro}</p>
      </div>
      {loaded.state === "loading" && <p>{t.loading}</p>}
      {loaded.state === "error" && <p role="alert">{t.loadError}</p>}
      {loaded.state === "ready" && (
        <>
          <section aria-labelledby="therapies-type" className="space-y-3">
            <h2 id="therapies-type" className="text-xl font-semibold">
              {t.typeHeading}
            </h2>
            <TypeForm t={t} onAdded={load} />
          </section>
          <section aria-labelledby="therapies-setup" className="space-y-3">
            <h2 id="therapies-setup" className="text-xl font-semibold">
              {t.setupHeading}
            </h2>
            <TherapyForm t={t} types={loaded.types} onAdded={load} />
          </section>
          <section aria-labelledby="therapies-list" className="space-y-3">
            <h2 id="therapies-list" className="text-xl font-semibold">
              {t.listHeading}
            </h2>
            <TherapyList t={t} therapies={loaded.therapies} />
          </section>
        </>
      )}
    </main>
  );
}
