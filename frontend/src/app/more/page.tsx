// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { aboutStrings } from "@/lib/about-strings";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { moreStrings } from "@/lib/i18n";

// More: every section the bottom bar has no room for.
export default function MorePage() {
  const locale = useBrowserLocale();
  const t = moreStrings[locale];
  useDocumentTitle(t.title);
  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-4 p-4 pb-20 sm:p-8">
      <h1 className="text-2xl font-bold">{t.title}</h1>
      <p>{t.intro}</p>
      <ul className="space-y-2">
        {[{ href: "/about-me", label: aboutStrings[locale].title }, ...t.sections].map((s) => (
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
