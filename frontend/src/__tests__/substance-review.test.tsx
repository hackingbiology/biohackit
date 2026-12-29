// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SubstanceReview } from "@/components/SubstanceReview";
import { reviewStrings } from "@/lib/i18n";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
let sent: { method: string; path: string; body: unknown }[] = [];

beforeEach(() => {
  replies = {};
  sent = [];
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    const r = replies[`${method} ${path}`] ?? { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const t = reviewStrings.en;
const QUEUE = "GET /api/substances/review-queue/";
const SYNONYMS = "GET /api/substances/synonyms/";
const CATALOG = "GET /api/substances/";
const posts = () => sent.filter((s) => s.method === "POST");

// Placeholder values: none of these names, sources or ids is real.
const catalog = [1, 2, 3].map((id) => ({
  id,
  name: `Placeholder ${id}`,
  substance_class: "",
  class_source: "",
  class_fetched_on: null,
  codes: [],
}));
const item = (id: number, extra: Record<string, unknown> = {}) => ({
  id,
  submitted_name: `Unknown name ${id}`,
  language: "it",
  reason: "no_match",
  candidate_substance_ids: [2],
  status: "open",
  created_at: "2026-12-22T10:00:00Z",
  resolved_by: null,
  resolved_substance: null,
  ...extra,
});
const synonym = (id: number, extra: Record<string, unknown> = {}) => ({
  id,
  substance: 3,
  name: `Synonym ${id}`,
  language: "fr",
  source: `Source ${id}`,
  reviewer: null,
  reviewed_at: null,
  accepted_by: "",
  accepted_on: null,
  accepted_sources: [],
  ...extra,
});

function showPage(items: unknown[], synonyms: unknown[]) {
  replies[CATALOG] = { status: 200, body: catalog };
  replies[QUEUE] = { status: 200, body: items };
  replies[SYNONYMS] = { status: 200, body: synonyms };
  return render(<SubstanceReview />);
}

// scenario: interventions-and-catalog::a-staff-reviewer-resolves-or-rejects-a-queued-name
test("resolve sends the chosen substance only after an explicit choice; nothing is preselected", async () => {
  const user = userEvent.setup();
  showPage([item(7)], []);
  const row = (await screen.findByText("Unknown name 7")).closest("li") as HTMLElement;
  expect(within(row).getByText(/Suggested substances \(not chosen\):/)).toHaveTextContent("Placeholder 2");
  const select = within(row).getByLabelText(t.chooseLabel);
  expect(select).toHaveValue("");
  expect(within(row).queryByText(new RegExp(t.resolvedTo))).toBeNull();
  const optionNames = within(select).getAllByRole("option").map((o) => o.textContent);
  expect(optionNames).toEqual([t.choosePrompt, "Placeholder 2", "Placeholder 1", "Placeholder 3"]);

  await user.click(within(row).getByRole("button", { name: t.resolveButton }));
  expect(posts()).toEqual([]);
  expect(select).toHaveAttribute("aria-invalid", "true");
  expect(select).toHaveAccessibleDescription(t.needChoice);
  expect(within(row).getByRole("status")).toHaveFocus();
  expect(within(row).getByRole("status")).toHaveTextContent(t.needChoice);

  replies["POST /api/substances/review-queue/7/resolve/"] = {
    status: 200,
    body: item(7, { status: "resolved", resolved_substance: 1 }),
  };
  await user.selectOptions(select, "Placeholder 1");
  await user.click(within(row).getByRole("button", { name: t.resolveButton }));
  expect(posts()).toEqual([{ method: "POST", path: "/api/substances/review-queue/7/resolve/", body: { substance: 1 } }]);
  const live = await within(row).findByText(`${t.resolvedTo} Placeholder 1`);
  expect(live).toHaveAttribute("role", "status");
  expect(live).toHaveFocus();
  expect(within(row).queryByRole("button", { name: t.resolveButton })).toBeNull();
});

// scenario: interventions-and-catalog::a-staff-reviewer-resolves-or-rejects-a-queued-name
test("reject asks for a confirmation, then sends no body", async () => {
  const user = userEvent.setup();
  showPage([item(8, { candidate_substance_ids: [] })], []);
  const row = (await screen.findByText("Unknown name 8")).closest("li") as HTMLElement;
  expect(within(row).getByText(new RegExp(t.candidatesNone))).toBeInTheDocument();
  await user.click(within(row).getByRole("button", { name: t.rejectButton }));
  expect(posts()).toEqual([]);
  expect(within(row).getByText(t.rejectAsk)).toBeInTheDocument();
  expect(within(row).getByRole("button", { name: t.rejectConfirm })).toHaveFocus();

  await user.click(within(row).getByRole("button", { name: t.rejectCancel }));
  expect(posts()).toEqual([]);
  expect(within(row).queryByText(t.rejectAsk)).toBeNull();
  expect(within(row).getByRole("button", { name: t.rejectButton })).toHaveFocus();

  replies["POST /api/substances/review-queue/8/reject/"] = { status: 200, body: item(8, { status: "rejected" }) };
  await user.click(within(row).getByRole("button", { name: t.rejectButton }));
  await user.click(within(row).getByRole("button", { name: t.rejectConfirm }));
  expect(await within(row).findByText(t.rejected)).toHaveFocus();
  expect(posts()).toEqual([{ method: "POST", path: "/api/substances/review-queue/8/reject/", body: null }]);
});

// scenario: interventions-and-catalog::a-staff-reviewer-approves-an-unreviewed-synonym
test("only unreviewed synonyms are listed with language, source and substance name; approve updates the row from the answer", async () => {
  const user = userEvent.setup();
  showPage([], [synonym(4), synonym(5, { reviewer: 9, reviewed_at: "2026-12-01T10:00:00Z" })]);
  const row = (await screen.findByText("Synonym 4")).closest("li") as HTMLElement;
  expect(screen.queryByText("Synonym 5")).toBeNull();
  expect(within(row).getByText(/Language: fr/)).toBeInTheDocument();
  expect(within(row).getByText(/Source: Source 4/)).toBeInTheDocument();
  expect(within(row).getByText(/For substance: Placeholder 3/)).toBeInTheDocument();
  expect(screen.getByText(t.queueEmpty)).toBeInTheDocument();

  replies["POST /api/substances/synonyms/4/approve/"] = { status: 200, body: synonym(4, { reviewer: 9 }) };
  await user.click(within(row).getByRole("button", { name: t.approveButton }));
  expect(await within(row).findByText(t.approved)).toHaveFocus();
  expect(posts()).toEqual([{ method: "POST", path: "/api/substances/synonyms/4/approve/", body: null }]);
  expect(within(row).queryByRole("button", { name: t.approveButton })).toBeNull();
  expect(screen.getByText("Synonym 4")).toBeInTheDocument();
});

test("a synonym accepted by rule does not wait, and a long list is shown in parts", async () => {
  const user = userEvent.setup();
  const rows = Array.from({ length: 51 }, (_, i) => synonym(100 + i));
  showPage([], [synonym(5, { accepted_by: "rule", accepted_on: "2026-12-29", accepted_sources: ["x"] }), ...rows]);
  expect(await screen.findByText("Synonym 100")).toBeInTheDocument();
  expect(screen.queryByText("Synonym 5")).toBeNull();
  expect(screen.queryByText("Synonym 150")).toBeNull();
  expect(screen.getByText(`${t.synonymShown} 50 / 51`)).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: t.synonymMore }));
  expect(screen.getByText("Synonym 150")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: t.synonymMore })).toBeNull();
  // the button is gone: the focus is on the first new row, not lost
  expect(document.activeElement).toBe(screen.getByText("Synonym 150").closest("li"));
});

