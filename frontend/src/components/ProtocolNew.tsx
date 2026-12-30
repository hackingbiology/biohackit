// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useCatalog } from "@/components/CatalogBits";
import { ProtocolForm, saveProblem } from "@/components/ProtocolForm";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import type { Entry } from "@/lib/catalog";
import { protocolStrings } from "@/lib/i18n";
import { createBody, emptyForm, formWithName, type FormState } from "@/lib/protocol-form";
import { createProtocol } from "@/lib/protocols";

const goTo = (href: string): void => window.location.assign(href);

/**
 * The create page: POST /api/protocols/, then the new draft opens (its page lists what is missing).
 * With `?entry=<slug>` the form starts with the name of that catalog entry, and nothing else.
 */
export function ProtocolNew({ open = goTo }: { open?: (href: string) => void }) {
  const t = protocolStrings[useBrowserLocale()];
  useDocumentTitle(t.titleNew);
  const [status, setStatus] = useState("");
  // Null until the address is read, after hydration; empty without an entry.
  const [slug, setSlug] = useState<string | null>(null);
  useEffect(() => setSlug(new URLSearchParams(window.location.search).get("entry") ?? ""), []);
  const { load, data } = useCatalog<Entry>(slug ? `entries/${encodeURIComponent(slug)}/` : null);
  const waiting = slug === null || (slug !== "" && load === "loading");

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
      {slug && !waiting && <p role="status">{data ? t.prefilled : t.prefillFailed}</p>}
      {waiting ? (
        <p role="status">{t.loading}</p>
      ) : (
        <ProtocolForm
          start={data ? formWithName(data.name) : emptyForm()}
          t={t}
          submitLabel={t.createButton}
          onSubmit={create}
          status={status}
          idPrefix="new"
          Heading="h2"
        />
      )}
      <p>
        <Link href="/protocols" className="underline">
          {t.backToList}
        </Link>
      </p>
    </main>
  );
}
