// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// FHIR and OMOP downloads of one report (GET /api/labs/reports/<id>/fhir/ and /omop/).
// The saved file holds the server's text unchanged; nothing is rebuilt here.

import { useState } from "react";
import { fetchReportFhir, fetchReportOmop, type ExportOutcome } from "@/lib/labs";
import type { LabExportStrings } from "@/lib/i18n";

const small =
  "rounded border border-slate-700 px-3 py-2 text-sm font-semibold disabled:opacity-50";

type Format = "fhir" | "omop";

const FORMATS: { format: Format; mime: string; fetch: (id: number) => Promise<ExportOutcome> }[] = [
  { format: "fhir", mime: "application/fhir+json", fetch: fetchReportFhir },
  { format: "omop", mime: "application/json", fetch: fetchReportOmop },
];

export function exportFileName(reportId: number, format: Format): string {
  return `report-${reportId}-${format}.json`;
}

function saveFile(text: string, mime: string, name: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: mime }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function problemText(kind: ExportOutcome["kind"], x: LabExportStrings): string {
  if (kind === "unauthorised") return x.exportSignIn;
  if (kind === "not_found") return x.exportNotFound;
  return x.exportError;
}

export function ReportExports({ reportId, x }: { reportId: number; x: LabExportStrings }) {
  const [busy, setBusy] = useState<Format | null>(null);
  const [status, setStatus] = useState("");
  const [problem, setProblem] = useState("");

  async function onDownload(format: Format, mime: string, fetchExport: (id: number) => Promise<ExportOutcome>) {
    if (busy !== null) return;
    setBusy(format);
    setStatus("");
    setProblem("");
    try {
      const out = await fetchExport(reportId);
      if (out.kind !== "ok") {
        setProblem(problemText(out.kind, x));
        return;
      }
      const name = exportFileName(reportId, format);
      saveFile(out.text, mime, name);
      const saved = x.exportSaved.replace("{file}", name);
      setStatus(out.noRows ? `${saved} ${x.exportAllRetracted}` : saved);
    } catch {
      setProblem(x.exportError);
    } finally {
      setBusy(null);
    }
  }

  return (
    <section aria-labelledby="exports-heading" className="space-y-4">
      <h2 id="exports-heading" className="text-xl font-semibold">
        {x.exportHeading}
      </h2>
      <p>{x.exportIntro}</p>
      <div className="flex flex-wrap gap-2">
        {FORMATS.map((f) => (
          <button
            key={f.format}
            type="button"
            className={small}
            disabled={busy !== null}
            onClick={() => onDownload(f.format, f.mime, f.fetch)}
          >
            {f.format === "fhir" ? x.exportFhir : x.exportOmop}
          </button>
        ))}
      </div>
      <p role="status" aria-live="polite">
        {status}
      </p>
      <div role="alert" aria-live="assertive">
        {problem !== "" && <p className="rounded border border-red-700 p-2">{problem}</p>}
      </div>
    </section>
  );
}
