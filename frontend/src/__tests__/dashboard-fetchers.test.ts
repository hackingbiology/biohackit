// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { beforeEach, expect, jest, test } from "@jest/globals";
import {
  fetchClocks,
  fetchDashboard,
  fetchMarker,
  fetchPublicDashboard,
  fetchPublicMarker,
} from "@/lib/dashboard";
import {
  deleteSheet,
  fetchPublicSheet,
  fetchSheetOptions,
  fetchSheets,
  previewSheet,
  saveSheet,
} from "@/lib/doctor";

interface Call {
  url: string;
  init: RequestInit | undefined;
}

let calls: Call[] = [];
let replies: { status: number; body: unknown }[] = [];

function reply(status: number, body: unknown) {
  replies.push({ status, body });
}

beforeEach(() => {
  calls = [];
  replies = [];
  document.cookie = "csrftoken=tok123";
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    calls.push({ url: String(url), init });
    const next = replies.shift() ?? { status: 500, body: null };
    return { status: next.status, json: async () => next.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

test("dashboard and marker fetches return the body on 200 and nothing on an error", async () => {
  reply(200, { person: "example-person", as_of: "2026-12-15" });
  const dashboard = await fetchDashboard();
  expect(dashboard.status).toBe(200);
  expect(dashboard.data).toEqual({ person: "example-person", as_of: "2026-12-15" });
  expect(calls[0].url).toBe("http://localhost:8000/api/dashboard/");
  expect(calls[0].init?.credentials).toBe("include");

  reply(404, { detail: "not found" });
  const marker = await fetchMarker("0000-A");
  expect(marker.status).toBe(404);
  expect(marker.data).toBeNull();
  expect(calls[1].url).toContain("/api/dashboard/biomarkers/0000-A/");

  reply(200, { person: "example-person", status: "ok", reason: null, missing: [], readings: [] });
  const clocks = await fetchClocks();
  expect(clocks.data?.status).toBe("ok");
});

test("public dashboard fetches send no cookie and encode the display name", async () => {
  reply(200, { person: "a b" });
  await fetchPublicDashboard("a b");
  expect(calls[0].url).toBe("http://localhost:8000/api/public/people/a%20b/dashboard/");
  expect(calls[0].init?.credentials).toBe("omit");

  reply(404, { detail: "not found" });
  const marker = await fetchPublicMarker("a b", "0000-A");
  expect(marker.status).toBe(404);
  expect(marker.data).toBeNull();
  expect(calls[1].init?.credentials).toBe("omit");
});

test("sheet options, list, preview and save follow the contract statuses", async () => {
  reply(200, { taking: [], therapies: [], markers: [], profile: [], sections: [], sheets: 0, maximum: 3, patient_label_max: 80, note_max: 2000 });
  expect((await fetchSheetOptions()).data?.maximum).toBe(3);

  reply(200, { sheets: [], maximum: 3 });
  expect((await fetchSheets()).data?.sheets).toEqual([]);

  const request = { selection: ["marker:0000-A"], patient_label: "", note: "" };
  reply(400, { code: "empty_selection", key: null, detail: "nothing chosen" });
  const preview = await previewSheet(request);
  expect(preview.status).toBe(400);
  expect(preview.data).toBeNull();
  expect(preview.refused?.code).toBe("empty_selection");
  expect(calls[2].init?.method).toBe("POST");
  expect(calls[2].init?.body).toBe(JSON.stringify(request));
  expect((calls[2].init?.headers as Record<string, string>)["X-CSRFToken"]).toBe("tok123");

  reply(409, { code: "too_many_sheets", maximum: 3 });
  const saved = await saveSheet(request);
  expect(saved.status).toBe(409);
  expect(saved.limit).toEqual({ code: "too_many_sheets", maximum: 3 });
});

test("deleting a sheet sends DELETE with CSRF and public sheet reads send no cookie", async () => {
  reply(204, null);
  expect(await deleteSheet(7)).toBe(204);
  expect(calls[0].url).toBe("http://localhost:8000/api/doctor-sheets/7/");
  expect(calls[0].init?.method).toBe("DELETE");
  expect((calls[0].init?.headers as Record<string, string>)["X-CSRFToken"]).toBe("tok123");

  reply(200, { id: 7, created_at: "2026-12-15T10:00:00Z", path: "/u/person/sheets/7", body: {}, withdrawn: [] });
  const sheet = await fetchPublicSheet("example-person", 7);
  expect(sheet.status).toBe(200);
  expect(calls[1].url).toContain("/api/public/people/example-person/sheets/7/");
  expect(calls[1].init?.credentials).toBe("omit");
});
