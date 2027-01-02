// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { AboutMeForm } from "@/components/AboutMeForm";
import { aboutStrings } from "@/lib/about-strings";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { useDemoSite } from "@/lib/demo";

/** About me: date of birth, sex and height, all optional (MVP1 1.2 part 1). */
export default function AboutMePage() {
  const t = aboutStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const site = useDemoSite();
  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-4 p-4 pb-20 sm:p-8 sm:pb-20">
      <h1 className="text-2xl font-bold">{t.title}</h1>
      <p>{t.intro}</p>
      {site && <p className="font-semibold">{t[site]}</p>}
      <AboutMeForm t={t} />
    </main>
  );
}
