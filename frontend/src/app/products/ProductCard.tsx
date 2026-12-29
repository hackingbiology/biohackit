// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { ProductsStrings } from "@/lib/i18n";
import {
  addIngredient,
  editIngredient,
  removeIngredient,
  type Ingredient,
  type IngredientInput,
  type Product,
  type Reply,
} from "@/lib/products";
import type { Substance } from "@/lib/substances";
import { IngredientForm } from "./IngredientForm";
import { Notice, problemText, useNotice } from "./notice";

/** One product: its label, its ingredients exactly as stored, and the forms to declare, edit and remove them. */
export function ProductCard({
  t,
  product,
  substances,
  reload,
}: {
  t: ProductsStrings;
  product: Product;
  substances: Substance[];
  reload: () => Promise<boolean>;
}) {
  const [editing, setEditing] = useState<number | null>(null);
  const [removing, setRemoving] = useState<number | null>(null);
  const notice = useNotice();
  const focusId = useRef<string | null>(null);
  const running = useRef(false);
  const [busy, setBusy] = useState(false);
  const nameOf = (id: number) => substances.find((s) => s.id === id)?.name ?? `#${id}`;

  /** After a control is swapped out, focus goes to the element named here once it is in the page. */
  useEffect(() => {
    if (focusId.current) document.getElementById(focusId.current)?.focus();
    focusId.current = null;
  }, [editing, removing]);

  useEffect(() => {
    running.current = false;
    setBusy(false);
  }, [product]);

  const open = (kind: "edit" | "remove", rowId: number) => {
    focusId.current = kind === "edit" ? `product-${product.id}-edit-${rowId}-amount` : `product-${product.id}-confirm-${rowId}`;
    if (kind === "edit") setEditing(rowId);
    else setRemoving(rowId);
  };
  const close = (kind: "edit" | "remove", rowId: number) => {
    focusId.current = `product-${product.id}-${kind}-btn-${rowId}`;
    if (kind === "edit") setEditing(null);
    else setRemoving(null);
  };

  /** Runs one write; on success the list is read again and the done sentence is announced once. */
  async function act(call: () => Promise<Reply<unknown>>, done: string): Promise<boolean> {
    if (running.current) return false;
    running.current = true;
    setBusy(true);
    try {
      const res = await call();
      if (res.data) {
        setEditing(null);
        setRemoving(null);
        const fresh = await reload();
        notice.say(fresh ? done : `${done} ${t.refreshFailed}`);
        // Stays locked until the reloaded product arrives, so a late second click cannot repeat the write.
        // With no reloaded product the card cannot be trusted to change, so it is unlocked.
        if (fresh) return true;
        running.current = false;
        setBusy(false);
        return true;
      }
      const p = problemText(t, res);
      notice.say(p.text, p.signIn);
    } catch {
      notice.say(t.saveError);
    }
    running.current = false;
    setBusy(false);
    return false;
  }

  const add = (substance: number, input: IngredientInput) =>
    act(() => addIngredient(product.id, substance, input), t.ingredientAdded);
  const save = (row: Ingredient) => (_substance: number, input: IngredientInput) =>
    act(() => editIngredient(product.id, row.id, input), t.ingredientSaved);

  return (
    <li className="space-y-3 break-words rounded-lg border border-slate-200 p-3 dark:border-slate-700">
      <h3 className="text-lg font-semibold">{product.name}</h3>
      <p>
        {t.labelFrom} {product.label_source}, {t.fetched} {product.label_fetched_on}
      </p>
      <h4 className="font-medium">{t.ingredientsHeading}</h4>
      {product.ingredients.length === 0 ? (
        <p>{t.noIngredients}</p>
      ) : (
        <ul className="space-y-3">
          {product.ingredients.map((row) => (
            <li key={row.id} className="space-y-2 break-words border-l-2 border-slate-300 pl-3 dark:border-slate-600">
              {editing === row.id ? (
                <IngredientForm
                  t={t}
                  productName={product.name}
                  id={`product-${product.id}-edit-${row.id}`}
                  substances={substances}
                  editing={{ ingredient: row, substanceName: nameOf(row.substance) }}
                  submit={save(row)}
                  onCancel={() => close("edit", row.id)}
                />
              ) : (
                <>
                  <p>
                    <strong>{nameOf(row.substance)}</strong>:{" "}
                    {row.amount_per_unit === null ? (row.unit ? `${t.noAmount} (${t.unit}: ${row.unit})` : t.noAmount) : `${row.amount_per_unit} ${row.unit ?? t.noUnit} ${t.perUnit}`}
                  </p>
                  <p className="text-sm">
                    {t.ingredientSource} {row.label_source}
                  </p>
                  {removing === row.id ? (
                    <div id={`product-${product.id}-confirm-${row.id}`} tabIndex={-1} role="group" aria-label={`${t.confirmRemove} ${nameOf(row.substance)}`} className="flex flex-wrap items-center gap-2">
                      <span>{t.confirmRemove}</span>
                      <Button aria-disabled={busy} className="min-h-11 aria-disabled:opacity-50" onClick={() => void act(() => removeIngredient(product.id, row.id), t.ingredientRemoved)}>
                        {t.confirmYes} ({nameOf(row.substance)})
                      </Button>
                      <Button variant="secondary" className="min-h-11" onClick={() => close("remove", row.id)}>
                        {t.cancel}
                      </Button>
                    </div>
                  ) : (
                    <div className="flex flex-wrap gap-2">
                      <Button id={`product-${product.id}-edit-btn-${row.id}`} variant="secondary" className="min-h-11" onClick={() => open("edit", row.id)}>
                        {t.edit} ({nameOf(row.substance)})
                      </Button>
                      <Button id={`product-${product.id}-remove-btn-${row.id}`} variant="secondary" className="min-h-11" onClick={() => open("remove", row.id)}>
                        {t.remove} ({nameOf(row.substance)})
                      </Button>
                    </div>
                  )}
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      <IngredientForm t={t} productName={product.name} id={`product-${product.id}-add`} substances={substances} editing={null} submit={add} />
      <Notice t={t} msg={notice.msg} />
    </li>
  );
}