// scenario: interventions-and-catalog::the-review-pages-refuse-and-fail-in-plain-language
test("a 403 on the lists shows the reviewers-only sentence and no list", async () => {
  replies[CATALOG] = { status: 200, body: catalog };
  replies[QUEUE] = { status: 403, body: { detail: "Forbidden." } };
  replies[SYNONYMS] = { status: 403, body: { detail: "Forbidden." } };
  render(<SubstanceReview />);
  expect(await screen.findByText(t.forbidden)).toHaveAttribute("role", "alert");
  expect(screen.queryByText(t.queueHeading)).toBeNull();
  expect(screen.queryByText(t.synonymHeading)).toBeNull();
  expect(screen.queryByText("Forbidden.")).toBeNull();
});

// scenario: interventions-and-catalog::the-review-pages-refuse-and-fail-in-plain-language
test("401 links to sign-in, a failed fetch says so, and an empty queue and synonym list say so in words", async () => {
  replies[CATALOG] = { status: 200, body: catalog };
  replies[QUEUE] = { status: 401, body: {} };
  replies[SYNONYMS] = { status: 401, body: {} };
  const first = render(<SubstanceReview />);
  expect(await screen.findByText(new RegExp(t.signIn))).toBeInTheDocument();
  expect(screen.getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
  first.unmount();

  replies[QUEUE] = { status: 500, body: {} };
  replies[SYNONYMS] = { status: 200, body: [] };
  const second = render(<SubstanceReview />);
  expect(await screen.findByText(t.genericError)).toBeInTheDocument();
  second.unmount();

  replies[QUEUE] = { status: 200, body: [] };
  replies[SYNONYMS] = { status: 200, body: [] };
  replies[CATALOG] = { status: 500, body: {} };
  const third = render(<SubstanceReview />);
  expect(await screen.findByText(t.genericError)).toBeInTheDocument();
  expect(screen.queryByText(t.queueEmpty)).toBeNull();
  third.unmount();

  showPage([], []);
  expect(await screen.findByText(t.queueEmpty)).toBeInTheDocument();
  expect(screen.getByText(t.synonymEmpty)).toBeInTheDocument();
});

// scenario: interventions-and-catalog::the-review-pages-refuse-and-fail-in-plain-language
test("400 is shown as given; 404, 429 and a failed call get fixed sentences and change nothing", async () => {
  const user = userEvent.setup();
  showPage([item(7)], [synonym(4)]);
  const row = (await screen.findByText("Unknown name 7")).closest("li") as HTMLElement;
  const resolve = "POST /api/substances/review-queue/7/resolve/";
  await user.selectOptions(within(row).getByLabelText(t.chooseLabel), "Placeholder 2");

  replies[resolve] = { status: 400, body: { detail: "This item is already closed." } };
  await user.click(within(row).getByRole("button", { name: t.resolveButton }));
  expect(await within(row).findByText("This item is already closed.")).toBeInTheDocument();

  replies[resolve] = { status: 404, body: {} };
  await user.click(within(row).getByRole("button", { name: t.resolveButton }));
  expect(await within(row).findByText(t.notFound)).toBeInTheDocument();

  replies[resolve] = { status: 429, body: {} };
  await user.click(within(row).getByRole("button", { name: t.resolveButton }));
  expect(await within(row).findByText(t.tooMany)).toBeInTheDocument();

  replies[resolve] = { status: 500, body: {} };
  await user.click(within(row).getByRole("button", { name: t.resolveButton }));
  expect(await within(row).findByText(t.failed)).toBeInTheDocument();
  expect(within(row).getByRole("button", { name: t.resolveButton })).toBeInTheDocument();

  const synRow = screen.getByText("Synonym 4").closest("li") as HTMLElement;
  replies["POST /api/substances/synonyms/4/approve/"] = { status: 401, body: {} };
  await user.click(within(synRow).getByRole("button", { name: t.approveButton }));
  expect(await within(synRow).findByText(t.signIn)).toBeInTheDocument();
  expect(within(synRow).getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
});

// scenario: interventions-and-catalog::a-staff-reviewer-resolves-or-rejects-a-queued-name
test("the reason code is shown as a sentence, an unknown code gets a generic one, and names carry their language", async () => {
  showPage(
    [item(7, { reason: "several_substances" }), item(8, { reason: "something_new", language: "" })],
    [synonym(4)],
  );
  expect(await screen.findByText(new RegExp(t.reasonNames.several_substances))).toBeInTheDocument();
  expect(screen.getByText(new RegExp(t.reasonUnknown))).toBeInTheDocument();
  expect(screen.queryByText(/several_substances|something_new/)).toBeNull();
  expect(screen.getByText("Unknown name 7")).toHaveAttribute("lang", "it");
  expect(screen.getByText("Unknown name 8")).not.toHaveAttribute("lang");
  expect(screen.getByText("Synonym 4")).toHaveAttribute("lang", "fr");
});

test("free-text language is not put in lang, a well-formed tag still is", async () => {
  showPage(
    [item(7, { language: "Italian words" }), item(8, { language: "it" })],
    [synonym(4, { language: "Italian words" }), synonym(5, { language: "it" })],
  );
  expect(await screen.findByText("Unknown name 7")).not.toHaveAttribute("lang");
  expect(screen.getByText("Unknown name 8")).toHaveAttribute("lang", "it");
  expect(screen.getByText("Synonym 4")).not.toHaveAttribute("lang");
  expect(screen.getByText("Synonym 5")).toHaveAttribute("lang", "it");
});
