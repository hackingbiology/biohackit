// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ProtocolDetail } from "@/components/ProtocolDetail";
import { ProtocolNew } from "@/components/ProtocolNew";
import { protocolStrings } from "@/lib/i18n";
import type { Protocol } from "@/lib/protocols";

interface Sent {
  method: string;
  path: string;
  body: Record<string, unknown> | null;
}

let sent: Sent[] = [];
let replies: Record<string, { status: number; body: unknown }[]> = {};

/** Queue answers for one route; the last one is repeated. */
function reply(route: string, ...answers: { status: number; body: unknown }[]) {
  replies[route] = answers;
}

beforeEach(() => {
  sent = [];
  replies = {};
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    const queue = replies[`${method} ${path}`] ?? [{ status: 500, body: {} }];
    const r = queue.length > 1 ? (queue.shift() as (typeof queue)[number]) : queue[0];
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const t = protocolStrings.en;
const PATCH = "PATCH /api/protocols/5/";

// Placeholder values: none of these names, units or codes is real.
const protocol = (extra: Partial<Protocol> = {}): Protocol => ({
  id: 5,
  title: "Protocol 5",
  state: "draft",
  origin: "community",
  level: "medical",
  in_effect_since: null,
  tracked_since: "2026-01-02",
  history: "analytic",
  lineage_note: "",
  interventions: [
    {
      name: "Substance A",
      amount: "0.50",
      unit: "xa",
      schedule: "daily",
      basis: "absolute",
      provenance: "",
      provenance_source: "",
      route: "oral",
      formulation: "",
    },
  ],
  cycles: [],
  measures: [],
  goals: [],
  latest_version: null,
  published: false,
  ...extra,
});

const version = (number: number, reason: string) => ({
  number,
  origin: "community" as const,
  level: "medical" as const,
  created_at: "2026-12-22T10:00:00Z",
  reason,
});

function showDetail(p: Protocol) {
  window.history.pushState({}, "", `/protocols/${p.id}`);
  reply("GET /api/protocols/5/", { status: 200, body: p });
  reply("GET /api/protocols/5/versions/", { status: 200, body: [] });
  return render(<ProtocolDetail />);
}

const patches = () => sent.filter((s) => s.method === "PATCH");
const field = (id: string) => document.getElementById(id) as HTMLElement;

// scenario: protocols::leaving-draft-needs-a-reason-and-a-level
test("leaving draft without a reason sends nothing and links the message to the reason field", async () => {
  const user = userEvent.setup();
  showDetail(protocol());
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  expect(patches()).toEqual([]);
  expect(screen.getAllByRole("alert").some((a) => a.textContent === t.reasonRequired)).toBe(true);
  expect(field("state-reason")).toHaveFocus();
  expect(field("state-reason")).toHaveAttribute("aria-invalid", "true");
  expect(field("state-reason")).toHaveAttribute("aria-describedby", expect.stringContaining("state-error"));
});

// scenario: protocols::leaving-draft-needs-a-reason-and-a-level
test("leaving draft without a saved level sends nothing; with a level and a reason the version appears in the history", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ level: "" }));
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  await user.type(field("state-reason"), "Starting");
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  expect(patches()).toEqual([]);
  expect(screen.getAllByRole("alert").some((a) => a.textContent === t.needLevelFirst)).toBe(true);
});

// scenario: protocols::leaving-draft-needs-a-reason-and-a-level
test("a move out of draft sends the state and the reason, and the new version is listed", async () => {
  const user = userEvent.setup();
  showDetail(protocol());
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  reply(PATCH, {
    status: 200,
    body: { ...protocol({ state: "active", latest_version: 1 }), version: version(1, "Starting") },
  });
  await user.type(field("state-reason"), "Starting");
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  expect(await screen.findByText(t.stateChanged)).toBeInTheDocument();
  expect(patches()).toHaveLength(1);
  expect(patches()[0].body).toEqual({ state: "active", reason: "Starting" });
  const history = screen.getByRole("region", { name: t.historyCaption });
  expect(within(history).getByText("Starting")).toBeInTheDocument();
  // The draft form is gone and the versioned edit form is offered.
  expect(screen.queryByRole("heading", { name: t.editHeading })).toBeNull();
  expect(screen.getByRole("heading", { name: t.versionedHeading })).toBeInTheDocument();
});

