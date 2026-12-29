// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { expect, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { readFileSync } from "fs";
import { join } from "path";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { MarkerChart } from "@/components/dashboard/MarkerChart";
import { labStrings, markerStrings } from "@/lib/i18n";
import type { Marker, Ranges } from "@/lib/dashboard";

const fixture = JSON.parse(
  readFileSync(join(__dirname, "../../../backend/tests/fixtures/m09/marker.json"), "utf8"),
) as Marker;

function fivePointMarker(): Marker {
  const marker = JSON.parse(JSON.stringify(fixture)) as Marker;
  const last = marker.points[marker.points.length - 1];
  marker.points.push({
    ...last,
    result: {
      ...last.result,
      id: 5,
      report: 5,
      date: "2027-01-15",
      value: "42",
      reported_value: "42",
    },
    active: ["s2"],
    change: { laboratory: false, method: false },
  });
  return marker;
}

test("the table says what the chart says", async () => {
  // scenario: dashboards-and-doctor-view::the-table-says-what-the-chart-says
  const marker = fivePointMarker();
  const { container } = render(<MarkerChart marker={marker} locale="en" />);
  const summary =
    "5 results, from 1 Feb 2026 to 15 Jan 2027. Latest: 42 unit on 15 Jan 2027.";
  expect(screen.getByRole("figure", { name: summary })).toBeInTheDocument();
  expect(screen.getByText(summary)).toBeInTheDocument();
  expect(screen.getByText(markerStrings.en.axisNote)).toBeInTheDocument();
  expect(container.querySelectorAll("[data-point]")).toHaveLength(5);
  expect(container.querySelectorAll("[data-span]")).toHaveLength(2);

  await userEvent.click(screen.getByRole("button", { name: markerStrings.en.showTable }));
  const table = screen.getByRole("table");
  const rows = within(table).getAllByRole("row");
  expect(rows).toHaveLength(6);
  expect(within(table).getByRole("columnheader", { name: markerStrings.en.colDate })).toBeInTheDocument();
  expect(within(table).getByRole("columnheader", { name: markerStrings.en.colActive })).toBeInTheDocument();

  const third = rows[3];
  expect(within(third).getByText("20 Sept 2026")).toBeInTheDocument();
  expect(within(third).getByText("38")).toBeInTheDocument();
  expect(within(third).getByText("unit")).toBeInTheDocument();
  expect(within(third).getByText("Laboratory X")).toBeInTheDocument();
  expect(within(third).getByText(labStrings.en.notGiven)).toBeInTheDocument();
  expect(within(third).getByText(labStrings.en.stateUserConfirmed)).toBeInTheDocument();
  expect(within(third).getByText("Substance A 1 unit, v1")).toBeInTheDocument();

  const fourth = rows[4];
  expect(within(fourth).getByText("3 Dec 2026")).toBeInTheDocument();
  expect(within(fourth).getByText("41")).toBeInTheDocument();
  expect(within(fourth).getByText("Substance A 2 unit, v2")).toBeInTheDocument();

  const fifth = rows[5];
  expect(within(fifth).getByText("15 Jan 2027")).toBeInTheDocument();
  expect(within(fifth).getByText("42")).toBeInTheDocument();
  expect(within(fifth).getByText("Substance A 2 unit, v2")).toBeInTheDocument();

  expect(within(rows[1]).getByText("—")).toBeInTheDocument();
  expect(within(rows[2]).getByText("—")).toBeInTheDocument();
});

test("the three ranges stay three bands", async () => {
  // scenario: dashboards-and-doctor-view::the-three-ranges-stay-three-bands
  const marker = fivePointMarker();
  const ranges: Ranges = {
    laboratory: {
      status: "inside",
      low: "10",
      high: "50",
      unit: "unit",
      source: {
        name: "Invented Lab Source",
        version: "1",
        url: "https://example.org/lab",
        retrieved_at: "2026-01-01",
      },
    },
    optimal: {
      status: "above",
      low: "15",
      high: "35",
      unit: "unit",
      source: {
        name: "Invented Optimal Source",
        version: "1",
        url: "https://example.org/optimal",
        retrieved_at: "2026-01-01",
      },
    },
    safety: { status: "none", reason: "no_range" },
  };
  marker.points[marker.points.length - 1] = {
    ...marker.points[marker.points.length - 1],
    ranges,
  };
  const { container } = render(<MarkerChart marker={marker} locale="en" />);

  const bands = Array.from(container.querySelectorAll("[data-band]")).map((band) =>
    band.getAttribute("data-band"),
  );
  expect(bands).toEqual(["laboratory", "optimal"]);
  expect(container.querySelector('[data-band="safety"]')).toBeNull();
  expect(container.querySelector('[data-band-label="laboratory"]')).toHaveTextContent(
    "Laboratory range: 10–50 unit",
  );
  expect(container.querySelector('[data-band-label="laboratory"]')).toHaveTextContent(
    "Invented Lab Source 1",
  );
  expect(container.querySelector('[data-band-label="optimal"]')).toHaveTextContent(
    "Optimal range: 15–35 unit",
  );
  expect(container.querySelector('[data-band-label="optimal"]')).toHaveTextContent(
    "Invented Optimal Source 1",
  );
  expect(screen.getByRole("link", { name: "Invented Lab Source 1" })).toHaveAttribute(
    "href",
    "https://example.org/lab",
  );
  expect(screen.getByRole("link", { name: "Invented Optimal Source 1" })).toHaveAttribute(
    "href",
    "https://example.org/optimal",
  );

  await userEvent.click(screen.getByRole("button", { name: markerStrings.en.showTable }));
  const table = screen.getByRole("table");
  expect(within(table).getByRole("columnheader", { name: markerStrings.en.colLabRange })).toBeInTheDocument();
  expect(within(table).getByRole("columnheader", { name: markerStrings.en.colOptimalRange })).toBeInTheDocument();
  expect(within(table).getByRole("columnheader", { name: markerStrings.en.colSafety })).toBeInTheDocument();
  const rows = within(table).getAllByRole("row");
  const latestRow = rows[rows.length - 1];
  const cells = within(latestRow).getAllByRole("cell");
  expect(cells[7]).toHaveTextContent("● inside");
  expect(cells[8]).toHaveTextContent("▲ above");
  expect(cells[9]).toHaveTextContent("none stored");
});

