// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// Client for GET /api/protocols/taking/ (openspec/contracts/m03/api.json, schema Taking). Every number comes from the
// API as text and is shown as received: nothing is added up here.

import type { EntryRef } from "@/lib/catalog";
import type { Cadence } from "@/lib/exercise";
import { get, isObject } from "@/lib/protocols";
import { localDate } from "@/lib/today";

export interface Ref {
  id: number;
  name: string;
}

/** What names an item: its protocol and its place in the version in effect. */
export interface ItemKey {
  protocol: number;
  position: number;
}

export interface TakenItem extends ItemKey {
  protocol_title: string;
  name: string;
  dose: { amount: string; unit: string; basis: "absolute" | "per_body_weight" };
  /** The person's own words; "" when none. */
  schedule: string;
  cadence: Cadence | null;
  as_needed: boolean;
  product: Ref | null;
  substance: (Ref & { catalog_entries: EntryRef[] }) | null;
  since: string;
}

export interface Contribution extends ItemKey {
  product: number;
  product_name: string;
  units_per_day: string;
  amount_per_unit: string;
  per_day: string;
}

export interface Total {
  substance: number;
  name: string;
  /** One for each unit: units are never converted. */
  amounts: { unit: string; amount: string; contributions: Contribution[] }[];
}

export interface NotCounted extends ItemKey {
  name: string;
  product: Ref | null;
  substance: Ref | null;
  /** A code; one that the page does not know is shown as it is. */
  reason: string;
}

export interface Taking {
  date: string;
  in_use: TakenItem[];
  paused: TakenItem[];
  totals: Total[];
  not_counted: NotCounted[];
}

export type TakingOutcome = { kind: "ok"; taking: Taking } | { kind: "signedOut" | "error" };

function isTaking(body: unknown): boolean {
  if (!isObject(body)) return false;
  const { in_use, paused, totals, not_counted } = body as Taking;
  return [in_use, paused, totals, not_counted].every(Array.isArray);
}

/** What the person takes today, by the date of their device. Rejects when the server is not reached. */
export async function fetchTaking(): Promise<TakingOutcome> {
  const { status, data } = await get<Taking>(`/api/protocols/taking/?date=${localDate()}`, isTaking);
  if (data) return { kind: "ok", taking: data };
  return { kind: status === 401 || status === 403 ? "signedOut" : "error" };
}

export const keyOf = ({ protocol, position }: ItemKey): string => `${protocol}/${position}`;

/** Whether the total holds something that is not taken every day. */
export function countsSomeDays({ in_use, totals }: Taking): boolean {
  const counted = new Set(totals.flatMap((x) => x.amounts.flatMap((a) => a.contributions.map(keyOf))));
  return in_use.some((item) => counted.has(keyOf(item)) && item.cadence !== null && item.cadence.mode !== "daily");
}
