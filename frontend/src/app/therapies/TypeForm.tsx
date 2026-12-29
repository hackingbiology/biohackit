// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import type { TherapiesStrings } from "@/lib/i18n";
import { createType, type Parameter } from "@/lib/therapies";
import { fieldClass } from "./fields";

/** Add a therapy type: a name and parameters that each have a name and a unit. No default or range field exists. */
export function TypeForm({ t, onAdded }: { t: TherapiesStrings; onAdded: () => Promise<void> }) {
  const [name, setName] = useState("");
  const [rows, setRows] = useState<Parameter[]>([]);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [done, setDone] = useState(false);

  const edit = (i: number, change: Partial<Parameter>) =>
    setRows(rows.map((r, at) => (at === i ? { ...r, ...change } : r)));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setProblem("");
    setDone(false);
    if (!name.trim()) return setProblem(t.needTypeName);
    setBusy(true);
    try {
      const res = await createType(
        name.trim(),
        rows.map((r) => ({ name: r.name.trim(), unit: r.unit.trim() })),
      );
      if (res.data) {
        setName("");
        setRows([]);
        setDone(true);
        await onAdded();
      } else setProblem(res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <p>{t.typeHint}</p>
      <div className="space-y-1">
        <label htmlFor="therapy-type-name" className="block text-sm font-medium">
          {t.typeName}
        </label>
        <input
          id="therapy-type-name"
          autoComplete="off"
          maxLength={200}
          value={name}
          onChange={(e) => setName(e.target.value)}
          className={fieldClass}
        />
      </div>
      <fieldset className="space-y-3">
        <legend className="text-sm font-medium">{t.parameterLegend}</legend>
        {rows.map((row, i) => (
          <div key={i} className="space-y-2 border-l-2 border-slate-300 pl-3 dark:border-slate-600">
            <div className="space-y-1">
              <label htmlFor={`therapy-param-name-${i}`} className="block text-sm font-medium">
                {t.parameterName} {i + 1}
              </label>
              <input
                id={`therapy-param-name-${i}`}
                autoComplete="off"
                value={row.name}
                onChange={(e) => edit(i, { name: e.target.value })}
                className={fieldClass}
              />
            </div>
            <div className="space-y-1">
              <label htmlFor={`therapy-param-unit-${i}`} className="block text-sm font-medium">
                {t.parameterUnit} {i + 1}
              </label>
              <input
                id={`therapy-param-unit-${i}`}
                autoComplete="off"
                value={row.unit}
                onChange={(e) => edit(i, { unit: e.target.value })}
                className={fieldClass}
              />
            </div>
            <Button
              type="button"
              variant="secondary"
              className="min-h-11"
              onClick={() => setRows(rows.filter((_, at) => at !== i))}
            >
              {t.removeParameter} {i + 1}
            </Button>
          </div>
        ))}
        <Button
          type="button"
          variant="secondary"
          className="min-h-11 w-full"
          onClick={() => setRows([...rows, { name: "", unit: "" }])}
        >
          {t.addParameter}
        </Button>
      </fieldset>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      <p role="status" className="text-sm">
        {done ? t.typeAdded : ""}
      </p>
      <Button type="submit" disabled={busy} className="min-h-11 w-full">
        {busy ? t.working : t.addType}
      </Button>
    </form>
  );
}