test("accessible alternative", async () => {
  // scenario: dashboards-and-doctor-view::accessible-alternative
  const marker = fivePointMarker();
  const { container } = render(<MarkerChart marker={marker} locale="en" />);
  const button = screen.getByRole("button", { name: markerStrings.en.showTable });
  expect(button).toHaveAttribute("aria-expanded", "false");
  await userEvent.click(button);
  expect(button).toHaveAttribute("aria-expanded", "true");

  const table = screen.getByRole("table");
  const rows = within(table).getAllByRole("row").slice(1);
  expect(rows).toHaveLength(5);
  expect(rows[0]).toHaveTextContent("—");
  expect(rows[1]).toHaveTextContent("—");
  expect(rows[2]).toHaveTextContent("Substance A 1 unit, v1");
  expect(rows[3]).toHaveTextContent("Substance A 2 unit, v2");
  expect(rows[4]).toHaveTextContent("Substance A 2 unit, v2");
  expect((await axe.run(container)).violations).toEqual([]);
});

test("no results renders no chart and one result says what is missing", () => {
  const empty = { ...fixture, points: [] };
  const first = render(<MarkerChart marker={empty} locale="en" />);
  expect(first.container).toBeEmptyDOMElement();
  first.unmount();

  const marker = fivePointMarker();
  marker.points = [marker.points[0]];
  marker.spans = [];
  render(<MarkerChart marker={marker} locale="en" />);
  expect(
    screen.getByText("1 result, from 1 Feb 2026 to 1 Feb 2026. Latest: 30 unit on 1 Feb 2026."),
  ).toBeInTheDocument();
  expect(screen.getByText(markerStrings.en.oneResult)).toBeInTheDocument();
});

test("a change of laboratory breaks the line between results", () => {
  const marker = fivePointMarker();
  const { container } = render(<MarkerChart marker={marker} locale="en" />);
  expect(container.querySelectorAll("[data-line]")).toHaveLength(3);
});

test("more than six spans shows active ones first and counts the others", () => {
  const marker = fivePointMarker();
  const [firstSpan] = marker.spans;
  const extra = Array.from({ length: 6 }, (_, i) => ({
    ...firstSpan,
    id: `extra-${i}`,
    name: `Substance ${i}`,
    end: i === 0 ? "2026-01-01" : null,
  }));
  marker.spans = [...marker.spans, ...extra];
  const { container } = render(<MarkerChart marker={marker} locale="en" />);
  expect(container.querySelectorAll("[data-span]")).toHaveLength(6);
  expect(container.querySelector('[data-span="s2"]')).not.toBeNull();
  expect(container.querySelector('[data-span="s1"]')).toBeNull();
  expect(container.querySelector('[data-span="extra-0"]')).toBeNull();
  expect(screen.getByText("2 more in the table")).toBeInTheDocument();
});

test("more than sixty points have no labels on them", () => {
  const marker = fivePointMarker();
  const base = marker.points[0];
  marker.points = Array.from({ length: 61 }, (_, index) => ({
    ...base,
    result: {
      ...base.result,
      id: index + 1,
      date: `2026-${String((index % 12) + 1).padStart(2, "0")}-01`,
      value: String(30 + index),
    },
    change: index === 0 ? null : { laboratory: false, method: false },
    active: [],
  }));
  const { container } = render(<MarkerChart marker={marker} locale="en" />);
  expect(container.querySelectorAll("[data-point]")).toHaveLength(61);
  expect(container.querySelectorAll("[data-point-label]")).toHaveLength(0);
});
