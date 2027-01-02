// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"use client";

// Everything a person takes today, on one page (MVP1 1.3 part 1, design-taking.md): in use, paused, the total a day
// that the labels declare, and what that total leaves out. It only reads; every number is shown as the API gave it.

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { formatDate } from "@/components/dashboard/marker-format";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { entryHref } from "@/lib/catalog";
import { fill } from "@/lib/catalog-strings";
import { countsSomeDays, fetchTaking, keyOf, type TakenItem, type Taking, type TakingOutcome, type Total } from "@/lib/taking";
import { doseText, reasonText, rhythmText, takingStrings, type TakingText } from "@/lib/taking-strings";

const LINK = "inline-flex min-h-11 max-w-full items-center underline underline-offset-4";
const BOX = "space-y-2 rounded border border-slate-500 p-3";

function Item({ item, t }: { item: TakenItem; t: TakingText }) {
  const rhythm = rhythmText(item, t);
  const facts = [
    [t.dose, doseText(item, t)],
    ...(rhythm === null ? [] : [[t.rhythm, rhythm]]),
    ...(item.schedule === "" ? [] : [[t.ownWords, item.schedule]]),
    [t.since, formatDate(item.since, t.lang)],
  ];
  return (
    <li className={BOX}>
      <h3 className="text-lg font-semibold">{item.name}</h3>
      <dl className="space-y-1">
        {facts.map(([label, value]) => (
          <div key={label} className="flex flex-wrap gap-x-2">
            <dt className="font-medium">{label}</dt>
            <dd className="min-w-0 break-words">{value}</dd>
          </div>
        ))}
      </dl>
      <ul>
        <li>
          <Link href={`/protocols/${item.protocol}`} className={LINK}>
            <span className="min-w-0 break-words">{fill(t.protocol, { name: item.protocol_title })}</span>
          </Link>
        </li>
        <li>
          {item.product === null ? (
            t.noProduct
          ) : (
            <Link href="/products" className={LINK}>
              <span className="min-w-0 break-words">{fill(t.product, { name: item.product.name })}</span>
            </Link>
          )}
        </li>
        {item.substance?.catalog_entries.map((entry) => (
          <li key={entry.slug}>
            <Link href={entryHref(entry.slug)} className={LINK}>
              <span className="min-w-0 break-words">{fill(t.catalog, { name: entry.name })}</span>
            </Link>
            {entry.state === "withdrawn" && ` ${t.withdrawn}`}
          </li>
        ))}
      </ul>
    </li>
  );
}

function Items({ items, t }: { items: TakenItem[]; t: TakingText }) {
  return (
    <ul className="space-y-3">
      {items.map((item) => (
        <Item key={keyOf(item)} item={item} t={t} />
      ))}
    </ul>
  );
}

