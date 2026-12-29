// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { moreStrings } from "@/lib/i18n";

// More: every section the bottom bar has no room for. IT/ZH fall back to EN, so the content carries lang="en".
export default function MorePage() {
  const t = moreStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-4 p-4 pb-20 sm:p-8">
      <h1 className="text-2xl font-bold">{t.title}</h1>
      <p>{t.intro}</p>
      <ul className="space-y-2">
        {t.sections.map((s) => (
          <li key={s.href}>
            <Link href={s.href} className="flex min-h-11 items-center font-semibold underline underline-offset-4">
              {s.label}
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
