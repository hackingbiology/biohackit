// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useBrowserLocale, useDocumentTitle } from "@/lib/browser-locale";
import { productsStrings } from "@/lib/i18n";
import { fetchProducts, type Product } from "@/lib/products";
import { fetchSubstances, type Substance } from "@/lib/substances";
import { ProductCard } from "./ProductCard";
import { ProductForm } from "./ProductForm";

type Loaded =
  | { state: "loading" }
  | { state: "error" }
  | { state: "signed-out" }
  | { state: "ready"; products: Product[]; substances: Substance[] };

// Products (M03 TG-l part 4): the user's own products and the ingredients their labels declare.
// Amounts are shown as the API returned them; nothing is computed, summed or seeded here.
// IT/ZH fall back to EN, so the content carries lang="en" (WCAG 3.1.2).
export default function ProductsPage() {
  const t = productsStrings[useBrowserLocale()];
  useDocumentTitle(t.title);
  const [loaded, setLoaded] = useState<Loaded>({ state: "loading" });

  // Resolves true when the list was read again. A failed read keeps the last ready data, so a change that was
  // saved is not hidden behind a load error; the caller then says the list could not be refreshed.
  const load = useCallback(async (): Promise<boolean> => {
    const failed = (prev: Loaded): Loaded => (prev.state === "ready" ? prev : { state: "error" });
    try {
      const [products, substances] = await Promise.all([fetchProducts(), fetchSubstances()]);
      if (products.data && substances.data) {
        setLoaded({ state: "ready", products: products.data, substances: substances.data });
        return true;
      }
      const out = products.status === 401 || products.status === 403;
      setLoaded((prev) => (out ? { state: "signed-out" } : failed(prev)));
    } catch {
      setLoaded(failed);
    }
    return false;
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <main lang={t.lang} className="mx-auto max-w-xl space-y-8 p-4 pb-20 sm:p-8">
      <div className="space-y-1">
        <h1 className="text-2xl font-bold">{t.title}</h1>
        <p>{t.intro}</p>
      </div>
      {loaded.state === "loading" && <p role="status">{t.loading}</p>}
      {loaded.state === "error" && <p role="alert">{t.loadError}</p>}
      {loaded.state === "signed-out" && (
        <p role="alert">
          {t.signIn}{" "}
          <Link href="/sign-in" className="underline underline-offset-4">
            {t.signInLink}
          </Link>
        </p>
      )}
      {loaded.state === "ready" && (
        <>
          <section aria-labelledby="products-add" className="space-y-3">
            <h2 id="products-add" className="text-xl font-semibold">
              {t.addHeading}
            </h2>
            <ProductForm t={t} onAdded={load} />
          </section>
          <section aria-labelledby="products-list" className="space-y-3">
            <h2 id="products-list" className="text-xl font-semibold">
              {t.listHeading}
            </h2>
            {loaded.products.length === 0 ? (
              <p>{t.noProducts}</p>
            ) : (
              <ul className="space-y-4">
                {loaded.products.map((p) => (
                  <ProductCard key={p.id} t={t} product={p} substances={loaded.substances} reload={load} />
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}
