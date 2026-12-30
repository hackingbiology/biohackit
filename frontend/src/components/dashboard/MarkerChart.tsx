// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

"use client";

// One marker over time: inline SVG chart, summary sentence as its name, bands,
// span bars, and a table that is always available (M09 design 6.2 and 6.9).

import { useId, useState } from "react";
import { labStrings, markerStrings, type Locale, type MarkerStrings } from "@/lib/i18n";
import type { Marker, RangeFound, Span } from "@/lib/dashboard";
import { MarkerTable } from "./MarkerTable";
import {
  formatDate,
  isHttpUrl,
  rangeBounds,
  sourceName,
  spanLabel,
} from "./marker-format";

const PLOT_LEFT = 5;
const PLOT_RIGHT = 95;
const PLOT_TOP = 6;
const PLOT_BOTTOM = 60;
const SPAN_TOP = 65;
const SPAN_ROW = 5;
const SPAN_BAR_HEIGHT = 1.6;
const MAX_BARS = 6;
const MAX_LABELS = 60;

const RANGE_KINDS = ["laboratory", "optimal", "safety"] as const;
type RangeKind = (typeof RANGE_KINDS)[number];

function dateMs(iso: string): number | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!match) return null;
  return Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
}

function numberOrNull(text: string | null): number | null {
  if (text === null || text.trim() === "") return null;
  const value = Number(text);
  return Number.isFinite(value) ? value : null;
}

function rangeLabel(kind: RangeKind, t: MarkerStrings): string {
  if (kind === "laboratory") return t.rangeLaboratory;
  if (kind === "optimal") return t.rangeOptimal;
  return t.rangeSafety;
}

function sourceLink(source: RangeFound["source"]) {
  const name = sourceName(source);
  return isHttpUrl(source.url) ? (
    <a href={source.url} className="underline" rel="noopener noreferrer">
      {name}
    </a>
  ) : (
    <>{name}</>
  );
}

