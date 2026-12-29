// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { NutritionStrings } from "@/lib/i18n";
import { PATTERNS, fetchPlan, savePlan, type Plan } from "@/lib/nutrition";

const fieldClass =
  "block w-full rounded-lg border border-slate-300 dark:border-slate-600 bg-transparent px-3 py-2 text-base focus:outline-none focus:ring-2 focus:ring-slate-500";

interface Fields {
  pattern: string;
  start: string;
  end: string;
  carbohydrate: string;
  protein: string;
  fat: string;
}

const BLANK: Fields = { pattern: "", start: "", end: "", carbohydrate: "", protein: "", fat: "" };

const fieldsOf = (plan: Plan): Fields => ({
  pattern: plan.pattern,
  start: plan.window_start ?? "",
  end: plan.window_end ?? "",
  carbohydrate: plan.carbohydrate_percent ?? "",
  protein: plan.protein_percent ?? "",
  fat: plan.fat_percent ?? "",
});

/** An empty box is sent as null (nothing declared), never as a default. */
const orNull = (text: string): string | null => (text.trim() === "" ? null : text.trim());

type Load = "loading" | "ready" | "error";

/** The declared eating pattern, window and macro split; the API's refusal is shown as received. */
export function PlanForm({ t }: { t: NutritionStrings }) {
  const [load, setLoad] = useState<Load>("loading");
  const [declared, setDeclared] = useState(false);
  const [fields, setFields] = useState<Fields>(BLANK);
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let live = true;
    fetchPlan()
      .then((res) => {
        if (!live) return;
        if (res.data) {
          setFields(fieldsOf(res.data));
          setDeclared(true);
          setLoad("ready");
        } else setLoad(res.status === 404 ? "ready" : "error");
      })
      .catch(() => live && setLoad("error"));
    return () => {
      live = false;
    };
  }, []);

  const set = (key: keyof Fields) => (e: { target: { value: string } }) => {
    setFields({ ...fields, [key]: e.target.value });
    setSaved(false);
  };

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setProblem("");
    setSaved(false);
    setSaving(true);
    try {
      const res = await savePlan({
        pattern: fields.pattern as Plan["pattern"],
        window_start: orNull(fields.start),
        window_end: orNull(fields.end),
        carbohydrate_percent: orNull(fields.carbohydrate),
        protein_percent: orNull(fields.protein),
        fat_percent: orNull(fields.fat),
      });
      if (res.data) {
        setFields(fieldsOf(res.data));
        setDeclared(true);
        setSaved(true);
      } else setProblem(res.detail || t.saveError);
    } catch {
      setProblem(t.saveError);
    } finally {
      setSaving(false);
    }
  }

  if (load === "loading") return <p>{t.loading}</p>;
  if (load === "error") return <p>{t.loadError}</p>;
  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      {!declared && <p>{t.noPlan}</p>}
      <div className="space-y-1">
        <label htmlFor="nutrition-pattern" className="block text-sm font-medium">
          {t.pattern}
        </label>
        <select
          id="nutrition-pattern"
          required
          value={fields.pattern}
          onChange={set("pattern")}
          className={fieldClass}
        >
          <option value="">{t.patternChoose}</option>
          {PATTERNS.map((p) => (
            <option key={p} value={p}>
              {t.patterns[p]}
            </option>
          ))}
        </select>
      </div>
      <fieldset className="space-y-3">
        <legend className="text-sm font-medium">{t.windowHint}</legend>
        <div className="space-y-1">
          <label htmlFor="nutrition-start" className="block text-sm font-medium">
            {t.windowStart}
          </label>
          <input
            id="nutrition-start"
            type="time"
            value={fields.start}
            onChange={set("start")}
            className={fieldClass}
          />
        </div>
        <div className="space-y-1">
          <label htmlFor="nutrition-end" className="block text-sm font-medium">
            {t.windowEnd}
          </label>
          <input
            id="nutrition-end"
            type="time"
            value={fields.end}
            onChange={set("end")}
            className={fieldClass}
          />
        </div>
      </fieldset>
      <fieldset className="space-y-3">
        <legend className="text-sm font-medium">{t.splitHint}</legend>
        {(
          [
            ["carbohydrate", t.carbohydrate],
            ["protein", t.protein],
            ["fat", t.fat],
          ] as const
        ).map(([key, label]) => (
          <div key={key} className="space-y-1">
            <label htmlFor={`nutrition-${key}`} className="block text-sm font-medium">
              {label}
            </label>
            <input
              id={`nutrition-${key}`}
              inputMode="decimal"
              autoComplete="off"
              value={fields[key]}
              onChange={set(key)}
              className={fieldClass}
            />
          </div>
        ))}
      </fieldset>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      <p role="status" className="text-sm">
        {saved ? t.planSaved : ""}
      </p>
      <Button type="submit" disabled={saving} className="min-h-11 w-full">
        {saving ? t.saving : t.savePlan}
      </Button>
    </form>
  );
}
