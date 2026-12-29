// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { offlineStrings, pickLocale } from "@/lib/i18n";

export default function OfflinePage() {
  const [lang, setLang] = useState<string>("en");
  useEffect(() => setLang(navigator.language), []);
  const locale = pickLocale(lang);
  const t = offlineStrings[locale];
  return (
    <main lang={locale} className="mx-auto flex max-w-xl flex-col gap-4 p-6">
      <h1 className="text-2xl font-bold">{t.title}</h1>
      <p>{t.body}</p>
      <p>{t.works}</p>
      <Button type="button" className="self-start" onClick={() => window.location.reload()}>
        {t.retry}
      </Button>
    </main>
  );
}
