// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { labStrings, markerStrings, type Locale, type MarkerStrings } from "@/lib/i18n";
import type { Marker, RangeStatus } from "@/lib/dashboard";
import { formatDate, rangeDisplay, spanLabel, validationText } from "./marker-format";

function RangeCell({ range, t }: { range: RangeStatus; t: MarkerStrings }) {
  const { symbol, word } = rangeDisplay(range, t);
  return (
    <>
      {symbol !== "" && (
        <>
          <span aria-hidden="true">{symbol}</span>{" "}
        </>
      )}
      {word}
    </>
  );
}

/** Every result plotted on the chart, with the interventions active on its date. */
export function MarkerTable({ marker, locale }: { marker: Marker; locale: Locale }) {
  const t = markerStrings[locale];
  const lab = labStrings[locale];
  const spans = new Map(marker.spans.map((span) => [span.id, span]));

  return (
    <div role="region" aria-label={lab.tableRegion} tabIndex={0} className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr>
            <th scope="col">{t.colDate}</th>
            <th scope="col">{t.colValue}</th>
            <th scope="col">{t.colUnit}</th>
            <th scope="col">{t.colLaboratory}</th>
            <th scope="col">{t.colMethod}</th>
            <th scope="col">{t.colState}</th>
            <th scope="col">{t.colActive}</th>
            <th scope="col">{t.colLabRange}</th>
            <th scope="col">{t.colOptimalRange}</th>
            <th scope="col">{t.colSafety}</th>
          </tr>
        </thead>
        <tbody>
          {marker.points.map((point) => {
            const result = point.result;
            const active = point.active
              .map((id) => {
                const span = spans.get(id);
                return span ? spanLabel(span) : id;
              })
              .join("; ");
            return (
              <tr key={result.id}>
                <td>{result.date === null ? lab.notGiven : formatDate(result.date, locale)}</td>
                <td>{result.value ?? lab.notGiven}</td>
                <td>{result.unit === "" ? lab.notGiven : result.unit}</td>
                <td>{result.laboratory ?? lab.notGiven}</td>
                <td>{result.method ?? lab.notGiven}</td>
                <td>{validationText(result.state, lab)}</td>
                <td>{active === "" ? "—" : active}</td>
                <td>
                  <RangeCell range={point.ranges.laboratory} t={t} />
                </td>
                <td>
                  <RangeCell range={point.ranges.optimal} t={t} />
                </td>
                <td>
                  <RangeCell range={point.ranges.safety} t={t} />
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
