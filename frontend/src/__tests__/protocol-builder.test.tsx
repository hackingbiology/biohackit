// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import entryFixture from "../../e2e/fixtures/catalog-entry.json";
import { ProtocolActions } from "@/components/ProtocolActions";
import { ProtocolDetail } from "@/components/ProtocolDetail";
import { ProtocolList } from "@/components/ProtocolList";
import { ProtocolNew } from "@/components/ProtocolNew";
import { protocolStrings } from "@/lib/i18n";
import type { Protocol } from "@/lib/protocols";

interface Sent {
  method: string;
  path: string;
  body: Record<string, unknown> | null;
}

let sent: Sent[] = [];
let replies: Record<string, { status: number; body: unknown }> = {};

beforeEach(() => {
  sent = [];
  replies = {};
  window.history.replaceState(null, "", "/protocols/new");
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    const r = replies[`${method} ${path}`] ?? { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const t = protocolStrings.en;
/** What was sent to be saved; the form also reads the substance catalog. */
const writes = () => sent.filter((s) => s.method !== "GET");

// Placeholder values: none of these names, units or codes is real.
const draft = (extra: Partial<Protocol> = {}): Protocol => ({
  id: 5,
  title: "Draft 5",
  state: "draft",
  origin: "community",
  level: "",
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

function showDetail(p: Protocol) {
  window.history.pushState({}, "", `/protocols/${p.id}`);
  replies[`GET /api/protocols/${p.id}/`] = { status: 200, body: p };
  replies[`GET /api/protocols/${p.id}/versions/`] = { status: 200, body: [] };
  return render(<ProtocolDetail />);
}

// scenario: protocols::a-new-draft-is-created-from-the-builder
test("a create with an empty title sends nothing, then POSTs the amount as typed and opens the draft", async () => {
  const user = userEvent.setup();
  const open = jest.fn();
  render(<ProtocolNew open={open} />);
  await user.click(screen.getByRole("button", { name: t.createButton }));
  const title = screen.getByLabelText(t.fieldTitle);
  expect(screen.getByRole("alert")).toHaveTextContent(t.needTitle);
  expect(title).toHaveFocus();
  expect(title).toHaveAttribute("aria-describedby", expect.stringContaining("pb-alert"));
  expect(sent).toEqual([]);

  replies["POST /api/protocols/"] = { status: 201, body: draft({ id: 12 }) };
  await user.type(title, "  My draft ");
  await user.selectOptions(screen.getByLabelText(t.fieldLevel), "research");
  await user.click(screen.getByRole("button", { name: t.addIntervention }));
  await user.type(screen.getByLabelText(t.colName), "Substance A");
  await user.type(screen.getByLabelText(t.colAmount), "0.50");
  await user.type(screen.getByLabelText(t.colUnit), "xa");
  await user.selectOptions(screen.getByLabelText(t.fieldRoute), "sublingual");
  await user.click(screen.getByRole("button", { name: t.addMeasure }));
  await user.type(screen.getByLabelText(t.fieldLoinc), "0000-0");
  await user.click(screen.getByRole("button", { name: t.addCycle }));
  await user.type(screen.getByLabelText(t.fieldCycleLabel), "cycle A");
  await user.type(screen.getByLabelText(t.fieldOnDays), "5");
  await user.type(screen.getByLabelText(t.fieldOffDays), "2");
  await user.click(screen.getByRole("button", { name: t.createButton }));

  await waitFor(() => expect(open).toHaveBeenCalledWith("/protocols/12"));
  expect(writes()).toHaveLength(1);
  expect(writes()[0].method).toBe("POST");
  expect(writes()[0].path).toBe("/api/protocols/");
  expect(writes()[0].body).toEqual({
    title: "My draft",
    level: "research",
    interventions: [
      {
        name: "Substance A",
        amount: "0.50",
        unit: "xa",
        schedule: "",
        basis: "absolute",
        route: "sublingual",
      },
    ],
    measures: [{ loinc_code: "0000-0", purpose: "efficacy" }],
    cycles: [{ label: "cycle A", on_days: 5, off_days: 2 }],
  });
  expect(typeof (writes()[0].body?.interventions as { amount: unknown }[])[0].amount).toBe("string");
}, 30000);

const ENTRY = "GET /api/catalog/entries/placeholder-a/";

// scenario: evidence-catalog::an-entry-starts-a-protocol-draft
test("?entry= fills in the name of the entry and nothing else, and saves nothing before the submit", async () => {
  const user = userEvent.setup();
  const open = jest.fn();
  window.history.replaceState(null, "", "/protocols/new?entry=placeholder-a");
  replies[ENTRY] = { status: 200, body: entryFixture.responses[0].body };
  render(<ProtocolNew open={open} />);
  expect(await screen.findByLabelText(t.colName)).toHaveValue("Placeholder A");
  expect(screen.getByText(t.prefilled)).toHaveAttribute("role", "status");
  const rows = screen.getAllByRole("group", { name: /^Intervention/ });
  expect(rows).toHaveLength(1);
  for (const label of [t.colAmount, t.colUnit, t.colSchedule, t.colFormulation, t.fieldProvenanceSource]) {
    expect(within(rows[0]).getByLabelText(label)).toHaveValue("");
  }
  expect(screen.getByLabelText(t.fieldTitle)).toHaveValue("");
  expect(sent.map((s) => `${s.method} ${s.path}`)).toEqual([ENTRY, "GET /api/substances/"]);

  replies["POST /api/protocols/"] = { status: 201, body: draft({ id: 12 }) };
  await user.type(screen.getByLabelText(t.fieldTitle), "My draft");
  await user.click(screen.getByRole("button", { name: t.createButton }));
  await waitFor(() => expect(open).toHaveBeenCalledWith("/protocols/12"));
  expect(writes()[0].body).toEqual({
    title: "My draft",
    interventions: [{ name: "Placeholder A", amount: "", unit: "", schedule: "", basis: "absolute" }],
  });
});

// scenario: evidence-catalog::an-entry-starts-a-protocol-draft
test.each([404, 429, 500])("a %s for the entry gives the empty form and a sentence", async (status) => {
  window.history.replaceState(null, "", "/protocols/new?entry=placeholder-a");
  replies[ENTRY] = { status, body: {} };
  render(<ProtocolNew open={jest.fn()} />);
  expect(await screen.findByText(t.prefillFailed)).toHaveAttribute("role", "status");
  expect(screen.getByLabelText(t.fieldTitle)).toHaveValue("");
  expect(screen.queryByLabelText(t.colName)).toBeNull();
});

// scenario: protocols::a-new-draft-is-created-from-the-builder
test("a provenance without a source sends nothing and links the message to the source field", async () => {
  const user = userEvent.setup();
  render(<ProtocolNew open={jest.fn()} />);
  await user.type(screen.getByLabelText(t.fieldTitle), "My draft");
  await user.click(screen.getByRole("button", { name: t.addIntervention }));
  await user.type(screen.getByLabelText(t.colName), "Substance A");
  await user.selectOptions(screen.getByLabelText(t.fieldProvenance), "animal-derived");
  await user.click(screen.getByRole("button", { name: t.createButton }));
  const source = screen.getByLabelText(t.fieldProvenanceSource);
  expect(screen.getByRole("alert")).toHaveTextContent(t.needSource);
  expect(source).toHaveFocus();
  expect(source).toHaveAttribute("aria-describedby", expect.stringContaining("pb-alert"));
  expect(writes()).toEqual([]);
});

// scenario: protocols::a-new-draft-is-created-from-the-builder
test("the list links to the new-protocol page, also when it is empty", async () => {
  replies["GET /api/protocols/"] = { status: 200, body: [] };
  render(<ProtocolList />);
  expect(await screen.findByRole("link", { name: t.newProtocol })).toHaveAttribute("href", "/protocols/new");
  expect(screen.getByText(t.empty)).toBeInTheDocument();
});

// scenario: protocols::a-draft-is-edited-in-place-without-a-reason
test("a draft edit PATCHes the changed field only, with no reason key", async () => {
  const user = userEvent.setup();
  showDetail(draft());
  const title = await screen.findByLabelText(t.fieldTitle);
  expect(title).toHaveValue("Draft 5");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  expect(await screen.findByText(t.nothingChanged)).toBeInTheDocument();
  expect(sent.filter((s) => s.method === "PATCH")).toEqual([]);

  replies["PATCH /api/protocols/5/"] = { status: 200, body: draft({ title: "Renamed" }) };
  await user.clear(title);
  await user.type(title, "Renamed");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  expect(await screen.findByText(t.saved)).toBeInTheDocument();
  const patches = sent.filter((s) => s.method === "PATCH");
  expect(patches).toHaveLength(1);
  expect(patches[0].path).toBe("/api/protocols/5/");
  expect(patches[0].body).toEqual({ title: "Renamed" });
  expect(patches[0].body).not.toHaveProperty("reason");
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Renamed");
});

// scenario: protocols::a-draft-is-edited-in-place-without-a-reason
test("an edit keeps the keys the form has no field for and drops the read-only ones", async () => {
  const user = userEvent.setup();
  const p = draft();
  const extra = { ...p.interventions[0], product_id: 3, units_per_day: "2", absolute_dose: null };
  showDetail({ ...p, interventions: [extra] });
  await user.type(await screen.findByLabelText(t.colSchedule), " x");
  replies["PATCH /api/protocols/5/"] = { status: 200, body: draft() };
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  await screen.findByText(t.saved);
  const body = sent.find((s) => s.method === "PATCH")?.body as { interventions: Record<string, unknown>[] };
  expect(body.interventions[0]).toEqual({
    name: "Substance A",
    amount: "0.50",
    unit: "xa",
    schedule: "daily x",
    basis: "absolute",
    route: "oral",
    product_id: 3,
    units_per_day: "2",
  });
});

// scenario: protocols::builder-shows-what-is-still-missing
test("the missing items of the API response are listed after a save", async () => {
  const user = userEvent.setup();
  showDetail(draft());
  const title = await screen.findByLabelText(t.fieldTitle);
  replies["PATCH /api/protocols/5/"] = {
    status: 200,
    body: draft({ title: "Renamed", missing: ["No efficacy markers yet.", "No cycles yet."] }),
  };
  await user.type(title, "!");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  expect(await screen.findByText("No efficacy markers yet.")).toBeInTheDocument();
  expect(screen.getByText("No cycles yet.")).toBeInTheDocument();
  expect(screen.getByText(t.stillMissing)).toBeInTheDocument();
  // The list sits inside a polite live region, so it is announced.
  expect(screen.getByText("No cycles yet.").closest('[role="status"]')).toHaveAttribute("aria-live", "polite");
});

// scenario: protocols::builder-shows-an-api-refusal-in-plain-language
test("a 400 message is shown as the API gave it, an alert; a 401 gets a fixed sentence", async () => {
  const user = userEvent.setup();
  showDetail(draft());
  const title = await screen.findByLabelText(t.fieldTitle);
  replies["PATCH /api/protocols/5/"] = { status: 400, body: { "interventions[0].unit": "is required when an amount is given." } };
  await user.type(title, "!");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  const alert = await screen.findByText("interventions[0].unit: is required when an amount is given.");
  expect(alert).toHaveAttribute("role", "alert");
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Draft 5");

  replies["PATCH /api/protocols/5/"] = { status: 401, body: {} };
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  expect(await screen.findByText(t.actionSignIn)).toHaveAttribute("role", "alert");
});

// scenario: protocols::builder-shows-an-api-refusal-in-plain-language
test("a refused create shows the API message and does not open the page", async () => {
  const user = userEvent.setup();
  const open = jest.fn();
  render(<ProtocolNew open={open} />);
  replies["POST /api/protocols/"] = { status: 400, body: { level: "Not a valid choice." } };
  await user.type(screen.getByLabelText(t.fieldTitle), "My draft");
  await user.click(screen.getByRole("button", { name: t.createButton }));
  expect(await screen.findByText("level: Not a valid choice.")).toHaveAttribute("role", "alert");
  expect(open).not.toHaveBeenCalled();
});

// scenario: protocols::a-saved-draft-is-editable-in-place
test("the edit form is offered for a draft and absent once the protocol has left draft", async () => {
  const first = showDetail(draft());
  expect(await screen.findByRole("heading", { name: t.editHeading })).toBeInTheDocument();
  first.unmount();
  showDetail(draft({ id: 6, state: "active", latest_version: 1 }));
  await screen.findByRole("heading", { level: 1 });
  expect(screen.queryByRole("heading", { name: t.editHeading })).not.toBeInTheDocument();
  // The draft form is gone; a non-draft protocol gets the versioned form, which needs a reason.
  expect(screen.queryByRole("button", { name: t.saveButton })).not.toBeInTheDocument();
});

// scenario: protocols::publishing-needs-a-reason
test("the publish status region is the same DOM node across two successes", async () => {
  const user = userEvent.setup();
  replies["POST /api/protocols/9/publish/"] = { status: 200, body: { id: 9, published_version: 2 } };
  render(<ProtocolActions id="9" protocol={draft({ id: 9, state: "active" })} t={t} />);
  const region = (): HTMLElement =>
    screen.getAllByRole("status").find((el) => el.className.includes("font-semibold")) as HTMLElement;
  const before = region();
  for (const reason of ["first reason", "second reason"]) {
    const field = document.getElementById("publish-reason") as HTMLTextAreaElement;
    await user.clear(field);
    await user.type(field, reason);
    await user.click(screen.getByRole("button", { name: "Publish" }));
    await waitFor(() => expect(region()).toHaveTextContent(t.publishDone));
    expect(region()).toBe(before);
  }
});

// scenario: protocols::a-saved-draft-is-editable-in-place
test("removing a row moves focus to a stable button inside the form", async () => {
  const user = userEvent.setup();
  showDetail(draft());
  await screen.findByLabelText(t.fieldTitle);
  await user.click(screen.getByRole("button", { name: t.removeIntervention.replace("{n}", "1") }));
  await waitFor(() => expect(screen.getByRole("button", { name: t.addIntervention })).toHaveFocus());
});

// scenario: protocols::a-saved-draft-is-editable-in-place
test("a draft with a level cannot be set to not chosen, and a PATCH never sends an empty level", async () => {
  const user = userEvent.setup();
  showDetail(draft({ level: "medical" }));
  const level = await screen.findByLabelText(t.fieldLevel);
  expect(level).toHaveValue("medical");
  expect(screen.queryByRole("option", { name: t.levelNone })).toBeNull();
  replies["PATCH /api/protocols/5/"] = { status: 200, body: draft({ level: "research" }) };
  await user.selectOptions(level, "research");
  await user.click(screen.getByRole("button", { name: t.saveButton }));
  await screen.findByText(t.saved);
  expect(sent.filter((s) => s.method === "PATCH")[0].body).toEqual({ level: "research" });
});
