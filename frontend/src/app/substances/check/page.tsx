// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { checkStrings, type CheckStrings } from "@/lib/i18n";
import type { Acted } from "@/lib/protocols";
import {
  commitExtraction,
  decideExtractionItem,
  fetchSubstances,
  getExtraction,
  MAX_CHECK_ENTRIES,
  submitExtraction,
  type Extraction,
  type ExtractionItem,
  type Substance,
} from "@/lib/substances";
import { fieldClass } from "../../therapies/fields";
import { Notice, useNotice } from "../../products/notice";
import { CheckItem } from "./CheckItem";

/** The words for a refused or failed call; a 400 shows the API's own sentence, without its field name. */
function problemText(t: CheckStrings, res: Acted<unknown>): { text: string; signIn: boolean } {
  const said = (text: string, signIn = false) => ({ text: `${text} ${t.nothingChanged}`, signIn });
  if (res.status === 401 || res.status === 403) return said(t.signIn, true);
  if (res.status === 404) return said(t.notFound);
  if (res.status === 429) return said(t.tooMany);
  if (res.status === 400 && res.detail) return said(res.detail.replace(/^[a-z_]+: /, ""));
  return said(t.failed);
}

// Substance list check (M03 TG-l part 5): submit names, see the API's own counts, decide each name that was
// not understood, then save. Nothing is matched, counted or invented here. IT/ZH fall back to EN (WCAG 3.1.2).
export default function SubstanceCheckPage() {
  const t = checkStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const [names, setNames] = useState("");
  const [language, setLanguage] = useState("");
  const [bad, setBad] = useState<string | null>(null);
  const [extraction, setExtraction] = useState<Extraction | null>(null);
  const [substances, setSubstances] = useState<Substance[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [stale, setStale] = useState(false);
  const notice = useNotice();
  const summary = useRef<HTMLParagraphElement>(null);
  const running = useRef(false);
  const moveOn = useRef(false);

  useEffect(() => {
    fetchSubstances()
      .then((res) => setSubstances(res.data))
      .catch(() => setSubstances(null));
  }, []);

  const extractionId = extraction?.id;
  const refocus = useRef(false);
  useEffect(() => {
    if (extractionId !== undefined) summary.current?.focus();
    else if (refocus.current) document.getElementById("check-names")?.focus();
    refocus.current = false;
  }, [extractionId]);

  // After a decision the decided item's controls are gone: focus the next name to decide, or Save when none is left.
  useEffect(() => {
    if (!moveOn.current || !extraction) return;
    moveOn.current = false;
    const next = extraction.items.find((i) => i.status === "not_understood" && i.decision === "");
    const target = next ? [`check-${next.id}-substance`, `check-${next.id}-leave`] : ["check-save"];
    const first = target.map((id) => document.getElementById(id)).find((el) => el !== null);
    first?.focus();
  }, [extraction]);

  /** Runs one call at a time; a refusal or a failure is announced, and the call's answer is returned on success. */
  async function run<T>(call: () => Promise<Acted<T>>): Promise<T | null> {
    if (running.current) return null;
    running.current = true;
    setBusy(true);
    try {
      const res = await call();
      if (res.data) return res.data;
      const p = problemText(t, res);
      notice.say(p.text, p.signIn);
    } catch {
      notice.say(`${t.failed} ${t.nothingChanged}`);
    } finally {
      running.current = false;
      setBusy(false);
    }
    return null;
  }

  async function check(e: React.FormEvent) {
    e.preventDefault();
    const lines = names.split("\n").map((line) => line.trim()).filter((line) => line !== "");
    const field = (text: string) => {
      setBad(text);
      document.getElementById("check-names")?.focus();
    };
    if (lines.length === 0) return field(t.needNames);
    if (lines.length > MAX_CHECK_ENTRIES) return field(t.tooManyNames);
    setBad(null);
    const lang = language.trim();
    const made = await run(() => submitExtraction(lines.map((name) => (lang ? { name, language: lang } : { name }))));
    if (made) {
      notice.clear();
      setExtraction(made);
    }
  }

  /** Decides one name and re-reads the list inside the same one-call lock, so no older answer can overwrite a newer one. */
  async function decide(item: ExtractionItem, decision: Parameters<typeof decideExtractionItem>[2]) {
    if (!extraction) return;
    await run(async () => {
      const res = await decideExtractionItem(extraction.id, item.id, decision);
      if (!res.data) return res;
      // The API gives the same decision to every item with the same normalised name (Q120): read the list again.
      const fresh = await getExtraction(extraction.id).catch(() => null);
      if (fresh?.data) {
        moveOn.current = true;
        setStale(false);
        setExtraction(fresh.data);
        notice.say(t.decided, false, true);
      } else {
        // Keep the decision the API confirmed, so the name is not shown as undecided.
        const decided = res.data;
        setExtraction((cur) => (cur ? { ...cur, items: cur.items.map((i) => (i.id === decided.id ? decided : i)) } : cur));
        setStale(true);
        notice.say(t.refreshFailed);
      }
      return res;
    });
  }

  async function save() {
    if (!extraction || undecided(extraction) > 0) return;
    const saved = await run(() => commitExtraction(extraction.id));
    if (saved) {
      setExtraction(saved);
      notice.say(t.saved);
    }
  }

  async function readAgain() {
    if (!extraction) return;
    const fresh = await run(() => getExtraction(extraction.id));
    if (fresh) {
      moveOn.current = true;
      setStale(false);
      setExtraction(fresh);
      notice.say(t.readAgainDone, false, true);
    }
  }

  function again() {
    notice.clear();
    refocus.current = true;
    setExtraction(null);
    setNames("");
    setBad(null);
  }

  const committed = extraction?.committed_at != null;
  const left = extraction ? undecided(extraction) : 0;
  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-6 p-4 pb-20 sm:p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.heading}</h1>
        <p>{t.intro}</p>
        <p>
          <Link href="/substances" className="underline underline-offset-4">
            {t.backLink}
          </Link>
        </p>
      </div>
      {extraction === null && (
        <form onSubmit={check} noValidate className="space-y-4" aria-label={t.heading}>
          <div className="space-y-1">
            <label htmlFor="check-names" className="block text-sm font-medium">
              {t.namesLabel}
            </label>
            <p id="check-names-hint" className="text-sm">
              {t.namesHint}
            </p>
            <textarea
              id="check-names"
              rows={8}
              value={names}
              onChange={(e) => setNames(e.target.value)}
              aria-invalid={bad ? true : undefined}
              aria-describedby={bad ? "check-names-hint check-names-problem" : "check-names-hint"}
              className={fieldClass}
            />
            {bad && (
              <p id="check-names-problem" role="alert" className="text-sm text-red-700 dark:text-red-300">
                {bad}
              </p>
            )}
          </div>
          <div className="space-y-1">
            <label htmlFor="check-language" className="block text-sm font-medium">
              {t.languageLabel}
            </label>
            <p id="check-language-hint" className="text-sm">
              {t.languageHint}
            </p>
            <input
              id="check-language"
              autoComplete="off"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              aria-describedby="check-language-hint"
              className={fieldClass}
            />
          </div>
          <Button type="submit" aria-disabled={busy} className="min-h-11 w-full aria-disabled:opacity-50">
            {busy ? t.working : t.checkButton}
          </Button>
        </form>
      )}
      {extraction !== null && (
        <section aria-labelledby="check-result" className="space-y-4">
          <h2 id="check-result" className="text-xl font-semibold">
            {t.summaryHeading}
          </h2>
          <p ref={summary} role="status" tabIndex={-1} className="font-semibold">
            {extraction.submitted} {t.submitted}, {extraction.recognised} {t.recognised}, {extraction.not_understood}{" "}
            {t.notUnderstood}
          </p>
          {substances === null && <p>{t.catalogFailed}</p>}
          <h3 className="text-lg font-semibold">{t.itemsHeading}</h3>
          <ul className="space-y-3">
            {extraction.items.map((item) => (
              <CheckItem
                key={item.id}
                t={t}
                item={item}
                substances={substances}
                locked={busy || committed || stale}
                onCorrect={(i, substance) => void decide(i, { decision: "corrected", substance })}
                onLeaveOut={(i) => void decide(i, { decision: "left_out" })}
              />
            ))}
          </ul>
          {committed ? (
            <Button type="button" variant="secondary" onClick={again} className="min-h-11 w-full">
              {t.checkAnother}
            </Button>
          ) : (
            <div className="space-y-1">
              {stale && (
                <Button type="button" variant="secondary" onClick={() => void readAgain()} className="min-h-11 w-full">
                  {t.readAgain}
                </Button>
              )}
              {left > 0 && (
                <p id="check-save-hint" className="text-sm">
                  {t.saveHint}
                </p>
              )}
              <Button
                id="check-save"
                type="button"
                aria-disabled={busy || left > 0}
                aria-describedby={left > 0 ? "check-save-hint" : undefined}
                onClick={() => void save()}
                className="min-h-11 w-full aria-disabled:opacity-50"
              >
                {t.saveButton}
              </Button>
            </div>
          )}
        </section>
      )}
      <Notice t={t} msg={notice.msg} />
    </main>
  );
}

/** Names still without a decision: only decides whether Save can be pressed, never shown as a count. */
function undecided(extraction: Extraction): number {
  return extraction.items.filter((i) => i.status === "not_understood" && i.decision === "").length;
}