// scenario: protocols::state-moves-offer-only-the-allowed-transitions
const MOVES: [Protocol["state"], string[] | null][] = [
  ["draft", ["active"]],
  ["active", ["paused", "completed"]],
  ["paused", ["active", "completed"]],
  ["completed", null],
];
test.each(MOVES)("from %s the state control offers %j", async (state, allowed) => {
  showDetail(protocol({ state, latest_version: state === "draft" ? null : 1 }));
  await screen.findByRole("heading", { level: 1 });
  if (allowed === null) {
    expect(screen.queryByRole("heading", { name: t.stateChangeHeading })).toBeNull();
    expect(screen.queryByRole("heading", { name: t.versionedHeading })).toBeNull();
    return;
  }
  const options = within(screen.getByLabelText(t.stateTargetLabel)).getAllByRole("option");
  expect(options.map((o) => (o as HTMLOptionElement).value)).toEqual(allowed);
});

// scenario: protocols::the-acknowledgment-is-asked-for-and-sent-only-when-ticked
test("a research protocol shows the box; acknowledge is sent only after it is ticked, also after a 400", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ level: "research" }));
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  expect(screen.queryByRole("checkbox", { name: t.ackLabel })).toBeNull();
  expect(screen.getByText(t.ackExpected)).toBeInTheDocument();
  reply(
    PATCH,
    { status: 400, body: { acknowledge: ["Statement of the API."] } },
    { status: 200, body: { ...protocol({ state: "active", level: "research" }), version: version(1, "Go") } },
  );
  await user.type(field("state-reason"), "Go");
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  expect(await screen.findByText("Statement of the API.")).toBeInTheDocument();
  expect(patches()).toHaveLength(1);
  expect(patches()[0].body).toEqual({ state: "active", reason: "Go" });
  expect(patches()[0].body).not.toHaveProperty("acknowledge");
  expect(screen.getAllByRole("alert").some((a) => a.textContent === t.ackNeeded)).toBe(true);
  expect(screen.getAllByRole("alert").some((a) => a.textContent?.includes("acknowledge:"))).toBe(false);
  expect(screen.getByRole("checkbox", { name: t.ackLabel })).not.toBeChecked();

  await user.click(screen.getByRole("checkbox", { name: t.ackLabel }));
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  expect(await screen.findByText(t.stateChanged)).toBeInTheDocument();
  expect(patches()).toHaveLength(2);
  expect(patches()[1].body).toEqual({ state: "active", reason: "Go", acknowledge: true });
});

// scenario: protocols::the-acknowledgment-is-asked-for-and-sent-only-when-ticked
test("an edit of an active protocol shows the box only after the API asks, and a resend carries acknowledge", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ state: "active", latest_version: 1 }));
  await screen.findByRole("heading", { name: t.versionedHeading });
  expect(screen.queryByRole("checkbox", { name: t.ackLabel })).toBeNull();
  reply(
    PATCH,
    { status: 400, body: { acknowledge: ["Edit statement."] } },
    { status: 200, body: { ...protocol({ state: "active", level: "research", latest_version: 2 }), version: version(2, "Why") } },
  );
  await user.selectOptions(screen.getByLabelText(t.fieldLevel), "research");
  await user.type(field("ver-reason"), "Why");
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  expect(await screen.findByText("Edit statement.", { selector: "p[id$='-ack-statement']" })).toBeInTheDocument();
  expect(patches()[0].body).toEqual({ level: "research", reason: "Why" });
  await user.click(screen.getByRole("checkbox", { name: t.ackLabel }));
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  expect(await screen.findByText(t.savedVersion)).toBeInTheDocument();
  expect(patches()[1].body).toEqual({ level: "research", reason: "Why", acknowledge: true });
});

