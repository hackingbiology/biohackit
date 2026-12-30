// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { EntryLink } from "@/components/CatalogBits";
import type { SubstanceStrings } from "@/lib/i18n";
import type { Substance } from "@/lib/substances";

/** One substance with its class and codes exactly as the API stored them; nothing is computed. */
export function SubstanceCard({ substance, t }: { substance: Substance; t: SubstanceStrings }) {
  const parts: string[] = [];
  if (substance.class_source !== "") parts.push(`${t.classFrom} ${substance.class_source}`);
  if (substance.class_fetched_on !== null) parts.push(`${t.fetchedOn} ${substance.class_fetched_on}`);
  return (
    <div className="space-y-2">
      <h3 className="text-lg font-semibold">{substance.name}</h3>
      <p className="text-sm break-words">
        {t.classLabel} {substance.substance_class === "" ? t.classNone : substance.substance_class}
        {parts.length > 0 && ` (${parts.join(", ")})`}
      </p>
      {substance.codes.length === 0 ? (
        <p className="text-sm">{t.noCodes}</p>
      ) : (
        <ul aria-label={t.codesHeading} className="space-y-2 text-sm">
          {substance.codes.map((c) => (
            <li key={c.id} className="rounded border border-slate-500 p-2 break-words">
              <span className="block">
                {t.codeSystem}: {c.system}
              </span>
              <span className="block">
                {t.codeValue}: {c.code}
              </span>
              <span className="block">
                {t.codeSource}: {c.source}
              </span>
              <span className="block">
                {t.codeFetched}: {c.fetched_on}
              </span>
              {c.provisional && <span className="block font-semibold">{t.provisional}</span>}
            </li>
          ))}
        </ul>
      )}
      {substance.catalog_entries.length > 0 && (
        <div className="text-sm break-words">
          <p>{t.entriesLabel}</p>
          <ul>
            {substance.catalog_entries.map((e) => (
              <li key={e.slug}>
                <EntryLink entry={e} />
                {e.state === "withdrawn" && ` (${t.entryWithdrawn})`}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
