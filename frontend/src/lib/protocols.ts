// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the owner protocol endpoints (reads, draft create and edit, publish, unpublish, fork). Types follow
// openspec/contracts/m03/api.json (schemas Protocol, ProtocolVersion, Diff).
// The browser session cookie plus the X-CSRFToken header authenticate every call.

import { csrfToken } from "@/lib/allauth";
import type { Cadence } from "@/lib/exercise";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Level = "" | "medical" | "research";
export type Origin = "curated" | "community";

/** As the owner declares it, never inferred. */
export type Phase = "initiation" | "titration" | "maintenance";

export interface Intervention {
  name: string;
  /** An exact decimal string, "" when none; shown as received. */
  amount: string;
  /** Kept as entered, not a UCUM code. */
  unit: string;
  /** Free text, not a FHIR Timing. */
  schedule: string;
  basis: "absolute" | "per_body_weight";
  provenance: "" | "human-derived" | "animal-derived";
  provenance_source: string;
  route: string;
  formulation: string;
  // The planning keys (docs/api-protocols.md) are in the answer only when set.
  cadence?: Cadence;
  /** The first day, YYYY-MM-DD; only together with `cadence`. */
  cadence_start?: string;
  as_needed?: boolean;
  substance_id?: number;
  phase?: Phase;
}

export interface Cycle {
  label: string;
  on_days: number;
  off_days: number;
}

export interface Measure {
  loinc_code: string;
  purpose: "efficacy" | "safety" | "baseline";
  /** The owner's own choice of how often to repeat the test; in the answer only when set. */
  interval_days?: number;
  optional?: boolean;
}

export interface Protocol {
  id: number;
  title: string;
  state: "draft" | "active" | "paused" | "completed";
  origin: Origin;
  level: Level;
  in_effect_since: string | null;
  tracked_since: string;
  /** analytic: recorded as it happened; synthesized: rebuilt afterwards. */
  history: "analytic" | "synthesized";
  lineage_note: string;
  interventions: Intervention[];
  cycles: Cycle[];
  measures: Measure[];
  goals: string[];
  latest_version: number | null;
  /** True while a publication of this protocol is live. */
  published: boolean;
  missing?: string[];
  /** Set only on the answer to a PATCH that created a version. */
  version?: ProtocolVersion;
}

export interface ProtocolVersion {
  number: number;
  origin: Origin;
  level: Level;
  created_at: string;
  reason: string;
}

export interface FacetDiff {
  changed: boolean;
  unified: string[];
}

export interface FieldChange {
  field: string;
  old: unknown;
  new: unknown;
}

export interface Diff {
  from: number;
  to: number;
  facets: Record<"interventions" | "doses" | "cycles" | "measures", FacetDiff>;
  changes: FieldChange[];
}

/** `data` is set only for a 200 whose body has the expected shape. */
export interface Fetched<T> {
  status: number;
  data: T | null;
  /** The message of a refusal (a 400 body), when the API gave one. */
  detail: string;
}

async function readJson(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

/** The first message of a 400 body as "<path>: <message>" (a bare message for a general `detail`), so the user can tell which row failed. */
function refusalOf(body: unknown): string {
  if (typeof body !== "object" || body === null) return "";
  for (const [key, value] of Object.entries(body)) {
    const message = typeof value === "string" ? value : Array.isArray(value) ? value[0] : null;
    if (typeof message !== "string") continue;
    return key === "detail" || key === "non_field_errors" ? message : `${key}: ${message}`;
  }
  return "";
}

export async function get<T>(
  path: string,
  fits: (body: unknown) => boolean,
): Promise<Fetched<T>> {
  const res = await fetch(`${API_URL}${path}`, {
    method: "GET",
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  const body = await readJson(res);
  const ok = res.status === 200 && fits(body);
  return {
    status: res.status,
    data: ok ? (body as T) : null,
    detail: res.status === 400 ? refusalOf(body) : "",
  };
}

export const isObject = (body: unknown): boolean =>
  typeof body === "object" && body !== null && !Array.isArray(body);

const base = (id: string): string => `/api/protocols/${encodeURIComponent(id)}/`;

export function fetchProtocols(): Promise<Fetched<Protocol[]>> {
  return get("/api/protocols/", Array.isArray);
}

export function fetchProtocol(id: string): Promise<Fetched<Protocol>> {
  return get(base(id), isObject);
}

export function fetchVersions(id: string): Promise<Fetched<ProtocolVersion[]>> {
  return get(`${base(id)}versions/`, Array.isArray);
}

export function fetchDiff(
  id: string,
  from: string,
  to: string,
): Promise<Fetched<Diff>> {
  const query = `from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`;
  return get(`${base(id)}diff/?${query}`, isObject);
}

/** The answer to a write call: the status, the new body on success, the refusal text on a 400. */
export interface Acted<T> {
  status: number;
  data: T | null;
  detail: string;
}

/** Fields of PublicProtocol that the page reads (openspec/contracts/m03/api.json). */
export interface Published {
  id: number;
  published_version: number;
}

export async function act<T>(
  path: string,
  body: Record<string, unknown> | null,
  expected: number,
  method: "POST" | "PATCH" = "POST",
): Promise<Acted<T>> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-CSRFToken": csrfToken(),
  };
  if (body !== null) headers["Content-Type"] = "application/json";
  const res = await fetch(`${API_URL}${path}`, {
    method,
    credentials: "include",
    headers,
    body: body === null ? undefined : JSON.stringify(body),
  });
  const parsed = await readJson(res);
  const ok = res.status === expected && isObject(parsed);
  return {
    status: res.status,
    data: ok ? (parsed as T) : null,
    detail: res.status === 400 ? refusalOf(parsed) : "",
  };
}

/** `withheld` null leaves the key out, so the API keeps earlier choices; a list, even empty, replaces them. */
export function publishProtocol(
  id: string,
  reason: string,
  withheld: string[] | null,
): Promise<Acted<Published>> {
  const body = withheld === null ? { reason } : { reason, withheld_items: withheld };
  return act(`${base(id)}publish/`, body, 200);
}

export function unpublishProtocol(
  id: string,
  reason: string,
): Promise<Acted<{ id: number; published: false }>> {
  return act(`${base(id)}unpublish/`, { reason }, 200);
}

export function forkProtocol(id: string): Promise<Acted<Protocol>> {
  return act(`${base(id)}fork/`, null, 201);
}

/** `POST /api/protocols/`: a new draft; the body is sent exactly as built by the form. */
export function createProtocol(body: Record<string, unknown>): Promise<Acted<Protocol>> {
  return act("/api/protocols/", body, 201);
}

/** `PATCH /api/protocols/<id>/`: only the changed fields; a reason (and `acknowledge`) only once the draft is left. */
export function patchProtocol(id: string, body: Record<string, unknown>): Promise<Acted<Protocol>> {
  return act(base(id), body, 200, "PATCH");
}
