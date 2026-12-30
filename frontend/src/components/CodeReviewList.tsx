// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { EntryLink } from "@/components/CatalogBits";
import { problemText } from "@/components/SubstanceReviewBits";
import { fetchCodeReview, type CodeReviewLine, type Page } from "@/lib/catalog";
import { fill } from "@/lib/catalog-strings";
import type { ReviewStrings } from "@/lib/i18n";
import type { Fetched } from "@/lib/protocols";

const button = "min-h-11 rounded border px-4 py-2 font-medium";
type Answer = Fetched<Omit<Page<CodeReviewLine>, "sources">>;
const NO_ANSWER: Answer = { status: 0, data: null, detail: "" };

function CodeRow({ row, t }: { row: CodeReviewLine; t: ReviewStrings }) {
  return (
    <li className="space-y-2 rounded border border-slate-700 p-3 break-words">
      <p lang="en">
        <EntryLink entry={row.entry} />
      </p>
      <p>
        {t.codesOutcome} {t.outcomeNames[row.outcome] ?? t.outcomeUnknown}
      </p>
      <p>{t.codesFound}</p>
      <ul className="list-disc space-y-1 pl-5">
        {row.found.map((f) => (
          <li key={f.name}>
            <span lang="en">{f.name}</span>: {f.cids.length === 0 ? t.codesNotFound : f.cids.join(", ")}
          </li>
        ))}
      </ul>
      {/* Without a CID the outcome says why; the names may still agree on one that differs from the stored code. */}
      {row.cid !== null && (
        <p>
          {t.codesCid} {row.cid}
        </p>
      )}
      {row.same_compound.length > 0 && (
        <p>
          {t.codesSame} <span lang="en">{row.same_compound.map((s) => s.name).join(", ")}</span>
        </p>
      )}
      <p>
        {t.codesChecked} {row.checked_on}
      </p>
    </li>
  );
}

/** Entries of the evidence catalog whose names did not agree on one compound. Read only: nothing is chosen here. */
export function CodeReviewList({ t }: { t: ReviewStrings }) {
  // A new object asks again, also for the same page after a failure.
  const [asked, setAsked] = useState({ page: 1 });
  const [answer, setAnswer] = useState<Answer | null>(null);
  const status = useRef<HTMLDivElement>(null);
  const moved = useRef(false);

  useEffect(() => {
    let live = true;
    fetchCodeReview(asked.page)
      .catch(() => NO_ANSWER)
      .then((res) => {
        if (live) setAnswer(res);
      });
    return () => {
      live = false;
    };
  }, [asked]);

  // The pressed button is gone when the answer comes: the focus goes to what replaced it.
  useEffect(() => {
    if (answer && moved.current) status.current?.focus();
  }, [answer]);

  function ask(page: number) {
    moved.current = true;
    setAnswer(null);
    setAsked({ page });
  }

  const data = answer?.data;
  return (
    <section aria-labelledby="codes-heading" className="space-y-3">
      <h2 id="codes-heading" className="text-xl font-semibold">
        {t.codesHeading}
      </h2>
      <p>{t.codesIntro}</p>
      <div ref={status} tabIndex={-1} role="status">
        {!answer && <p>{t.loading}</p>}
        {data && <p>{data.count === 0 ? t.codesEmpty : fill(t.codesPage, { count: data.count, page: data.page, pages: data.pages })}</p>}
        {answer && !data && (
          <p>
            {answer.status === 401 || answer.status === 403 || answer.status === 429
              ? problemText(answer, t)
              : t.genericError}{" "}
            {answer.status === 401 && (
              <Link href="/sign-in" className="underline">
                {t.signInLink}
              </Link>
            )}
          </p>
        )}
      </div>
      {answer && !data && (
        <button type="button" onClick={() => ask(asked.page)} className={button}>
          {t.codesRetry}
        </button>
      )}
      {data && data.results.length > 0 && (
        <ul className="space-y-3">
          {data.results.map((row) => (
            <CodeRow key={row.entry.slug} row={row} t={t} />
          ))}
        </ul>
      )}
      {data && (data.page > 1 || data.page < data.pages) && (
        <div className="flex flex-wrap gap-2">
          {data.page > 1 && (
            <button type="button" onClick={() => ask(Math.min(data.page - 1, data.pages))} className={button}>
              {t.codesPrevious}
            </button>
          )}
          {data.page < data.pages && (
            <button type="button" onClick={() => ask(data.page + 1)} className={button}>
              {t.codesNext}
            </button>
          )}
        </div>
      )}
    </section>
  );
}
