// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { LabReportList } from "@/components/LabReportList";
import { labStrings } from "@/lib/i18n";

const t = labStrings.en;

// Placeholder values only: the laboratory names and dates are not real.
const summary = (id: number, over: Record<string, unknown> = {}) => ({
  id,
  collected_at: "2026-01-02T03:04:05Z",
  laboratory: "Lab X",
  origin: "manual",
  result_count: 3,
  ...over,
});

type Reply = { status: number; body: unknown };
let replies: Reply[];
let urls: string[];

beforeEach(() => {
  urls = [];
  replies = [
    {
      status: 200,
      body: { count: 2, next: null, previous: null, results: [summary(9), summary(8, { origin: "import", laboratory: null, collected_at: null, result_count: 12 })] },
    },
  ];
  global.fetch = jest.fn(async (url: unknown) => {
    urls.push(String(url));
    const r = replies.length > 1 ? (replies.shift() as Reply) : replies[0];
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

test("reports are listed with links to each report and to import, entry and completeness", async () => {
  // scenario: biomarkers-and-labs::owner-lists-own-lab-reports-newest-first
  render(<LabReportList />);
  const open = await screen.findByRole("link", { name: "Open report 9" });
  expect(open).toHaveAttribute("href", "/labs/reports/9");
  expect(screen.getByRole("link", { name: "Open report 8" })).toHaveAttribute("href", "/labs/reports/8");
  expect(screen.getByText("2026-01-02")).toBeInTheDocument();
  expect(screen.getByText("Lab X")).toBeInTheDocument();
  expect(screen.getByText(t.listNoDate)).toBeInTheDocument();
  expect(screen.getByText(t.listNoLab)).toBeInTheDocument();
  expect(screen.getByText(/imported · 12 results/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.importLink })).toHaveAttribute("href", "/labs/import");
  expect(screen.getByRole("link", { name: t.newLink })).toHaveAttribute("href", "/labs/new");
  expect(screen.getByRole("link", { name: t.complLink })).toHaveAttribute("href", "/labs/completeness");
  expect(urls[0]).toContain("/api/labs/reports/?page=1");
});

test("the next page is fetched and the previous page can be reached again", async () => {
  // scenario: biomarkers-and-labs::lab-report-list-is-paged
  replies = [
    { status: 200, body: { count: 21, next: "http://x/?page=2", previous: null, results: [summary(30)] } },
    { status: 200, body: { count: 21, next: null, previous: "http://x/", results: [summary(1)] } },
    { status: 200, body: { count: 21, next: "http://x/?page=2", previous: null, results: [summary(30)] } },
  ];
  render(<LabReportList />);
  await screen.findByRole("link", { name: "Open report 30" });
  expect(screen.queryByRole("button", { name: t.listPrevious })).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: t.listNext }));
  await screen.findByRole("link", { name: "Open report 1" });
  expect(urls[1]).toContain("page=2");
  expect(screen.queryByRole("button", { name: t.listNext })).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: t.listPrevious }));
  await screen.findByRole("link", { name: "Open report 30" });
  expect(urls[2]).toContain("page=1");
});

test("no report says so in plain words and still offers import and manual entry", async () => {
  // scenario: biomarkers-and-labs::empty-lab-report-list-in-plain-words
  replies = [{ status: 200, body: { count: 0, next: null, previous: null, results: [] } }];
  const { container } = render(<LabReportList />);
  expect(await screen.findByText(t.listEmpty)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.importLink })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.newLink })).toBeInTheDocument();
  expect((await axe.run(container)).violations).toEqual([]);
});

test("a signed-out visitor is asked to sign in", async () => {
  // scenario: biomarkers-and-labs::anonymous-cannot-list-lab-reports
  replies = [{ status: 401, body: { detail: "no" } }];
  render(<LabReportList />);
  expect(await screen.findByText(new RegExp(t.listSignIn))).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
  expect(screen.queryByRole("list")).toBeNull();
});

test("an error is said in words and Try again loads the list", async () => {
  replies = [
    { status: 500, body: {} },
    { status: 200, body: { count: 1, next: null, previous: null, results: [summary(5)] } },
  ];
  render(<LabReportList />);
  expect(await screen.findByText(t.listError)).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: t.listRetry }));
  expect(await screen.findByRole("link", { name: "Open report 5" })).toBeInTheDocument();
});
