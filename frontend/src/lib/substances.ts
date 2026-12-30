// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the substance catalog read and the name lookup (docs/api-substances.md). Types follow
// backend/substances/views.py (`_substance_data`, `_code_data`, ResolveNameView). Values are shown as received.

import type { EntryRef } from "@/lib/catalog";
import { act, get, isObject, type Acted, type Fetched } from "@/lib/protocols";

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
  /** Its entries in the evidence catalog. */
  catalog_entries: EntryRef[];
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

/** Fields of the staff review item that the pages read (backend/substances/views.py `_item_data`). */
export interface ReviewItem {
  id: number;
  submitted_name: string;
  language: string;
  reason: string;
  candidate_substance_ids: number[];
  status: "open" | "resolved" | "rejected";
  resolved_substance: number | null;
}

/** Fields of a synonym that the pages read (`_synonym_data`); `reviewer` null and `accepted_by` empty means it waits for a reviewer. */
export interface Synonym {
  id: number;
  substance: number;
  name: string;
  language: string;
  source: string;
  reviewer: number | null;
  /** "rule" when the name resolves without a reviewer (evidence catalog). */
  accepted_by: "" | "rule";
}

const QUEUE = "/api/substances/review-queue/";
const SYNONYMS = "/api/substances/synonyms/";

/** Staff only: the open items (the API's default status). */
export function fetchReviewQueue(): Promise<Fetched<ReviewItem[]>> {
  return get(QUEUE, Array.isArray);
}

/** Sends the chosen substance id only; the caller makes sure one was chosen. */
export function resolveItem(id: number, substance: number): Promise<Acted<ReviewItem>> {
  return act(`${QUEUE}${id}/resolve/`, { substance }, 200);
}

export function rejectItem(id: number): Promise<Acted<ReviewItem>> {
  return act(`${QUEUE}${id}/reject/`, null, 200);
}

export function fetchSynonyms(): Promise<Fetched<Synonym[]>> {
  return get(SYNONYMS, Array.isArray);
}

export function approveSynonym(id: number): Promise<Acted<Synonym>> {
  return act(`${SYNONYMS}${id}/approve/`, null, 200);
}

/** One name of a submitted list (backend/substances/views.py `_extraction_item_data`; the fields the page reads). */
export interface ExtractionItem {
  id: number;
  submitted_name: string;
  language: string;
  status: "resolved" | "not_understood";
  /** The catalog substance the name was recognised as. */
  substance: number | null;
  decision: "" | "corrected" | "left_out";
  decided_substance: number | null;
}

/** `submitted`, `recognised` and `not_understood` are counted by the API; the page never counts. */
export interface Extraction {
  id: number;
  committed_at: string | null;
  submitted: number;
  recognised: number;
  not_understood: number;
  items: ExtractionItem[];
}

export interface ExtractionEntry {
  name: string;
  /** Left out of the request when empty (the API does not use it to match, Q118). */
  language?: string;
}

const EXTRACTIONS = "/api/substances/extractions/";

/** The most names one check takes (`MAX_ENTRIES` in backend/substances/extraction.py, Q121). */
export const MAX_CHECK_ENTRIES = 50;

export function submitExtraction(entries: ExtractionEntry[]): Promise<Acted<Extraction>> {
  return act(EXTRACTIONS, { entries }, 201);
}

export function getExtraction(id: number): Promise<Fetched<Extraction>> {
  return get(`${EXTRACTIONS}${id}/`, isObject);
}

/** `substance` is sent for "corrected" only. */
export function decideExtractionItem(
  extraction: number,
  item: number,
  decision: { decision: "corrected"; substance: number } | { decision: "left_out" },
): Promise<Acted<ExtractionItem>> {
  return act(`${EXTRACTIONS}${extraction}/items/${item}/decide/`, decision, 200);
}

export function commitExtraction(id: number): Promise<Acted<Extraction>> {
  return act(`${EXTRACTIONS}${id}/commit/`, null, 200);
}
