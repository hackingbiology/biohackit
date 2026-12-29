// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ProtocolActions } from "@/components/ProtocolActions";
import { protocolStrings } from "@/lib/i18n";
import type { Protocol } from "@/lib/protocols";

interface Sent {
  method: string;
  path: string;
  body: unknown;
}

let sent: Sent[] = [];
let reply = { status: 200, body: {} as unknown };

beforeEach(() => {
  sent = [];
  reply = { status: 200, body: {} };
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    sent.push({
      method: init?.method ?? "GET",
      path: new URL(String(url)).pathname,
      body: typeof init?.body === "string" ? JSON.parse(init.body) : null,
    });
    return { status: reply.status, json: async () => reply.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

// Placeholder values: none of these names or codes is real.
const protocol = (published: boolean): Protocol => ({
  id: 9,
  title: "Protocol 9",
  state: "active",
  origin: "community",
  level: "",
  in_effect_since: null,
  tracked_since: "2026-01-02",
  history: "analytic",
  lineage_note: "",
  interventions: [
    {
      name: "Substance A",
      amount: "1",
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
  measures: [{ loinc_code: "0000-0", purpose: "efficacy" }],
  goals: [],
  latest_version: 2,
  published,
});

const t = protocolStrings.en;
const show = (published: boolean, open = jest.fn()) =>
  render(<ProtocolActions id="9" protocol={protocol(published)} t={t} open={open} />);

// scenario: protocols::publishing-needs-a-reason
test("publish sends nothing without a reason, then sends the reason and the ticked items", async () => {
  const user = userEvent.setup();
  show(false);
  await user.click(screen.getByRole("button", { name: "Publish" }));
  const field = document.getElementById("publish-reason") as HTMLElement;
  expect(screen.getByRole("alert", { name: "" })).toHaveTextContent("Please give a reason.");
  expect(field).toHaveFocus();
  expect(field).toHaveAttribute("aria-describedby", expect.stringContaining("publish-error"));
  expect(sent).toEqual([]);

  reply = { status: 200, body: { id: 9, published_version: 2 } };
  await user.click(screen.getByRole("checkbox", { name: t.withholdChange }));
  await user.click(screen.getByRole("checkbox", { name: "Measure 1: 0000-0" }));
  await user.type(field, "  placeholder reason ");
  await user.click(screen.getByRole("button", { name: "Publish" }));
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]).toEqual({
    method: "POST",
    path: "/api/protocols/9/publish/",
    body: { reason: "placeholder reason", withheld_items: ["measures[0]"] },
  });
  expect(await screen.findByText(t.publishDone)).toBeInTheDocument();
  expect(screen.getByText(t.sharedNow)).toBeInTheDocument();
});

// scenario: protocols::unpublishing-needs-a-reason
test("unpublish sends nothing without a reason, then shows the protocol as not published", async () => {
  const user = userEvent.setup();
  show(true);
  await user.click(screen.getByRole("button", { name: "Unpublish" }));
  const field = document.getElementById("unpublish-reason") as HTMLElement;
  expect(document.getElementById("unpublish-error")).toHaveTextContent("Please give a reason.");
  expect(field).toHaveAttribute("aria-describedby", expect.stringContaining("unpublish-error"));
  expect(sent).toEqual([]);

  reply = { status: 200, body: { id: 9, published: false } };
  await user.type(field, "placeholder reason");
  await user.click(screen.getByRole("button", { name: "Unpublish" }));
  expect(await screen.findByText(t.unpublishDone)).toBeInTheDocument();
  expect(sent[0]).toEqual({
    method: "POST",
    path: "/api/protocols/9/unpublish/",
    body: { reason: "placeholder reason" },
  });
  expect(screen.getByText(t.notSharedNow)).toBeInTheDocument();
});

// scenario: protocols::a-published-protocol-can-be-forked
test("copy opens the new draft, and is not offered while the protocol is not published", async () => {
  const user = userEvent.setup();
  const open = jest.fn();
  const { unmount } = show(true, open);
  reply = { status: 201, body: { ...protocol(false), id: 12 } };
  await user.click(screen.getByRole("button", { name: t.forkButton }));
  await waitFor(() => expect(open).toHaveBeenCalledWith("/protocols/12"));
  expect(sent[0]).toEqual({ method: "POST", path: "/api/protocols/9/fork/", body: null });
  unmount();
  show(false);
  expect(screen.queryByRole("button", { name: t.forkButton })).not.toBeInTheDocument();
});

// scenario: protocols::an-api-refusal-is-shown-in-plain-language
test("a 400 is shown as the API gave it and other statuses get a fixed sentence", async () => {
  const user = userEvent.setup();
  const open = jest.fn();
  show(true, open);
  reply = { status: 400, body: { detail: "A Draft cannot be published." } };
  await user.type(document.getElementById("publish-reason") as HTMLElement, "placeholder reason");
  await user.click(screen.getByRole("button", { name: "Publish" }));
  expect(await screen.findByText("A Draft cannot be published.")).toHaveAttribute("role", "alert");

  reply = { status: 404, body: { detail: "Not found." } };
  await user.click(screen.getByRole("button", { name: t.forkButton }));
  expect(await screen.findByText(t.actionNotFound)).toHaveAttribute("role", "alert");
  expect(open).not.toHaveBeenCalled();

  reply = { status: 401, body: {} };
  await user.click(screen.getByRole("button", { name: t.forkButton }));
  expect(await screen.findByText(t.actionSignIn)).toHaveAttribute("role", "alert");
});

// scenario: protocols::publishing-needs-a-reason
test("a re-publish with the choices unchanged sends no withheld_items key", async () => {
  const user = userEvent.setup();
  show(true);
  reply = { status: 200, body: { id: 9, published_version: 2 } };
  await user.type(document.getElementById("publish-reason") as HTMLElement, "placeholder reason");
  await user.click(screen.getByRole("button", { name: "Publish" }));
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0].body).toEqual({ reason: "placeholder reason" });
});

// scenario: protocols::unpublishing-needs-a-reason
test("after unpublishing, the focus moves to the section heading", async () => {
  const user = userEvent.setup();
  show(true);
  reply = { status: 200, body: { id: 9, published: false } };
  await user.type(document.getElementById("unpublish-reason") as HTMLElement, "placeholder reason");
  await user.click(screen.getByRole("button", { name: "Unpublish" }));
  await screen.findByText(t.unpublishDone);
  expect(screen.getByRole("heading", { name: t.shareHeading })).toHaveFocus();
});

// scenario: protocols::an-api-refusal-is-shown-in-plain-language
test("an API refusal does not mark the reason invalid and moves focus to the message", async () => {
  const user = userEvent.setup();
  show(true);
  const field = document.getElementById("publish-reason") as HTMLElement;
  reply = { status: 400, body: { detail: "A Draft cannot be published." } };
  await user.type(field, "placeholder reason");
  await user.click(screen.getByRole("button", { name: "Publish" }));
  const alert = await screen.findByText("A Draft cannot be published.");
  expect(field).toHaveAttribute("aria-invalid", "false");
  await waitFor(() => expect(alert).toHaveFocus());
});

// scenario: protocols::publishing-needs-a-reason
test("a second successful publish moves the focus to the heading again", async () => {
  const user = userEvent.setup();
  show(true);
  reply = { status: 200, body: { id: 9, published_version: 2 } };
  const field = document.getElementById("publish-reason") as HTMLElement;
  await user.type(field, "placeholder reason");
  await user.click(screen.getByRole("button", { name: "Publish" }));
  await screen.findByText(t.publishDone);
  const heading = screen.getByRole("heading", { name: t.shareHeading });
  expect(heading).toHaveFocus();
  field.focus();
  await user.click(screen.getByRole("button", { name: "Publish" }));
  await waitFor(() => expect(sent).toHaveLength(2));
  await waitFor(() => expect(heading).toHaveFocus());
});
