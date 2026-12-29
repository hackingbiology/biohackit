// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { nutritionStrings } from "@/lib/i18n";
import { AdherencePanel } from "./AdherencePanel";
import { PlanForm } from "./PlanForm";
import { TdeePanel } from "./TdeePanel";

// Nutrition (M04 TG-h part 2): the declared plan, the daily followed/deviated log and the TDEE read.
// IT/ZH fall back to EN strings, so the page content carries lang="en" (WCAG 3.1.2).
export default function NutritionPage() {
  const t = nutritionStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-8 p-4 pb-20 sm:p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p>{t.intro}</p>
      </div>
      <section aria-labelledby="nutrition-plan" className="space-y-3">
        <h2 id="nutrition-plan" className="text-xl font-semibold">
          {t.planHeading}
        </h2>
        <PlanForm t={t} />
      </section>
      <section aria-labelledby="nutrition-log" className="space-y-3">
        <h2 id="nutrition-log" className="text-xl font-semibold">
          {t.adherenceHeading}
        </h2>
        <AdherencePanel t={t} />
      </section>
      <section aria-labelledby="nutrition-tdee" className="space-y-3">
        <h2 id="nutrition-tdee" className="text-xl font-semibold">
          {t.tdeeHeading}
        </h2>
        <TdeePanel t={t} />
      </section>
    </main>
  );
}
