// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// PhenoAge of one report (GET /api/labs/reports/<id>/phenoage/?age_years=).
// The server computes everything; the page shows its numbers as sent and keeps
// the typed age only in component state (never stored).

import { useState, type FormEvent } from "react";
import {
  fetchReportPhenoAge,
  type PhenoAgeOutcome,
  type PhenoAgeResult,
} from "@/lib/labs";
import type { LabExportStrings } from "@/lib/i18n";

const button =
  "inline-flex items-center justify-center rounded-lg bg-slate-900 dark:bg-slate-100 px-5 py-3 text-sm font-semibold text-white dark:text-slate-900 disabled:opacity-50";

type View = { kind: "idle" } | { kind: "loading" } | PhenoAgeOutcome;

function ResultView({ r, x }: { r: PhenoAgeResult; x: LabExportStrings }) {
  return (
    <div className="space-y-2 rounded border p-3">
      <p>
        <strong>{x.phenoResult.replace("{value}", String(r.phenoage_years))}</strong>
      </p>
      <ul className="space-y-1">
        <li>
          {x.phenoMortality} {String(r.mortality_score)}
        </li>
        <li>
          {x.phenoXb} {String(r.xb)}
        </li>
        <li>
          {x.phenoConstants} {r.constants_version}
        </li>
        <li>
          {x.phenoMethod} {r.method}
        </li>
      </ul>
      <p>{x.phenoInputs}:</p>
      <ul className="list-disc space-y-1 pl-5">
        {r.inputs.map((i) => (
          <li key={i.field}>
            {x.phenoInputLine
              .replace("{field}", i.field)
              .replace("{id}", String(i.lab_result_id))
              .replace("{value}", String(i.value))
              .replace("{unit}", i.unit)}
            {i.converted && ` ${x.phenoConverted}`}
          </li>
        ))}
      </ul>
    </div>
  );
}

function problemText(kind: string, x: LabExportStrings): string {
  if (kind === "invalid_age") return x.phenoInvalidAge;
  if (kind === "unauthorised") return x.phenoSignIn;
  if (kind === "not_found") return x.phenoNotFound;
  return x.phenoError;
}

// Comma-locale decimal keypads (e.g. iOS in Italian) only offer ",". The server
// parses with Decimal, which needs ".", so a single "," becomes "." when there is
// no "." already. Only the separator changes; no arithmetic happens here.
export function normaliseAgeInput(raw: string): string {
  const s = raw.trim();
  if (s.includes(".") || s.split(",").length !== 2) return s;
  return s.replace(",", ".");
}

export function PhenoAgePanel({ reportId, x }: { reportId: number; x: LabExportStrings }) {
  const [age, setAge] = useState("");
  const [view, setView] = useState<View>({ kind: "idle" });
  const failed = !["idle", "loading", "result", "refused"].includes(view.kind);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (view.kind === "loading") return;
    const sent = normaliseAgeInput(age);
    if (sent === "") {
      setView({ kind: "invalid_age" });
      return;
    }
    setView({ kind: "loading" });
    try {
      setView(await fetchReportPhenoAge(reportId, sent));
    } catch {
      setView({ kind: "error" });
    }
  }

  return (
    <section aria-labelledby="phenoage-heading" className="space-y-4">
      <h2 id="phenoage-heading" className="text-xl font-semibold">
        {x.phenoHeading}
      </h2>
      <p>{x.phenoIntro}</p>
      <form onSubmit={onSubmit} className="flex flex-wrap items-end gap-2" noValidate>
        <div className="flex flex-col">
          <label htmlFor="phenoage-age" className="font-semibold">
            {x.phenoAgeLabel}
          </label>
          <span id="phenoage-age-hint" className="text-sm">
            {x.phenoAgeHint}
          </span>
          <input
            id="phenoage-age"
            type="text"
            inputMode="decimal"
            autoComplete="off"
            className="mt-1 w-32 rounded border border-slate-700 bg-transparent px-3 py-2 dark:border-slate-400"
            value={age}
            aria-describedby={failed ? "phenoage-age-hint phenoage-problem" : "phenoage-age-hint"}
            aria-invalid={view.kind === "invalid_age"}
            onChange={(e) => setAge(e.target.value)}
          />
        </div>
        <button type="submit" className={button} disabled={view.kind === "loading"}>
          {x.phenoCompute}
        </button>
      </form>
      <div role="status" aria-live="polite">
        {view.kind === "loading" && <p>{x.phenoLoading}</p>}
        {view.kind === "result" && <ResultView r={view.result} x={x} />}
        {view.kind === "refused" && (
          <div className="space-y-1 rounded border p-3">
            <p>
              <strong>{x.phenoNotComputed}</strong>
            </p>
            <p>{x.phenoReasons[view.reason] ?? x.phenoReasonUnknown}</p>
            {view.field !== null && (
              <p>
                {x.phenoField} <code>{view.field}</code>
              </p>
            )}
          </div>
        )}
      </div>
      <div role="alert" aria-live="assertive">
        {failed && (
          <p id="phenoage-problem" className="rounded border border-red-700 p-2">
            {problemText(view.kind, x)}
          </p>
        )}
      </div>
    </section>
  );
}