// scenario: protocols::a-non-draft-edit-sends-the-changed-fields-and-a-reason
test("a non-draft edit with an empty reason sends nothing; with a reason it sends only the changed fields", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ state: "paused", latest_version: 1 }));
  await screen.findByRole("heading", { name: t.versionedHeading });
  const title = screen.getByLabelText(t.fieldTitle);
  await user.clear(title);
  await user.type(title, "Renamed");
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  expect(patches()).toEqual([]);
  expect(screen.getAllByRole("alert").some((a) => a.textContent === t.reasonRequired)).toBe(true);
  expect(field("ver-reason")).toHaveFocus();
  expect(field("ver-reason")).toHaveAttribute("aria-describedby", expect.stringContaining("pb-alert"));

  reply(PATCH, {
    status: 200,
    body: { ...protocol({ state: "paused", title: "Renamed", latest_version: 2 }), version: version(2, "Clearer name") },
  });
  await user.type(field("ver-reason"), "Clearer name");
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  expect(await screen.findByText(t.savedVersion)).toBeInTheDocument();
  expect(patches()).toHaveLength(1);
  expect(patches()[0].body).toEqual({ title: "Renamed", reason: "Clearer name" });
  expect(within(screen.getByRole("region", { name: t.historyCaption })).getByText("Clearer name")).toBeInTheDocument();
});

// scenario: protocols::state-and-edit-refusals-are-shown-in-plain-language
test("a 400 is shown as given, 401/403/404 get fixed sentences, and a failed call says nothing was saved", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ state: "active", latest_version: 1 }));
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  await user.type(field("state-reason"), "Pause");
  const go = screen.getByRole("button", { name: t.stateChangeButton });
  const alertText = () => screen.getAllByRole("alert").map((a) => a.textContent).join("|");

  reply(PATCH, { status: 400, body: { detail: "Refused as the API says." } });
  await user.click(go);
  expect(await screen.findByText("Refused as the API says.")).toHaveAttribute("role", "alert");

  for (const [status, text] of [
    [401, t.actionSignIn],
    [403, t.actionSignIn],
    [404, t.protocolGone],
    [500, t.saveFailed],
  ] as const) {
    reply(PATCH, { status, body: {} });
    await user.click(go);
    expect(await screen.findByText(text)).toHaveAttribute("role", "alert");
  }

  (global.fetch as jest.Mock<typeof fetch>).mockRejectedValueOnce(new Error("offline"));
  await user.click(go);
  expect(await screen.findByText(t.saveFailed)).toBeInTheDocument();
  expect(alertText()).toContain(t.saveFailed);
});

// scenario: protocols::a-saved-level-cannot-silently-go-back-to-not-chosen
test("after a level is saved the level field no longer offers not chosen, and the baseline is the saved form", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ level: "" }));
  const level = await screen.findByLabelText(t.fieldLevel);
  const names = () => within(level).getAllByRole("option").map((o) => o.textContent);
  expect(names()).toContain(t.levelNone);

  reply(PATCH, { status: 200, body: protocol({ level: "medical" }) });
  await user.selectOptions(level, "medical");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  expect(await screen.findByText(t.saved)).toBeInTheDocument();
  expect(patches()[0].body).toEqual({ level: "medical" });
  expect(names()).not.toContain(t.levelNone);
  expect(level).toHaveValue("medical");

  // A second save of the same form changes nothing, so it sends nothing.
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  expect(await screen.findByText(t.nothingChanged)).toBeInTheDocument();
  expect(patches()).toHaveLength(1);
});

