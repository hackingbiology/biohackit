// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { pickLocale, type Locale } from "@/lib/i18n";

/**
 * Locale from the browser's preferred language. The static HTML is English;
 * the preferred language is applied after hydration (no server, so no
 * Accept-Language header to read).
 */
export function useBrowserLocale(): Locale {
  const [locale, setLocale] = useState<Locale>("en");
  useEffect(() => {
    const picked = pickLocale(navigator.languages?.[0] ?? navigator.language);
    document.documentElement.lang = picked;
    setLocale(picked);
    return () => {
      document.documentElement.lang = "en";
    };
  }, []);
  return locale;
}

/** Sets the tab title; static export cannot compute metadata per language. */
export function useDocumentTitle(title: string): void {
  useEffect(() => {
    document.title = title;
  }, [title]);
}
