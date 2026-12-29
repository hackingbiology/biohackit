// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useRouter } from "next/navigation";
import { UsernameForm } from "@/components/UsernameForm";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { usernameStrings } from "@/lib/i18n";
import { safeNext } from "@/lib/safe-next";

function nextPath(): string {
  const next = new URLSearchParams(window.location.search).get("next");
  return safeNext(next, window.location.origin);
}

// Shown once after the first sign-in (RequireSignIn sends users without a
// username here). Pre-filled from the social handle when there is one.
export default function ChooseUsernamePage() {
  const router = useRouter();
  const t = usernameStrings[useBrowserLocale()];
  useDocumentTitle(t.title);

  return (
    <main className="mx-auto max-w-sm space-y-6 p-6 sm:p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">{t.intro}</p>
      </div>
      <UsernameForm
        saveLabel={t.save}
        onSaved={() => router.replace(nextPath())}
      />
    </main>
  );
}
