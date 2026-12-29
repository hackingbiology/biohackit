// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import type { ProductsStrings } from "@/lib/i18n";
import { createProduct } from "@/lib/products";
import { fieldClass } from "../therapies/fields";
import { Notice, problemText, useNotice } from "./notice";

type Field = "name" | "label_source" | "label_fetched_on";

/** Add a product. Name, label source and fetch date are all required; no date is filled in. */
export function ProductForm({ t, onAdded }: { t: ProductsStrings; onAdded: () => Promise<boolean> }) {
  const [name, setName] = useState("");
  const [source, setSource] = useState("");
  const [date, setDate] = useState("");
  const [busy, setBusy] = useState(false);
  const [bad, setBad] = useState<{ field: Field; text: string } | null>(null);
  const notice = useNotice();

  const block = (field: Field, text: string) => {
    setBad({ field, text });
    document.getElementById(`product-${field}`)?.focus();
  };

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBad(null);
    if (!name.trim()) return block("name", t.needName);
    if (!source.trim()) return block("label_source", t.needSource);
    if (!date) return block("label_fetched_on", t.needDate);
    setBusy(true);
    try {
      const res = await createProduct({ name: name.trim(), label_source: source.trim(), label_fetched_on: date });
      if (res.data) {
        setName("");
        setSource("");
        setDate("");
        const fresh = await onAdded();
        notice.say(fresh ? t.productAdded : `${t.productAdded} ${t.refreshFailed}`);
      } else {
        const p = problemText(t, res);
        notice.say(p.text, p.signIn);
      }
    } catch {
      notice.say(t.saveError);
    } finally {
      setBusy(false);
    }
  }

  const attrs = (field: Field) => ({
    "aria-invalid": bad?.field === field ? true : undefined,
    "aria-describedby": bad?.field === field ? "product-problem" : undefined,
  });

  return (
    <form onSubmit={submit} noValidate className="space-y-4" aria-label={t.addHeading}>
      <div className="space-y-1">
        <label htmlFor="product-name" className="block text-sm font-medium">
          {t.productName}
        </label>
        <input id="product-name" autoComplete="off" value={name} onChange={(e) => setName(e.target.value)} className={fieldClass} {...attrs("name")} />
      </div>
      <div className="space-y-1">
        <label htmlFor="product-label_source" className="block text-sm font-medium">
          {t.labelSource}
        </label>
        <input id="product-label_source" autoComplete="off" value={source} onChange={(e) => setSource(e.target.value)} className={fieldClass} {...attrs("label_source")} />
      </div>
      <div className="space-y-1">
        <label htmlFor="product-label_fetched_on" className="block text-sm font-medium">
          {t.fetchedOn}
        </label>
        <input id="product-label_fetched_on" type="date" value={date} onChange={(e) => setDate(e.target.value)} className={fieldClass} {...attrs("label_fetched_on")} />
      </div>
      {bad && (
        <p id="product-problem" role="alert" className="text-sm text-red-700 dark:text-red-300">
          {bad.text}
        </p>
      )}
      <Notice t={t} msg={notice.msg} />
      <Button type="submit" aria-disabled={busy} className="min-h-11 w-full aria-disabled:opacity-50">
        {busy ? t.working : t.addProduct}
      </Button>
    </form>
  );
}