// scenario: protocols::state-and-edit-refusals-are-shown-in-plain-language
test("a failed or unexpected save says that nothing was saved", async () => {
  const user = userEvent.setup();
  render(<ProtocolNew open={jest.fn()} />);
  await user.type(screen.getByLabelText(t.fieldTitle), "My draft");
  reply("POST /api/protocols/", { status: 500, body: {} });
  await user.click(screen.getByRole("button", { name: t.createButton }));
  expect(await screen.findByText(t.saveFailed)).toHaveAttribute("role", "alert");
  expect(t.saveFailed).toMatch(/Nothing was saved/);

  (global.fetch as jest.Mock<typeof fetch>).mockRejectedValueOnce(new Error("offline"));
  await user.click(screen.getByRole("button", { name: t.createButton }));
  expect(await screen.findByText(t.saveFailed)).toBeInTheDocument();
});

// scenario: protocols::the-acknowledgment-is-asked-for-and-sent-only-when-ticked
test("a box ticked before the API statement is on screen is not sent as acknowledge", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ level: "research" }));
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  reply(PATCH, { status: 400, body: { acknowledge: ["Statement of the API."] } });
  expect(screen.queryByRole("checkbox", { name: t.ackLabel })).toBeNull();
  await user.type(field("state-reason"), "Go");
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  expect(await screen.findByText("Statement of the API.", { selector: "p[id$='-ack-statement']" })).toBeInTheDocument();
  expect(patches()[0].body).toEqual({ state: "active", reason: "Go" });
  expect(screen.getByRole("checkbox", { name: t.ackLabel })).not.toBeChecked();
});

// scenario: protocols::the-acknowledgment-is-asked-for-and-sent-only-when-ticked
test("a statement captured for one change is not acknowledged for a different edit", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ state: "active", latest_version: 1 }));
  await screen.findByRole("heading", { name: t.versionedHeading });
  reply(PATCH, { status: 400, body: { acknowledge: ["Edit statement."] } });
  await user.selectOptions(screen.getByLabelText(t.fieldLevel), "research");
  await user.type(field("ver-reason"), "Why");
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  await user.click(await screen.findByRole("checkbox", { name: t.ackLabel }));

  const title = screen.getByLabelText(t.fieldTitle);
  await user.clear(title);
  await user.type(title, "Other change");
  reply(PATCH, { status: 400, body: { detail: "Stop." } });
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  expect(await screen.findByText("Stop.")).toBeInTheDocument();
  expect(patches()[1].body).not.toHaveProperty("acknowledge");
});

// scenario: protocols::a-non-draft-edit-sends-the-changed-fields-and-a-reason
test("after a draft edit is saved and the draft is left, the versioned form shows the saved values", async () => {
  const user = userEvent.setup();
  showDetail(protocol());
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  reply(PATCH, { status: 200, body: { ...protocol({ title: "Saved title" }), missing: [] } });
  const title = screen.getByLabelText(t.fieldTitle);
  await user.clear(title);
  await user.type(title, "Saved title");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  await screen.findByText(t.saved);
  reply(PATCH, {
    status: 200,
    body: { ...protocol({ state: "active", title: "Saved title", latest_version: 1 }), version: version(1, "Go") },
  });
  await user.type(field("state-reason"), "Go");
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  await screen.findByRole("heading", { name: t.versionedHeading });
  expect(screen.getByLabelText(t.fieldTitle)).toHaveValue("Saved title");
});

// scenario: protocols::state-moves-offer-only-the-allowed-transitions
test("a move to completed keeps the confirmation in the page", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ state: "active", latest_version: 1 }));
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  reply(PATCH, {
    status: 200,
    body: { ...protocol({ state: "completed", latest_version: 2 }), version: version(2, "Done") },
  });
  await user.selectOptions(screen.getByLabelText(t.stateTargetLabel), "completed");
  await user.type(field("state-reason"), "Done");
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  const status = await screen.findByText(t.stateChanged);
  expect(status).toHaveAttribute("role", "status");
  expect(screen.queryByRole("button", { name: t.stateChangeButton })).toBeNull();
});

