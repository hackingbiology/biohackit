// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) HackingBiology 2026 — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the substance catalog read and the name lookup (docs/api-substances.md). Types follow
// backend/substances/views.py (`_substance_data`, `_code_data`, ResolveNameView). Values are shown as received.

import { act, get, type Acted, type Fetched } from "@/lib/protocols";

export interface SubstanceCode {
  id: number;
  system: string;
  code: string;
  source: string;
  /** ISO date the code was fetched. */
  fetched_on: string;
  provisional: boolean;
}

export interface Substance {
  id: number;
  name: string;
  substance_class: string;
  class_source: string;
  class_fetched_on: string | null;
  codes: SubstanceCode[];
}

export interface Resolution {
  status: "resolved" | "ambiguous";
  reason: string;
  substance: Substance | null;
  codes: SubstanceCode[];
  review_item_id: number | null;
}

export function fetchSubstances(): Promise<Fetched<Substance[]>> {
  return get("/api/substances/", Array.isArray);
}

/** Only `name` is sent: the API does not use `language` to match (Q118, Q1997). */
export function resolveName(name: string): Promise<Acted<Resolution>> {
  return act("/api/substances/resolve/", { name }, 200);
}

/** Case-insensitive substring on the names as returned; no fuzzy ranking (Q1995). */
export function filterByName(list: Substance[], text: string): Substance[] {
  const needle = text.trim().toLocaleLowerCase();
  if (needle === "") return list;
  return list.filter((s) => s.name.toLocaleLowerCase().includes(needle));
}
