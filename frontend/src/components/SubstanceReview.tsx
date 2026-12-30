// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useState } from "react";
import { CodeReviewList } from "@/components/CodeReviewList";
import { useLoaded } from "@/components/ProtocolBits";
import { useStaffList } from "@/components/SubstanceReviewBits";
import { SubstanceReviewQueue } from "@/components/SubstanceReviewQueue";
import { SynonymApproval } from "@/components/SynonymApproval";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { reviewStrings } from "@/lib/i18n";
import { fetchReviewQueue, fetchSubstances, fetchSynonyms } from "@/lib/substances";

/** The staff page: the open review queue, the unreviewed synonyms and the catalog entries without a clear code. */
export function SubstanceReview() {
  const locale = useBrowserLocale();
  const t = reviewStrings[locale];
  useDocumentTitle(t.title);
  const queue = useStaffList(fetchReviewQueue);
  const synonyms = useStaffList(fetchSynonyms);
  const catalogLoad = useLoaded("substances", fetchSubstances);
  const catalog = catalogLoad.data ?? [];
  const [kept, setKept] = useState<ReadonlySet<number>>(new Set());
  const nameOf = (id: number) => catalog.find((s) => s.id === id)?.name ?? `${t.substanceNumber} ${id}`;

  const loads = [queue.load, synonyms.load, catalogLoad.load];
  const forbidden = loads.includes("forbidden");
  const signedOut = !forbidden && loads.includes("signedOut");
  const failed = !forbidden && !signedOut && loads.includes("error");
  const loading = loads.includes("loading");
  const ready = !forbidden && !signedOut && !failed && !loading;
  return (
    <main lang={t.lang} className="mx-auto max-w-3xl space-y-6 p-4 sm:p-8">
      <h1 className="text-2xl font-bold">{t.heading}</h1>
      <p>{t.intro}</p>
      <p>
        <Link href="/substances" className="underline">
          {t.back}
        </Link>
      </p>
      {loading && !forbidden && <p role="status">{t.loading}</p>}
      {forbidden && <p role="alert">{t.forbidden}</p>}
      {signedOut && (
        <p role="alert">
          {t.signIn}{" "}
          <Link href="/sign-in" className="underline">
            {t.signInLink}
          </Link>
        </p>
      )}
      {failed && <p role="alert">{t.genericError}</p>}
      {ready && (
        <>
          <SubstanceReviewQueue rows={queue.rows} setRows={queue.setRows} t={t} catalog={catalog} />
          <SynonymApproval
            rows={synonyms.rows}
            setRows={synonyms.setRows}
            t={t}
            nameOf={nameOf}
            keep={kept}
            onKeep={(id) => setKept((now) => new Set(now).add(id))}
          />
          <CodeReviewList t={t} />
        </>
      )}
    </main>
  );
}
