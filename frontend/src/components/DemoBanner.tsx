// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { useDemoPersonas } from "@/lib/demo";
import { demoStrings, pickLocale, type Locale } from "@/lib/i18n";

/** Shown on every page, only when the backend reports demo mode. */
export function DemoBanner() {
  const [locale, setLocale] = useState<Locale>("en");
  useEffect(() => {
    setLocale(pickLocale(navigator.languages?.[0] ?? navigator.language));
  }, []);
  const personas = useDemoPersonas();
  if (!personas) return null;
  return (
    <div
      role="status"
      lang={locale}
      className="bg-amber-100 px-4 py-2 text-center text-sm font-medium text-amber-950"
    >
      {demoStrings[locale].banner}
    </div>
  );
}
