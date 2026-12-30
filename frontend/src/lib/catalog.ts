// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// Client for the evidence catalog (openspec/contracts/e01/api.json). No cookie is sent, except for the staff list.

import { get, isObject, type Fetched } from "@/lib/protocols";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Side = "benefit" | "risk";
export type EvidenceLevel = "high" | "medium" | "low" | "speculative";
export type Kind =
  | "substance"
  | "combination"
  | "practice"
  | "procedure"
  | "avoidance"
  | "comparison"
  | "unknown";
export const LEVELS: EvidenceLevel[] = ["high", "medium", "low", "speculative"];

export interface Source {
  name: string;
  publisher: string;
  licence: string;
  licence_url: string;
  url: string;
}
export interface EntryRef {
  slug: string;
  name: string;
  state: "live" | "withdrawn";
}
export interface EntryLine extends EntryRef {
  kind: Kind;
  category: { key: string; name: string };
  conclusion: string;
  finding_counts: Record<Side, Record<EvidenceLevel, number>>;
  reviewed_on: string;
  url: string;
}
export interface Finding {
  side: Side;
  level: EvidenceLevel;
  title: string;
  text: string;
  conflicted: boolean;
  not_central_to: string;
}
export interface Section {
  key: string;
  title: string;
  text: string;
}
/** A code of the linked substance, as it is today. */
export interface EntryCode {
  system: string;
  code: string;
  source: string;
  fetched_on: string;
  provisional: boolean;
}
export interface Entry extends EntryLine {
  source: Source;
  title: string;
  doi: string;
  modified_on: string;
  version: number;
  is_current: boolean;
  structure_ok: boolean;
  /** Id in the substance registry. */
  substance: number | null;
  codes: EntryCode[];
  no_single_compound: boolean;
  other_names: { name: string; ambiguous: boolean }[];
  findings: Finding[];
  sections: Section[];
  citations: { study: number; label: string; url: string; pmid: string }[];
}
export interface VersionList extends EntryRef {
  versions: { version: number; modified_on: string; loaded_at: string; is_current: boolean }[];
}
export interface Overview {
  sources: Source[];
  entries: number;
  loaded_at: string | null;
  categories: { key: string; name: string; description: string; count: number }[];
  latest: (EntryRef & { modified_on: string })[];
}
export interface Page<T> {
  sources: Source[];
  count: number;
  page: number;
  pages: number;
  results: T[];
}
export interface FindingLine {
  entry: EntryRef;
  side: Side;
  level: EvidenceLevel;
  title: string;
  conflicted: boolean;
  not_central_to: string;
}
export interface MarkerLine {
  entry: EntryRef;
  marker: string;
  range: string;
  why: string;
}
export interface Study {
  sources: Source[];
  id: number;
  url: string;
  pmid: string;
  entries: { entry: EntryRef; label: string }[];
}

/** An entry a person should look at (schema CodeReviewLine; the fields the page reads). */
export interface CodeReviewLine {
  entry: EntryRef;
  outcome: string;
  cid: number | null;
  found: { name: string; cids: number[] }[];
  checked_on: string;
  same_compound: { id: number; name: string }[];
}

/** Staff only, so the session cookie is sent. */
export function fetchCodeReview(page: number): Promise<Fetched<Omit<Page<CodeReviewLine>, "sources">>> {
  return get(`/api/catalog/code-review/?page=${page}`, isObject);
}

export async function fetchCatalog<T>(path: string): Promise<Fetched<T>> {
  const res = await fetch(`${API_URL}/api/catalog/${path}`, {
    method: "GET",
    credentials: "omit",
    headers: { Accept: "application/json" },
  });
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  const ok = res.status === 200 && typeof body === "object" && body !== null;
  return { status: res.status, data: ok ? (body as T) : null, detail: "" };
}

/** Only the given keys that hold a value, so an address stays short and can be shared. */
export function query(params: URLSearchParams, keys: string[], change: Record<string, string> = {}): string {
  const out = new URLSearchParams();
  for (const key of keys) {
    const value = change[key] ?? params.get(key) ?? "";
    if (value) out.set(key, value);
  }
  const text = out.toString();
  return text ? `?${text}` : "";
}

export function entryHref(slug: string): string {
  return `/catalog/${encodeURIComponent(slug)}`;
}

/** The number in `?version=`; null when it cannot be a stored version. */
export function versionNumber(text: string): number | null {
  return /^[1-9]\d{0,8}$/.test(text) ? Number(text) : null;
}

/** The names the code systems call themselves, the same in every language. */
const SYSTEMS: Record<string, string> = { rxcui: "RxCUI", pubchem_cid: "PubChem CID", unii: "UNII", atc: "ATC" };

export function systemName(system: string): string {
  return SYSTEMS[system] ?? system;
}

export function slugFromPath(path: string): string | null {
  const found = /^\/catalog\/([^/]+)\/?$/.exec(path);
  return found ? decodeURIComponent(found[1]) : null;
}

/** The first sentence of the source's own conclusion. */
export function firstSentence(text: string): string {
  return /^[\s\S]*?[.!?](?=\s+[A-Z]|\s*$)/.exec(text)?.[0] ?? text;
}
