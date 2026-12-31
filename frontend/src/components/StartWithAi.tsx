// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import data from "@/content/ai-start.json";
import { StartPicture, type Step } from "@/components/StartPicture";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { draftsStrings } from "@/lib/drafts-strings";
import { PROMPT_START, startStrings, type ClientId, type FactName, type StartText } from "@/lib/start-strings";

const focus =
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 dark:focus-visible:outline-slate-100";
const button = `inline-flex min-h-11 items-center justify-center rounded-lg border px-4 py-2 font-semibold ${focus}`;
const strong = "border-teal-700 bg-teal-700 text-white dark:border-teal-300 dark:bg-teal-300 dark:text-slate-900";
const quiet = "border-slate-400 dark:border-slate-500";
const summary = `flex min-h-11 cursor-pointer items-center font-semibold ${focus}`;

type Client = (typeof data.clients)[number];
type Fact = { value: keyof StartText["values"]; source?: string };

function Facts({ client, t }: { client: Client; t: StartText }) {
  return (
    <ul className="space-y-1">
      {(Object.entries(client.facts) as [FactName, Fact][]).map(([name, fact]) => (
        <li key={name}>
          {t.factNames[name]}: <strong>{t.values[fact.value]}</strong>
          {fact.source && (
            <>
              {" "}
              <a href={fact.source} className={`inline-block py-2 underline underline-offset-4 ${focus}`}>
                {t.source}
                <span className="sr-only">: {t.factNames[name]}</span>
              </a>
            </>
          )}
        </li>
      ))}
    </ul>
  );
}

/** First entry with the person's own AI (#717). The facts and the instructions come from skills/. */
export function StartWithAi() {
  const locale = useBrowserLocale();
  const t = startStrings[locale];
  useDocumentTitle(t.title);
  const [id, setId] = useState<ClientId>("claude");
  const [copy, setCopy] = useState<"" | "done" | "failed">("");
  const text = useRef<HTMLTextAreaElement>(null);
  const details = useRef<HTMLDetailsElement>(null);
  const client = data.clients.find((c) => c.id === id) as Client;
  const words = t.clients[id];
  const named = (value: string) => value.replace("{name}", client.name);
  const prompt = `${PROMPT_START[locale]}\n\n${data.instructions}`;

  async function copyPrompt() {
    try {
      await navigator.clipboard.writeText(prompt);
      setCopy("done");
    } catch {
      if (details.current) details.current.open = true;
      text.current?.focus();
      text.current?.select();
      setCopy("failed");
    }
  }

  const step = (name: Step, extra?: React.ReactNode) => (
    <li key={name} className="flex items-start gap-4">
      <StartPicture step={name} />
      <div className="min-w-0 space-y-2 pt-2">
        <p>{t.steps[name]}</p>
        {extra}
      </div>
    </li>
  );

  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-6 p-4 pb-20 sm:p-8">
      <h1 className="text-2xl font-bold">{t.title}</h1>
      <p>{t.intro}</p>
      <p className="rounded-lg border border-amber-700 p-3 dark:border-amber-300">
        {t.bring}{" "}
        <Link href="/drafts" className={`inline-block py-2 underline underline-offset-4 ${focus}`}>{draftsStrings[locale].pasteTitle}</Link>
      </p>

      <fieldset className="space-y-2">
        <legend className="text-lg font-semibold">{t.which}</legend>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {data.clients.map((c) => (
            <label
              key={c.id}
              className={`flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 ${c.id === id ? "border-teal-700 font-semibold dark:border-teal-300" : quiet}`}
            >
              <input
                type="radio"
                name="ai"
                value={c.id}
                checked={c.id === id}
                onChange={() => {
                  setId(c.id as ClientId);
                  setCopy("");
                }}
              />
              <span className="min-w-0 break-words">{c.name}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <section aria-labelledby="start-now" className="space-y-4">
        <h2 id="start-now" className="text-lg font-semibold">{named(t.now)}</h2>
        <p>{words.tip}</p>
        <ol className="space-y-4">
          {step(
            "copy",
            <>
              <button type="button" onClick={copyPrompt} className={`${button} ${strong}`}>{t.copyButton}</button>
              <p role="status">{copy === "done" ? t.copied : copy === "failed" ? t.copyFailed : ""}</p>
            </>,
          )}
          {step(
            "open",
            <a href={client.open} target="_blank" rel="noopener noreferrer" className={`${button} ${quiet}`}>{named(t.openButton)}</a>,
          )}
          {(["paste", "show", "check", "finish"] as const).map((name) => step(name))}
        </ol>
        <details ref={details}>
          <summary className={summary}>{t.read}</summary>
          <textarea
            ref={text}
            readOnly
            lang="en"
            aria-label={t.readLabel}
            value={prompt}
            className={`h-64 w-full rounded-lg border bg-transparent p-3 text-base ${quiet} ${focus}`}
          />
        </details>
      </section>

      <section aria-labelledby="start-sees" className="space-y-2">
        <h2 id="start-sees" className="text-lg font-semibold">{t.sees}</h2>
        <p>{t.seesText}</p>
      </section>

      <section aria-labelledby="start-easier" className="space-y-3">
        <h2 id="start-easier" className="text-lg font-semibold">{t.easier}</h2>
        <p>{t.easierIntro}</p>
        <h3 className="font-semibold">{t.skillTitle}</h3>
        <p>{words.skill}</p>
        <h3 className="font-semibold">{t.mcpTitle}</h3>
        <p>{words.mcp}</p>
        <p>{t.notReady}</p>
      </section>

      <details>
        <summary className={summary}>{named(t.facts)}</summary>
        <div className="space-y-2">
          <Facts client={client} t={t} />
          <p>{t.checked.replace("{date}", client.checked)}</p>
        </div>
      </details>

      <p>
        {t.noAi}{" "}
        <Link href="/catalog" className={`inline-block py-2 underline underline-offset-4 ${focus}`}>{t.noAiLink}</Link>
      </p>
    </main>
  );
}
