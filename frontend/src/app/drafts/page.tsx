// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { DRAFT_BUTTON, DRAFT_LINK, DRAFT_MAIN } from "@/components/DraftLines";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { fetchDrafts, sendBlock, withMoment, type DraftSummary, type Outcome } from "@/lib/drafts";
import { draftsStrings, placeInWords, wordOf } from "@/lib/drafts-strings";
import { startStrings } from "@/lib/start-strings";

/** Paste the block of one's own AI; when it is accepted, the page to check it opens. */
export default function DraftPastePage() {
  const locale = useBrowserLocale();
  const t = draftsStrings[locale];
  useDocumentTitle(t.pasteTitle);
  const router = useRouter();
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<Outcome | "empty" | null>(null);
  const [drafts, setDrafts] = useState<DraftSummary[] | "loading" | null>("loading");
  const alert = useRef<HTMLDivElement>(null);

  useEffect(() => void fetchDrafts().then(setDrafts), []);
  useEffect(() => alert.current?.focus(), [problem]);

  async function send(event: React.FormEvent) {
    event.preventDefault();
    if (text.trim() === "") return setProblem("empty");
    setBusy(true);
    const sent = await sendBlock(text);
    if (sent.draft) return router.push(`/drafts/review?id=${sent.draft.id}`);
    setBusy(false);
    setProblem(sent);
  }

  return (
    <main lang={t.lang} className={DRAFT_MAIN}>
      <h1 className="text-2xl font-bold">{t.pasteTitle}</h1>
      <p>{startStrings[locale].bring}</p>
      <Link href="/start" className={DRAFT_LINK}>{startStrings[locale].title}</Link>
      <form onSubmit={send} className="space-y-3">
        <label htmlFor="draft-block" className="block font-semibold">{t.field}</label>
        {/* No spelling check: some browsers send the text to a company for it. */}
        <textarea
          id="draft-block"
          value={text}
          onChange={(e) => setText(e.target.value)}
          spellCheck={false}
          autoComplete="off"
          aria-describedby={problem ? "draft-problem" : undefined}
          className="h-56 w-full rounded-lg border border-slate-500 bg-transparent p-3 text-base"
        />
        {problem && (
          <div id="draft-problem" ref={alert} role="alert" tabIndex={-1} className="space-y-2 rounded-lg border-2 p-3">
            {problem === "empty" ? <p>{t.empty}</p> : <p>{problem.kind === "ok" ? t.uncertain : t[problem.kind]} {t.stillThere}</p>}
            {problem !== "empty" && problem.kind === "invalid" && (
              <>
                <p>
                  {wordOf(t.codes, problem.code.startsWith("too_") ? "too_long" : problem.code, t.codes.other)}{" "}
                  {t.where.replace("{place}", () => placeInWords(problem.path, t))}
                </p>
                <p>{t.forAi} <code>{`${problem.code} ${problem.path}`}</code></p>
              </>
            )}
          </div>
        )}
        <button type="submit" disabled={busy} className={DRAFT_BUTTON}>{t.check}</button>
      </form>
      <section aria-labelledby="your-drafts" className="space-y-3">
        <h2 id="your-drafts" className="text-lg font-semibold">{t.draftsTitle}</h2>
        {drafts === "loading" && <p role="status">{t.loading}</p>}
        {drafts === null && <p role="alert">{t.refused}</p>}
        {drafts?.length === 0 && <p>{t.draftsEmpty}</p>}
        <ul className="space-y-3">
          {Array.isArray(drafts) && drafts.map((d) => (
            <li key={d.id} className="rounded-lg border p-3">
              <Link href={`/drafts/review?id=${d.id}`} className={DRAFT_LINK}>{withMoment(t.draftOf, d.created_at, locale)}</Link>
              <p>{withMoment(d.state === "open" ? t.openUntil : t.expiredOn, d.expires_at, locale)}</p>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
