// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useState } from "react";
import { ProtocolForm, saveProblem } from "@/components/ProtocolForm";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { protocolStrings } from "@/lib/i18n";
import { createBody, emptyForm, type FormState } from "@/lib/protocol-form";
import { createProtocol } from "@/lib/protocols";

const goTo = (href: string): void => window.location.assign(href);

/** The create page: POST /api/protocols/, then the new draft opens (its page lists what is missing). */
export function ProtocolNew({ open = goTo }: { open?: (href: string) => void }) {
  const t = protocolStrings[useBrowserLocale()];
  useDocumentTitle(t.titleNew);
  const [status, setStatus] = useState("");

  async function create(form: FormState): Promise<string | null> {
    const res = await createProtocol(createBody(form));
    if (!res.data) return saveProblem(res, t);
    setStatus(t.created);
    open(`/protocols/${encodeURIComponent(String(res.data.id))}`);
    return null;
  }

  return (
    <main lang={t.lang} className="mx-auto max-w-3xl space-y-4 p-4 sm:p-8">
      <h1 className="text-2xl font-bold">{t.newTitle}</h1>
      <p>{t.newIntro}</p>
      <ProtocolForm start={emptyForm()} t={t} submitLabel={t.createButton} onSubmit={create} status={status} idPrefix="new" Heading="h2" />
      <p>
        <Link href="/protocols" className="underline">
          {t.backToList}
        </Link>
      </p>
    </main>
  );
}