/** One substance: an amount for each unit, each with the products that make it. */
function SubstanceTotal({ total, titles, t }: { total: Total; titles: Map<string, string>; t: TakingText }) {
  return (
    <li className={BOX}>
      <h3 className="text-lg font-semibold">{total.name}</h3>
      {total.amounts.map(({ unit, amount, contributions }) => (
        <div key={unit}>
          <p className="font-semibold">
            {amount} {unit}
          </p>
          <ul className="list-disc pl-5 text-sm">
            {contributions.map((c) => (
              <li key={keyOf(c)}>
                {fill(t.part, {
                  product: c.product_name,
                  units: c.units_per_day,
                  amount: `${c.amount_per_unit} ${unit}`,
                  total: `${c.per_day} ${unit}`,
                })}
                <br />
                {fill(t.protocol, { name: titles.get(keyOf(c)) ?? "" })}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </li>
  );
}

function Totals({ taking, t }: { taking: Taking; t: TakingText }) {
  const titles = new Map(taking.in_use.map((item) => [keyOf(item), item.protocol_title]));
  return (
    <section aria-labelledby="taking-total" className="space-y-3">
      <h2 id="taking-total" className="text-xl font-semibold">
        {t.total}
      </h2>
      {taking.totals.length === 0 ? (
        <p>{t.noTotal}</p>
      ) : (
        <>
          <p>{t.totalNote}</p>
          {countsSomeDays(taking) && <p>{t.someDays}</p>}
          <ul className="space-y-3">
            {taking.totals.map((total) => (
              <SubstanceTotal key={total.substance} total={total} titles={titles} t={t} />
            ))}
          </ul>
        </>
      )}
      {taking.not_counted.length > 0 && (
        <>
          <h3 id="taking-left" className="text-lg font-semibold">
            {t.left}
          </h3>
          <ul aria-labelledby="taking-left" className="list-disc space-y-1 pl-5">
            {taking.not_counted.map((row) => (
              <li key={`${keyOf(row)}/${row.substance?.id ?? ""}`}>{reasonText(row, t)}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function Lists({ taking, t }: { taking: Taking; t: TakingText }) {
  return (
    <>
      <section aria-labelledby="taking-in-use" className="space-y-3">
        <h2 id="taking-in-use" className="text-xl font-semibold">
          {t.inUse}
        </h2>
        {taking.in_use.length === 0 ? (
          <div>
            <p>{t.nothing}</p>
            <Link href="/protocols/new" className={LINK}>
              {t.describe}
            </Link>
          </div>
        ) : (
          <Items items={taking.in_use} t={t} />
        )}
      </section>
      {taking.paused.length > 0 && (
        <section aria-labelledby="taking-paused" className="space-y-3">
          <h2 id="taking-paused" className="text-xl font-semibold">
            {t.paused}
          </h2>
          <p>{t.pausedNote}</p>
          <Items items={taking.paused} t={t} />
        </section>
      )}
      {taking.in_use.length > 0 && <Totals taking={taking} t={t} />}
    </>
  );
}

function Trouble({ kind, onRetry, t }: { kind: "signedOut" | "error"; onRetry: () => void; t: TakingText }) {
  return (
    <div role="alert" className="space-y-3">
      {kind === "signedOut" ? (
        <p>
          {t.signedOut}{" "}
          <Link href="/sign-in?next=%2Ftaking" className={LINK}>
            {t.signIn}
          </Link>
        </p>
      ) : (
        <>
          <p>{t.failed}</p>
          <button type="button" onClick={onRetry} className="min-h-11 rounded border border-current px-4 py-2 font-semibold">
            {t.retry}
          </button>
        </>
      )}
    </div>
  );
}

export function TakingList() {
  const t = takingStrings[useBrowserLocale()];
  useDocumentTitle(`${t.title} — biohack.it`);
  const [load, setLoad] = useState<TakingOutcome | { kind: "loading" }>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    let live = true;
    const show = (outcome: TakingOutcome) => {
      if (live) setLoad(outcome);
    };
    fetchTaking().then(show, () => show({ kind: "error" }));
    return () => {
      live = false;
    };
  }, [attempt]);

  function retry() {
    setLoad({ kind: "loading" });
    setAttempt((n) => n + 1);
    // The button goes away: the focus must not be lost with it.
    heading.current?.focus();
  }

  return (
    <main lang={t.lang} className="mx-auto max-w-3xl space-y-6 break-words p-4 pb-20 sm:p-8">
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-bold">
        {t.title}
      </h1>
      {load.kind === "loading" && <p role="status">{t.loading}</p>}
      {(load.kind === "signedOut" || load.kind === "error") && <Trouble kind={load.kind} onRetry={retry} t={t} />}
      {load.kind === "ok" && (
        <>
          <p>{t.intro}</p>
          <Lists taking={load.taking} t={t} />
        </>
      )}
      <p>
        <Link href="/protocols" className={LINK}>
          {t.protocols}
        </Link>
      </p>
    </main>
  );
}
