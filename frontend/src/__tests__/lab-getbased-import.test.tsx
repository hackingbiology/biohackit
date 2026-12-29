// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import LabGetbasedImportPage from "@/app/labs/import/getbased/page";

interface Reply {
  status: number;
  body: unknown;
}

const matched = {
  marker: "glucose",
  value: "5",
  date: "2026-01-02",
  status: "matched",
  reason: "",
  loinc_code: "2345-7",
  unit: "mmol/L",
  mapping_source: "Test mapping v1",
  flags: [
    {
      code: "ai_read",
      text: "Read by an AI model from a PDF",
      model_id: "unknown",
      provider: "acme",
      qualifier: "last import into this date; the model for this value is unknown",
    },
  ],
};
const deleted = {
  ...matched,
  marker: "ferritin",
  status: "not_imported",
  reason: "not imported: deleted in get-based",
  loinc_code: null,
  flags: [],
};
const unknown = {
  ...matched,
  marker: "mystery",
  status: "not_recognised",
  reason: "not recognised: no mapping",
  loinc_code: null,
  flags: [],
};
const summary = (m: number, n: number, l: number) => ({
  total: m + n + l,
  matched: m,
  not_recognised: n,
  left_out: l,
  left_out_deleted: l,
  left_out_calculated: 0,
});
const previewBody = (rows: unknown[], can: boolean, s = summary(1, 0, 1)) => ({
  status: "preview",
  container: "export",
  rows,
  summary: s,
  can_confirm: can,
});

let replies: Reply[] = [];
let fetchMock: jest.Mock<typeof fetch>;

