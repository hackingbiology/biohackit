// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Small pure helpers shared by the marker chart and its table.

import type { LabStrings, Locale, MarkerStrings } from "@/lib/i18n";
import type { RangeFound, RangeStatus, Source, Span } from "@/lib/dashboard";

const DATE_LOCALES: Record<Locale, string> = {
  en: "en-GB",
  it: "it-IT",
  zh: "zh-CN",
};

/** YYYY-MM-DD to the date words of the language: "3 Dec 2026". */
export function formatDate(iso: string, locale: Locale): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!match) return iso;
  const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  return new Intl.DateTimeFormat(DATE_LOCALES[locale], {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(date);
}

/** "name amount unit, vN"; a therapy has no version. */
export function spanLabel(span: Span): string {
  const base = [span.name, span.amount, span.unit].filter((part) => part !== "").join(" ");
  return span.version === null ? base : `${base}, v${span.version}`;
}

export function validationText(state: string, lab: LabStrings): string {
  switch (state) {
    case "entered":
      return lab.stateEntered;
    case "user_confirmed":
      return lab.stateUserConfirmed;
    case "source_verified":
      return lab.stateSourceVerified;
    case "disputed":
      return lab.stateDisputed;
    case "retracted":
      return lab.stateRetracted;
    default:
      return state;
  }
}

/** The word and symbol of a range status; never colour alone. */
export function rangeDisplay(range: RangeStatus, t: MarkerStrings): { symbol: string; word: string } {
  if (range.status === "none") return { symbol: "", word: t.statusNone };
  switch (range.status) {
    case "inside":
      return { symbol: "●", word: t.statusInside };
    case "above":
      return { symbol: "▲", word: t.statusAbove };
    case "below":
      return { symbol: "▼", word: t.statusBelow };
    default:
      return { symbol: "", word: t.statusNotComparable };
  }
}

/** Bounds as stored; a missing bound is open-ended. */
export function rangeBounds(range: RangeFound): string {
  const unit = range.unit === "" ? "" : ` ${range.unit}`;
  if (range.low !== null && range.high !== null) return `${range.low}–${range.high}${unit}`;
  if (range.low !== null) return `≥ ${range.low}${unit}`;
  if (range.high !== null) return `≤ ${range.high}${unit}`;
  return "";
}

export function sourceName(source: Source): string {
  return source.version === "" ? source.name : `${source.name} ${source.version}`;
}

export function isHttpUrl(url: string): boolean {
  return /^https?:\/\/\S+$/i.test(url);
}
