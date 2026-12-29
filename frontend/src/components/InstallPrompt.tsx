// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { installStrings, pickLocale } from "@/lib/i18n";

export const DISMISS_KEY = "biohack.install-prompt-dismissed";

interface InstallEvent extends Event {
  prompt: () => Promise<void>;
}

export function isDismissed(): boolean {
  try {
    return localStorage.getItem(DISMISS_KEY) === "1";
  } catch {
    return false;
  }
}

export function dismissForGood(): void {
  try {
    localStorage.setItem(DISMISS_KEY, "1");
  } catch {
    // Storage blocked: the prompt then only hides until the next load.
  }
}

export function InstallPrompt() {
  const [event, setEvent] = useState<InstallEvent | null>(null);

  useEffect(() => {
    const onPrompt = (e: Event) => {
      e.preventDefault();
      if (!isDismissed()) setEvent(e as InstallEvent);
    };
    window.addEventListener("beforeinstallprompt", onPrompt);
    return () => window.removeEventListener("beforeinstallprompt", onPrompt);
  }, []);

  if (!event) return null;
  const t = installStrings[pickLocale(navigator.language)];
  const close = () => setEvent(null);
  return (
    <section
      aria-label={t.install}
      className="flex flex-wrap items-center justify-center gap-3 border-t border-slate-200 bg-background p-3 dark:border-slate-700"
    >
      <p className="text-sm">{t.text}</p>
      <Button
        type="button"
        className="min-h-6 min-w-6"
        onClick={() => {
          void event.prompt();
          close();
        }}
      >
        {t.install}
      </Button>
      <Button
        type="button"
        variant="secondary"
        className="min-h-6 min-w-6"
        onClick={() => {
          dismissForGood();
          close();
        }}
      >
        {t.dismiss}
      </Button>
    </section>
  );
}