export function MarkerChart({ marker, locale }: { marker: Marker; locale: Locale }) {
  const baseId = useId().replace(/:/g, "");
  const [showTable, setShowTable] = useState(false);
  const t = markerStrings[locale];
  const lab = labStrings[locale];

  if (marker.points.length === 0) return null;

  const plotted = marker.points.flatMap((point) => {
    const value = numberOrNull(point.result.value);
    const time = point.result.date === null ? null : dateMs(point.result.date);
    return value === null || time === null ? [] : [{ point, value, time }];
  });
  if (plotted.length === 0) return null;

  const summaryId = `marker-summary-${baseId}`;
  const tableId = `marker-table-${baseId}`;
  const latest = marker.points[marker.points.length - 1];
  const first = marker.points[0];
  const firstDate = first.result.date === null ? lab.notGiven : formatDate(first.result.date, locale);
  const lastDate =
    latest.result.date === null ? lab.notGiven : formatDate(latest.result.date, locale);
  const template = marker.points.length === 1 ? t.summaryOne : t.summary;
  const summary = template
    .replace("{n}", String(marker.points.length))
    .replace("{first}", firstDate)
    .replace("{last}", lastDate)
    .replace("{value}", latest.result.value ?? lab.notGiven)
    .replace("{unit}", latest.result.unit === "" ? lab.notGiven : latest.result.unit)
    .replace("{date}", lastDate);

  const latestRanges = latest.ranges;
  const bands = RANGE_KINDS.flatMap((kind) => {
    const range = latestRanges[kind];
    return range.status === "none" ? [] : [{ kind, range }];
  });

  const scaleValues = plotted.map((entry) => entry.value);
  for (const { range } of bands) {
    for (const bound of [range.low, range.high]) {
      const value = numberOrNull(bound);
      if (value !== null) scaleValues.push(value);
    }
  }
  let low = Math.min(...scaleValues);
  let high = Math.max(...scaleValues);
  if (low === high) {
    const pad = Math.abs(low) * 0.05 || 1;
    low -= pad;
    high += pad;
  } else {
    const pad = (high - low) * 0.05;
    low -= pad;
    high += pad;
  }
  const yPct = (value: number) =>
    PLOT_TOP + (1 - (value - low) / (high - low)) * (PLOT_BOTTOM - PLOT_TOP);

  const times = plotted.map((entry) => entry.time);
  const tMin = Math.min(...times);
  const tMax = Math.max(...times);
  const xPct = (time: number) =>
    tMin === tMax
      ? (PLOT_LEFT + PLOT_RIGHT) / 2
      : PLOT_LEFT + ((time - tMin) / (tMax - tMin)) * (PLOT_RIGHT - PLOT_LEFT);

  const orderedSpans = [...marker.spans].sort(
    (a, b) => Number(b.end === null) - Number(a.end === null),
  );
  const shownSpans = orderedSpans.slice(0, MAX_BARS);
  const hiddenSpans = orderedSpans.length - shownSpans.length;

  function spanBar(span: Span, index: number) {
    const start = dateMs(span.start);
    if (start === null) return null;
    const end = span.end === null ? null : dateMs(span.end);
    const clamp = (x: number) => Math.min(PLOT_RIGHT, Math.max(PLOT_LEFT, x));
    const spanX = (time: number) => {
      if (tMin === tMax) return time <= tMin ? PLOT_LEFT : PLOT_RIGHT;
      return clamp(xPct(time));
    };
    const x1 = spanX(start);
    const x2 = end === null ? PLOT_RIGHT : spanX(end);
    if (end !== null && (end < tMin || start > tMax)) return null;
    if (start > tMax) return null;
    const width = Math.max(x2 - x1, 0.5);
    return (
      <rect
        key={span.id}
        data-span={span.id}
        x={`${x1}%`}
        y={`${SPAN_TOP + index * SPAN_ROW}%`}
        width={`${width}%`}
        height={`${SPAN_BAR_HEIGHT}%`}
        className="fill-slate-700 dark:fill-slate-200"
      >
        <title>{spanLabel(span)}</title>
      </rect>
    );
  }

  return (
    <div className="space-y-3">
      <figure aria-labelledby={summaryId} className="space-y-2">
        <figcaption id={summaryId} className="font-medium">
          {summary}
        </figcaption>
        <svg
          role="img"
          aria-labelledby={summaryId}
          className="block h-[200px] w-full text-slate-500 min-[400px]:h-[240px] dark:text-slate-400"
        >
          <defs>
            {bands.map(({ kind }) => (
              <pattern
                key={kind}
                id={`${baseId}-band-${kind}`}
                width="8"
                height="8"
                patternUnits="userSpaceOnUse"
              >
                {kind === "laboratory" && (
                  <path d="M0 8 L8 0" stroke="currentColor" strokeWidth="1" />
                )}
                {kind === "optimal" && (
                  <circle cx="2" cy="2" r="1" fill="currentColor" />
                )}
                {kind === "safety" && (
                  <path d="M0 0 L8 8 M8 0 L0 8" stroke="currentColor" strokeWidth="1" />
                )}
              </pattern>
            ))}
          </defs>
          <line
            x1={`${PLOT_LEFT}%`}
            y1={`${PLOT_TOP}%`}
            x2={`${PLOT_LEFT}%`}
            y2={`${PLOT_BOTTOM}%`}
            stroke="currentColor"
            strokeWidth="1"
            opacity="0.4"
          />
          <line
            x1={`${PLOT_LEFT}%`}
            y1={`${PLOT_BOTTOM}%`}
            x2={`${PLOT_RIGHT}%`}
            y2={`${PLOT_BOTTOM}%`}
            stroke="currentColor"
            strokeWidth="1"
            opacity="0.4"
          />
          {bands.map(({ kind, range }) => {
            const lo = numberOrNull(range.low);
            const hi = numberOrNull(range.high);
            if (lo === null && hi === null) return null;
            const top = yPct(hi ?? high);
            const bottom = yPct(lo ?? low);
            return (
              <rect
                key={kind}
                data-band={kind}
                x={`${PLOT_LEFT}%`}
                y={`${top}%`}
                width={`${PLOT_RIGHT - PLOT_LEFT}%`}
                height={`${Math.max(bottom - top, 0)}%`}
                fill={`url(#${baseId}-band-${kind})`}
                opacity="0.7"
              />
            );
          })}
          {shownSpans.map(spanBar)}
          {plotted.slice(1).map((current, index) => {
            const previous = plotted[index];
            const change = current.point.change;
            if (change?.laboratory || change?.method) return null;
            return (
              <line
                key={`${previous.point.result.id}-${current.point.result.id}`}
                data-line=""
                x1={`${xPct(previous.time)}%`}
                y1={`${yPct(previous.value)}%`}
                x2={`${xPct(current.time)}%`}
                y2={`${yPct(current.value)}%`}
                strokeWidth="2"
                className="stroke-slate-700 dark:stroke-slate-200"
              />
            );
          })}
          {plotted.map(({ point, value, time }) => {
            const x = xPct(time);
            const y = yPct(value);
            return (
              <g key={point.result.id}>
                <circle
                  data-point={point.result.id}
                  cx={`${x}%`}
                  cy={`${y}%`}
                  r="4"
                  className="fill-slate-900 dark:fill-slate-100"
                />
                {plotted.length <= MAX_LABELS && (
                  <text
                    data-point-label={point.result.id}
                    x={`${x}%`}
                    y={`${y}%`}
                    dy="-8"
                    textAnchor={x > 85 ? "end" : x < 15 ? "start" : "middle"}
                    className="fill-current text-[10px]"
                  >
                    {point.result.value}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
        <p>{t.axisNote}</p>
        {marker.points.length === 1 && <p>{t.oneResult}</p>}
        {bands.length > 0 && (
          <ul className="space-y-1 text-sm">
            {bands.map(({ kind, range }) => {
              const bounds = rangeBounds(range);
              return (
                <li key={kind} data-band-label={kind}>
                  {rangeLabel(kind, t)}
                  {bounds === "" ? "" : `: ${bounds}`} — {lab.sourceLabel}{" "}
                  {sourceLink(range.source)}
                </li>
              );
            })}
          </ul>
        )}
        {shownSpans.length > 0 && (
          <ul className="space-y-0.5 text-sm">
            {shownSpans.map((span) => (
              <li key={span.id} data-span-label={span.id}>
                {spanLabel(span)}
              </li>
            ))}
          </ul>
        )}
        {hiddenSpans > 0 && <p>{t.moreSpans.replace("{n}", String(hiddenSpans))}</p>}
      </figure>
      <button
        type="button"
        aria-expanded={showTable}
        aria-controls={tableId}
        onClick={() => setShowTable((open) => !open)}
        className="inline-flex min-h-11 items-center rounded-lg border px-4 py-2 text-sm font-semibold"
      >
        {t.showTable}
      </button>
      <div id={tableId} hidden={!showTable} className="mt-2">
        <MarkerTable marker={marker} locale={locale} />
      </div>
    </div>
  );
}