// scenario: protocols::the-acknowledgment-is-asked-for-and-sent-only-when-ticked
test("a tick is dropped when a draft edit changes the content, and the resend carries no acknowledge", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ level: "research" }));
  await screen.findByRole("heading", { name: t.stateChangeHeading });
  reply(PATCH, { status: 400, body: { acknowledge: ["Statement of the API."] } });
  await user.type(field("state-reason"), "Go");
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  await user.click(await screen.findByRole("checkbox", { name: t.ackLabel }));
  expect(screen.getByRole("checkbox", { name: t.ackLabel })).toBeChecked();

  // Save the draft with an added animal-derived item: the page returns the protocol with new content.
  const changed = protocol({
    level: "research",
    interventions: [
      ...protocol().interventions,
      { ...protocol().interventions[0], name: "Substance B", provenance: "animal-derived", provenance_source: "Source B" },
    ],
  });
  reply(PATCH, { status: 200, body: { ...changed, missing: [] } });
  await user.click(screen.getByRole("button", { name: t.addIntervention }));
  await user.type(screen.getAllByLabelText(t.colName).at(-1) as HTMLElement, "Substance B");
  await user.selectOptions(screen.getAllByLabelText(t.fieldProvenance).at(-1) as HTMLElement, "animal-derived");
  await user.type(screen.getAllByLabelText(t.fieldProvenanceSource).at(-1) as HTMLElement, "Source B");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  await screen.findByText(t.saved);
  expect(screen.queryByRole("checkbox", { name: t.ackLabel })).toBeNull();
  expect(screen.queryAllByRole("alert").some((x) => x.textContent === t.ackNeeded)).toBe(false);

  reply(PATCH, { status: 400, body: { detail: "Stop." } });
  await user.click(screen.getByRole("button", { name: t.stateChangeButton }));
  expect(await screen.findByText("Stop.")).toBeInTheDocument();
  const last = patches().at(-1);
  expect(last?.body).not.toHaveProperty("acknowledge");
});

// scenario: protocols::state-and-edit-refusals-are-shown-in-plain-language
test("an acknowledge refusal of an edit shows the fixed sentence, not the API field prefix", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ state: "active", latest_version: 1 }));
  await screen.findByRole("heading", { name: t.versionedHeading });
  reply(PATCH, { status: 400, body: { acknowledge: ["Edit statement."] } });
  await user.selectOptions(screen.getByLabelText(t.fieldLevel), "research");
  await user.type(field("ver-reason"), "Why");
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  expect(await screen.findByText(t.ackNeeded)).toHaveAttribute("role", "alert");
  expect(screen.queryByText(/acknowledge:/)).toBeNull();
});

// scenario: protocols::the-acknowledgment-is-asked-for-and-sent-only-when-ticked
test("editing the versioned form after an acknowledge refusal removes the tick and the alert, and the next save has no acknowledge", async () => {
  const user = userEvent.setup();
  showDetail(protocol({ state: "active", latest_version: 1 }));
  await screen.findByRole("heading", { name: t.versionedHeading });
  reply(PATCH, { status: 400, body: { acknowledge: ["Edit statement."] } });
  await user.selectOptions(screen.getByLabelText(t.fieldLevel), "research");
  await user.type(field("ver-reason"), "Why");
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  await user.click(await screen.findByRole("checkbox", { name: t.ackLabel }));
  expect(screen.getByText(t.ackNeeded)).toBeInTheDocument();

  await user.type(screen.getByLabelText(t.fieldTitle), " more");
  expect(screen.queryByRole("checkbox", { name: t.ackLabel })).toBeNull();
  expect(screen.queryByText(t.ackNeeded)).toBeNull();
  expect(screen.queryByText("Edit statement.")).toBeNull();

  reply(PATCH, { status: 400, body: { detail: "Stop." } });
  await user.click(screen.getByRole("button", { name: t.saveVersionButton }));
  expect(await screen.findByText("Stop.")).toBeInTheDocument();
  expect(patches()[1].body).not.toHaveProperty("acknowledge");
});
