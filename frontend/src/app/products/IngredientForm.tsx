// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import type { ProductsStrings } from "@/lib/i18n";
import type { Ingredient, IngredientInput } from "@/lib/products";
import type { Substance } from "@/lib/substances";
import { fieldClass } from "../therapies/fields";

type Field = "substance" | "amount" | "unit" | "source";

/**
 * Declare an ingredient (substance chosen, none preselected) or edit one (substance shown, not changeable).
 * An amount needs a unit: the form blocks it and sends nothing. An empty amount is sent as null ("no amount").
 * `submit` returns true when the API saved the row.
 */
export function IngredientForm({
  t,
  id,
  productName,
  substances,
  editing,
  submit,
  onCancel,
}: {
  t: ProductsStrings;
  id: string;
  productName: string;
  substances: Substance[];
  editing: { ingredient: Ingredient; substanceName: string } | null;
  submit: (substance: number, input: IngredientInput) => Promise<boolean>;
  onCancel?: () => void;
}) {
  const row = editing?.ingredient;
  const [substance, setSubstance] = useState(row ? String(row.substance) : "");
  const [amount, setAmount] = useState(row?.amount_per_unit ?? "");
  const [unit, setUnit] = useState(row?.unit ?? "");
  const [source, setSource] = useState(row?.label_source ?? "");
  const [busy, setBusy] = useState(false);
  const [bad, setBad] = useState<{ field: Field; text: string } | null>(null);

  const block = (field: Field, text: string) => {
    setBad({ field, text });
    document.getElementById(`${id}-${field}`)?.focus();
  };

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBad(null);
    if (!substance) return block("substance", t.needSubstance);
    if (!source.trim()) return block("source", t.needSource);
    if (amount.trim() && !unit.trim()) return block("unit", t.needUnit);
    setBusy(true);
    try {
      const saved = await submit(Number(substance), {
        amount_per_unit: amount.trim() || null,
        unit: unit.trim() || null,
        label_source: source.trim(),
      });
      if (saved && !editing) {
        setSubstance("");
        setAmount("");
        setUnit("");
        setSource("");
      }
    } finally {
      setBusy(false);
    }
  }

  const attrs = (field: Field) => ({
    "aria-invalid": bad?.field === field ? true : undefined,
    "aria-describedby": bad?.field === field ? `${id}-problem` : undefined,
  });

  return (
    <form onSubmit={send} noValidate className="space-y-3" aria-label={editing ? `${t.edit}: ${editing.substanceName} (${productName})` : `${t.addIngredient} (${productName})`}>
      {editing ? (
        <p>
          {t.substance}: <strong>{editing.substanceName}</strong>. {t.substanceFixed}
        </p>
      ) : substances.length === 0 ? (
        <p>{t.noCatalog}</p>
      ) : (
        <div className="space-y-1">
          <label htmlFor={`${id}-substance`} className="block text-sm font-medium">
            {t.substance}
          </label>
          <select id={`${id}-substance`} value={substance} onChange={(e) => setSubstance(e.target.value)} className={fieldClass} {...attrs("substance")}>
            <option value="">{t.chooseSubstance}</option>
            {substances.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </div>
      )}
      {(editing || substances.length > 0) && (
        <>
          <div className="space-y-1">
            <label htmlFor={`${id}-amount`} className="block text-sm font-medium">
              {t.amount}
            </label>
            <input id={`${id}-amount`} inputMode="decimal" autoComplete="off" value={amount} onChange={(e) => setAmount(e.target.value)} aria-describedby={`${id}-amount-hint`} className={fieldClass} />
            <p id={`${id}-amount-hint`} className="text-sm text-slate-600 dark:text-slate-300">
              {t.amountHint}
            </p>
          </div>
          <div className="space-y-1">
            <label htmlFor={`${id}-unit`} className="block text-sm font-medium">
              {t.unit}
            </label>
            <input id={`${id}-unit`} autoComplete="off" value={unit} onChange={(e) => setUnit(e.target.value)} className={fieldClass} {...attrs("unit")} />
          </div>
          <div className="space-y-1">
            <label htmlFor={`${id}-source`} className="block text-sm font-medium">
              {t.ingredientSource}
            </label>
            <input id={`${id}-source`} autoComplete="off" value={source} onChange={(e) => setSource(e.target.value)} className={fieldClass} {...attrs("source")} />
          </div>
          {bad && (
            <p id={`${id}-problem`} role="alert" className="text-sm text-red-700 dark:text-red-300">
              {bad.text}
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            <Button type="submit" aria-disabled={busy} className="min-h-11 aria-disabled:opacity-50">
              {busy ? t.working : editing ? t.save : t.addIngredient}
            </Button>
            {onCancel && (
              <Button type="button" variant="secondary" className="min-h-11" onClick={onCancel}>
                {t.cancel}
              </Button>
            )}
          </div>
        </>
      )}
    </form>
  );
}
