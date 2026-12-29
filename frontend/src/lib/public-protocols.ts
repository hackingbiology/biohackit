// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Client for the anonymous public protocol endpoints (GET /api/public/protocols/ and
// /api/public/protocols/<id>/). Types follow openspec/contracts/m03/api.json (schemas
// PublicProtocol, PublicIntervention, PublicLineage). No cookie is sent: the API reads no
// session there, and the pages show only what these answers hold. Copying reuses
// forkProtocol of lib/protocols, which needs the session.

import { isObject, type Cycle, type Fetched, type Level, type Measure, type Origin } from "@/lib/protocols";

export { forkProtocol } from "@/lib/protocols";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** The stored item without product_id and units_per_day; keys past `schedule` are optional in the contract. */
export interface PublicIntervention {
  name: string;
  amount: string;
  unit: string;
  schedule: string;
  basis?: "absolute" | "per_body_weight";
  provenance?: "" | "human-derived" | "animal-derived";
  provenance_source?: string;
  route?: string;
  formulation?: string;
}

/** Shown by the API only while the source protocol is itself published. */
export interface PublicLineage {
  protocol: number;
  version: number;
}

export interface PublicProtocol {
  id: number;
  title: string;
  origin: Origin;
  level: Level;
  published_version: number;
  goals: string[];
  cycles: Cycle[];
  interventions: PublicIntervention[];
  measures: Measure[];
  forked_from: PublicLineage | null;
}

async function getPublic<T>(path: string, fits: (body: unknown) => boolean): Promise<Fetched<T>> {
  const res = await fetch(`${API_URL}${path}`, {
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
  const ok = res.status === 200 && fits(body);
  return { status: res.status, data: ok ? (body as T) : null, detail: "" };
}

export function fetchPublicProtocols(): Promise<Fetched<PublicProtocol[]>> {
  return getPublic("/api/public/protocols/", Array.isArray);
}

export function fetchPublicProtocol(id: string): Promise<Fetched<PublicProtocol>> {
  return getPublic(`/api/public/protocols/${encodeURIComponent(id)}/`, isObject);
}

/** The library page of one protocol: a query-string page, so the static export needs no shell (Q2545). */
export function libraryHref(id: number | string): string {
  return `/library/protocol?id=${encodeURIComponent(String(id))}`;
}
