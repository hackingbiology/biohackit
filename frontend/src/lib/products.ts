// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the owner product endpoints under /api/substances/products/ (backend/substances/product_views.py).
// Shapes follow `product_data` and `ingredient_data`. `amount_per_unit` is the API's exact decimal text or null
// (the label gives no amount); it is never turned into a number here.

import { csrfToken } from "@/lib/allauth";
import { isObject } from "@/lib/nutrition";
import type { Fetched } from "@/lib/protocols";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const BASE = "/api/substances/products/";

export interface Ingredient {
  id: number;
  /** Catalog substance id; it cannot change after the row is created. */
  substance: number;
  amount_per_unit: string | null;
  unit: string | null;
  label_source: string;
}

export interface Product {
  id: number;
  name: string;
  label_source: string;
  /** ISO date the label was fetched. */
  label_fetched_on: string;
  ingredients: Ingredient[];
}

/** The 400 body of the API, field by field: `{ unit: "is required when an amount is given." }`. */
export type FieldErrors = Record<string, string>;

export interface Reply<T> extends Fetched<T> {
  /** Set only for a 400: each message the API gave, under its field name ("detail" for a general one). */
  fields: FieldErrors;
}

export interface ProductInput {
  name: string;
  label_source: string;
  label_fetched_on: string;
}

/** `amount_per_unit: null` and `unit: null` record that the label gives no amount. */
export interface IngredientInput {
  amount_per_unit: string | null;
  unit: string | null;
  label_source: string;
}

function fieldsOf(body: unknown): FieldErrors {
  if (!isObject(body)) return {};
  const out: FieldErrors = {};
  for (const [key, value] of Object.entries(body)) {
    const message = typeof value === "string" ? value : Array.isArray(value) ? value[0] : null;
    if (typeof message === "string") out[key] = message;
  }
  return out;
}

const isIngredient = (b: unknown): boolean =>
  isObject(b) &&
  typeof b.id === "number" &&
  typeof b.substance === "number" &&
  typeof b.label_source === "string" &&
  (typeof b.amount_per_unit === "string" || b.amount_per_unit === null);

const isProduct = (b: unknown): boolean =>
  isObject(b) &&
  typeof b.id === "number" &&
  typeof b.name === "string" &&
  typeof b.label_fetched_on === "string" &&
  Array.isArray(b.ingredients) &&
  b.ingredients.every(isIngredient);

async function call<T>(
  method: "GET" | "POST" | "PATCH" | "DELETE",
  path: string,
  fits: (body: unknown) => boolean,
  okStatus: number,
  payload?: unknown,
): Promise<Reply<T>> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method !== "GET") headers["X-CSRFToken"] = csrfToken();
  if (payload !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(API_URL + path, {
    method,
    credentials: "include",
    headers,
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  const fields = res.status === 400 ? fieldsOf(body) : {};
  const ok = res.status === okStatus && fits(body);
  return {
    status: res.status,
    data: ok ? (body as T) : null,
    detail: Object.values(fields)[0] ?? "",
    fields,
  };
}

export const fetchProducts = () =>
  call<Product[]>("GET", BASE, (b) => Array.isArray(b) && b.every(isProduct), 200);

export const createProduct = (input: ProductInput) => call<Product>("POST", BASE, isProduct, 201, input);

/** The substance is chosen once, here; the API does not let an edit change it. */
export const addIngredient = (productId: number, substance: number, input: IngredientInput) =>
  call<Ingredient>("POST", `${BASE}${productId}/ingredients/`, isIngredient, 201, { substance, ...input });

export const editIngredient = (productId: number, ingredientId: number, input: IngredientInput) =>
  call<Ingredient>("PATCH", `${BASE}${productId}/ingredients/${ingredientId}/`, isIngredient, 200, input);

/** 204 with no body; `data` is `true` on success. */
export const removeIngredient = (productId: number, ingredientId: number) =>
  call<true>("DELETE", `${BASE}${productId}/ingredients/${ingredientId}/`, () => true, 204).then((r) =>
    r.status === 204 ? { ...r, data: true as const } : r,
  );