beforeEach(() => {
  replies = [];
  document.cookie = "csrftoken=tok123";
  fetchMock = jest.fn(async () => {
    const r = replies.shift() ?? { status: 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as jest.Mock<typeof fetch>;
  global.fetch = fetchMock as unknown as typeof fetch;
});

const calls = () => fetchMock.mock.calls.map((c) => [String(c[0]), c[1]?.method] as const);

async function check() {
  const user = userEvent.setup();
  render(<LabGetbasedImportPage />);
  const file = new File(["{}"], "export.json", { type: "application/json" });
  await user.upload(screen.getByLabelText("get-based file (.json)"), file);
  await user.click(screen.getByRole("button", { name: "Check file" }));
  return user;
}

test("preview shows each row with its match, source and flags and stores nothing", async () => {
  // scenario: biomarkers-and-labs::preview-before-anything-is-saved
  // scenario: biomarkers-and-labs::deleted-markers-are-not-imported
  replies = [{ status: 200, body: previewBody([matched, deleted], true) }];
  await check();
  expect(await screen.findByText(/Matched to LOINC code 2345-7/)).toBeInTheDocument();
  expect(screen.getByText(/Mapping source: Test mapping v1/)).toBeInTheDocument();
  expect(screen.getByText(/Read by an AI model from a PDF/)).toBeInTheDocument();
  expect(
    screen.getByText(/Model: unknown; provider: acme; last import into this date/),
  ).toBeInTheDocument();
  expect(
    screen.getByText("Not imported: deleted in get-based"),
  ).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Save report" })).toBeEnabled();
  expect(calls()).toEqual([
    ["http://localhost:8000/api/labs/imports/getbased/preview/", "POST"],
  ]);
});

test("confirm stays disabled while the API says it cannot be confirmed", async () => {
  // scenario: biomarkers-and-labs::confirm-refused-while-a-row-is-not-recognised
  replies = [{ status: 200, body: previewBody([matched, unknown], false, summary(1, 1, 0)) }];
  await check();
  expect(await screen.findByRole("button", { name: "Save report" })).toBeDisabled();
  expect(screen.getByText("Not recognised: no mapping")).toBeInTheDocument();
  expect(calls()).toHaveLength(1);
});

test("a refused confirm lists the rows and says nothing was stored", async () => {
  // scenario: biomarkers-and-labs::confirm-refused-while-a-row-is-not-recognised
  replies = [
    { status: 200, body: previewBody([matched], true) },
    { status: 400, body: { detail: "Some rows are not recognised", rows: [unknown] } },
  ];
  const user = await check();
  await user.click(await screen.findByRole("button", { name: "Save report" }));
  expect(await screen.findByText(/Nothing was stored\./)).toBeInTheDocument();
  expect(screen.getByText("mystery: not recognised: no mapping")).toBeInTheDocument();
});

test("with several profiles none is preselected and nothing is confirmed until one is chosen", async () => {
  // scenario: biomarkers-and-labs::exactly-one-profile-is-imported
  replies = [
    { status: 200, body: { status: "choose_profile", profile_ids: ["a", "b"], detail: "Choose" } },
    { status: 200, body: previewBody([matched], true) },
  ];
  const user = await check();
  const radios = await screen.findAllByRole("radio");
  expect(radios).toHaveLength(2);
  expect(screen.getByRole("group")).toHaveFocus();
  radios.forEach((r) => expect(r).not.toBeChecked());
  expect(screen.getByRole("button", { name: "Show this profile" })).toBeDisabled();
  expect(screen.queryByRole("button", { name: "Save report" })).toBeNull();
  await user.click(screen.getByRole("radio", { name: "b" }));
  await user.click(screen.getByRole("button", { name: "Show this profile" }));
  expect(await screen.findByRole("button", { name: "Save report" })).toBeEnabled();
  const sent = fetchMock.mock.calls[1][1]?.body as FormData;
  expect(sent.get("profile_id")).toBe("b");
  expect(calls().every(([u]) => u.includes("/preview/"))).toBe(true);
  replies.push({
    status: 201,
    body: {
      report_id: 9,
      stored_count: 1,
      left_out: { calculated: 0, deleted: 0 },
      original_retained: false,
    },
  });
  await user.click(screen.getByRole("button", { name: "Save report" }));
  expect(await screen.findByRole("link", { name: "View report" })).toBeInTheDocument();
  expect(calls()[2][0].endsWith("/getbased/confirm/")).toBe(true);
  const confirmed = fetchMock.mock.calls[2][1]?.body as FormData;
  expect(confirmed.get("profile_id")).toBe("b");
});

test("a stored import shows counts, links the report and can be undone", async () => {
  // scenario: biomarkers-and-labs::undo-of-a-confirmed-import
  replies = [
    { status: 200, body: previewBody([matched, deleted], true) },
    {
      status: 201,
      body: {
        report_id: 7,
        stored_count: 1,
        left_out: { calculated: 0, deleted: 1 },
        original_retained: false,
      },
    },
    { status: 204, body: {} },
  ];
  jest.spyOn(window, "confirm").mockReturnValue(true);
  const user = await check();
  await user.click(await screen.findByRole("button", { name: "Save report" }));
  expect(await screen.findByText("1 results were stored in report number 7.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "View report" })).toHaveAttribute(
    "href",
    "/labs/reports/7",
  );
  expect(screen.getByLabelText("get-based file (.json)")).toBeDisabled();
  await user.click(screen.getByRole("button", { name: "Undo this import" }));
  expect(await screen.findByText("Import undone. The report was deleted.")).toBeInTheDocument();
  expect(calls()[2]).toEqual(["http://localhost:8000/api/labs/reports/7/", "DELETE"]);
});

test("checking the file again after an undo shows the preview again", async () => {
  // scenario: biomarkers-and-labs::undo-of-a-confirmed-import
  replies = [
    { status: 200, body: previewBody([matched], true) },
    {
      status: 201,
      body: {
        report_id: 7,
        stored_count: 1,
        left_out: { calculated: 0, deleted: 0 },
        original_retained: false,
      },
    },
    { status: 204, body: {} },
    { status: 200, body: previewBody([matched], true) },
  ];
  jest.spyOn(window, "confirm").mockReturnValue(true);
  const user = await check();
  await user.click(await screen.findByRole("button", { name: "Save report" }));
  await user.click(await screen.findByRole("button", { name: "Undo this import" }));
  expect(await screen.findByText("Import undone. The report was deleted.")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Check file" }));
  expect(await screen.findByRole("button", { name: "Save report" })).toBeEnabled();
});

test("file errors show the API message and 429 and 401 are put in plain words", async () => {
  replies = [{ status: 400, body: { file: "The file is encrypted." } }];
  const user = await check();
  expect(await screen.findByText(/The file is encrypted\./)).toBeInTheDocument();
  replies = [{ status: 429, body: {} }];
  await user.click(screen.getByRole("button", { name: "Check file" }));
  expect(await screen.findByText(/Too many requests/)).toBeInTheDocument();
  replies = [{ status: 401, body: {} }];
  await user.click(screen.getByRole("button", { name: "Check file" }));
  expect(await screen.findByRole("link", { name: "Go to sign in" })).toBeInTheDocument();
});
