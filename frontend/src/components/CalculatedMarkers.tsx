// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// The calculated markers of a report (GET /api/labs/reports/<id>/calculated/).
// Everything shown is from the API; nothing is computed here. A marker that cannot
// be computed shows its reasons and no number.

import { useEffect, useState } from "react";
import {
  fetchCalculatedMarkers,
  type CalculatedInput,
  type CalculatedMarker,
  type CalculatedOutcome,
} from "@/lib/labs";
import type { LabStrings } from "@/lib/i18n";

type Load = { kind: "loading" } | CalculatedOutcome;

function sourceName(m: CalculatedMarker): string {
  const { name, version } = m.source;
  return version ? `${name} ${version}` : name;
}

function InputLine({ input, t }: { input: CalculatedInput; t: LabStrings }) {
  const role = input.role === "numerator" ? t.calcRoleNumerator : t.calcRoleDenominator;
  const conv = input.converted ? input.conversion_source : null;
  const convName = conv ? (conv.version ? `${conv.name} ${conv.version}` : conv.name) : "";
  return (
    <li>
      {t.calcInputLine
        .replace("{role}", role)
        .replace("{id}", String(input.lab_result_id))
        .replace("{loinc}", input.loinc_code)
        .replace("{value}", input.value_used)
        .replace("{unit}", input.unit_used)
        .replace("{reportedValue}", input.reported_value)
        .replace("{reportedUnit}", input.reported_unit)
        .replace("{collected}", input.collected_at ?? t.notGiven)
        .replace("{reportedAt}", input.reported_at ?? t.notGiven)}
      {convName !== "" && (
        <>
          <br />
          {t.calcInputConverted} {convName}
        </>
      )}
    </li>
  );
}

function Marker({ m, t }: { m: CalculatedMarker; t: LabStrings }) {
  return (
    <li className="space-y-1 rounded border p-3">
      <h3 className="font-semibold">
        {m.name} <span className="text-sm font-normal">({t.calcBadge})</span>
      </h3>
      {m.status === "computed" ? (
        <>
          <p>
            <strong>{m.value}</strong>
          </p>
          <p>
            {t.calcUnitNote} {m.unit_note}
          </p>
          <p>{t.calcInputsLabel}:</p>
          <ul className="list-disc space-y-1 pl-5">
            {m.inputs.map((i) => (
              <InputLine key={i.role} input={i} t={t} />
            ))}
          </ul>
        </>
      ) : (
        <>
          <p>
            <strong>{t.calcNotComputable}</strong>
          </p>
          <ul className="list-disc space-y-1 pl-5">
            {m.reasons.map((r) => (
              <li key={r}>{t.calcReasons[r] ?? t.calcReasonUnknown}</li>
            ))}
          </ul>
        </>
      )}
      <p>
        {t.calcSourceLine} {sourceName(m)}
      </p>
    </li>
  );
}

function problemText(kind: string, t: LabStrings): string {
  if (kind === "unauthorised") return t.calcSignIn;
  if (kind === "not_found") return t.calcNotFound;
  if (kind === "too_many") return t.calcTooMany;
  return t.calcError;
}

// `refresh` changes whenever a result's validation state changes, so the markers are read again.
export function CalculatedMarkers({
  reportId,
  refresh = 0,
  t,
}: {
  reportId: number;
  refresh?: number;
  t: LabStrings;
}) {
  const [load, setLoad] = useState<Load>({ kind: "loading" });
  useEffect(() => {
    let live = true;
    fetchCalculatedMarkers(reportId)
      .then((out) => live && setLoad(out))
      .catch(() => live && setLoad({ kind: "error" }));
    return () => {
      live = false;
    };
  }, [reportId, refresh]);

  return (
    <section aria-labelledby="calculated-heading" className="space-y-4">
      <h2 id="calculated-heading" className="text-xl font-semibold">
        {t.calcHeading}
      </h2>
      <p>{t.calcIntro}</p>
      {load.kind === "loading" && <p>{t.calcLoading}</p>}
      {load.kind === "ok" && load.markers.length === 0 && <p>{t.calcEmpty}</p>}
      {load.kind === "ok" && load.markers.length > 0 && (
        <ul className="space-y-3">
          {load.markers.map((m) => (
            <Marker key={m.name} m={m} t={t} />
          ))}
        </ul>
      )}
      {load.kind !== "loading" && load.kind !== "ok" && (
        <p role="alert">{problemText(load.kind, t)}</p>
      )}
    </section>
  );
}
