// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// x04 c1 part 1: the frontend has no server-only dependency left.
import { afterEach, beforeEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor } from "@testing-library/react";
import { existsSync } from "node:fs";
import { join } from "node:path";
import DocsIndex from "@/app/docs/page";
import { generateStaticParams } from "@/app/labs/reports/[id]/page";
import { reportIdFromPath } from "@/components/LabReportView";
import { safeNext } from "@/lib/safe-next";
import LabImportPage from "@/app/labs/import/page";
import { aiSurfacesStrings, labImportStrings } from "@/lib/i18n";
import { exportConfig } from "../../next.config";

const replace = jest.fn();
let mockPath = "/today";

jest.doMock("next/navigation", () => ({
  useRouter: () => ({ replace }),
  usePathname: () => mockPath,
}));

async function guard(children: string) {
  const { RequireSignIn } = await import("@/components/RequireSignIn");
  render(<RequireSignIn>{children}</RequireSignIn>);
}

function session(status: number, body: unknown = {}) {
  global.fetch = jest.fn(async () => ({
    status,
    json: async () => body,
  })) as unknown as typeof fetch;
}

beforeEach(() => {
  replace.mockClear();
  mockPath = "/today";
});

afterEach(() => {
  jest.restoreAllMocks();
});

describe("RequireSignIn", () => {
  test("sends a signed-out visitor to /sign-in?next=/today", async () => {
    session(401, { meta: { is_authenticated: false } });
    await guard("secret");
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/sign-in?next=%2Ftoday"));
    expect(screen.queryByText("secret")).toBeNull();
  });

  // scenario: evidence-catalog::an-entry-starts-a-protocol-draft
  test("keeps the query of the page, so the entry is not lost at sign-in", async () => {
    mockPath = "/protocols/new";
    window.history.replaceState(null, "", "/protocols/new?entry=placeholder-a");
    session(401, { meta: { is_authenticated: false } });
    await guard("secret");
    const next = "/protocols/new?entry=placeholder-a";
    await waitFor(() => expect(replace).toHaveBeenCalledWith(`/sign-in?next=${encodeURIComponent(next)}`));
    expect(safeNext(next, window.location.origin)).toBe(next);
    window.history.replaceState(null, "", "/");
  });

  test("renders the children when signed in", async () => {
    session(200, { meta: { is_authenticated: true } });
    await guard("secret");
    expect(await screen.findByText("secret")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });

  test("renders the children when the session check cannot be made", async () => {
    global.fetch = jest.fn(async () => {
      throw new TypeError("offline");
    }) as unknown as typeof fetch;
    await guard("secret");
    expect(await screen.findByText("secret")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });
});

describe("browser locale", () => {
  test("a docs page renders Italian strings when the browser prefers it-IT", () => {
    jest.spyOn(window.navigator, "languages", "get").mockReturnValue(["it-IT", "en"]);
    render(<DocsIndex />);
    expect(
      screen.getByRole("heading", { level: 1, name: aiSurfacesStrings.it.docsIndex }),
    ).toBeInTheDocument();
    expect(document.documentElement.lang).toBe("it");
    expect(document.title).toBe(`${aiSurfacesStrings.it.docsIndex} — biohack.it`);
  });
});

describe("browser locale lifecycle", () => {
  test("lang resets to en on unmount and lab pages follow the browser, not the previous page", () => {
    jest.spyOn(window.navigator, "languages", "get").mockReturnValue(["it-IT"]);
    const docs = render(<DocsIndex />);
    expect(document.documentElement.lang).toBe("it");
    docs.unmount();
    expect(document.documentElement.lang).toBe("en");
    render(<LabImportPage />);
    expect(
      screen.getByRole("heading", { level: 1, name: labImportStrings.it.title }),
    ).toBeInTheDocument();
  });
});

describe("lab report shell", () => {
  test("pre-renders one placeholder id", () => {
    expect(generateStaticParams()).toEqual([{ id: "shell" }]);
  });

  test("the report id comes from the URL path", () => {
    expect(reportIdFromPath("/labs/reports/42")).toBe("42");
    expect(reportIdFromPath("/labs/reports/42/")).toBe("42");
  });
});

describe("static export", () => {
  test("uses output export with no rewrites or headers", () => {
    expect(exportConfig.output).toBe("export");
    expect(exportConfig.rewrites).toBeUndefined();
    expect(exportConfig.headers).toBeUndefined();
  });

  test("no server-only middleware or request-locale module remains", () => {
    const src = join(__dirname, "..");
    expect(existsSync(join(src, "middleware.ts"))).toBe(false);
    expect(existsSync(join(src, "lib", "request-locale.ts"))).toBe(false);
  });
});

describe("sign-in next target", () => {
  const origin = "http://localhost";
  test("keeps same-site paths", () => {
    expect(safeNext("/labs/reports/3?x=1#a", origin)).toBe("/labs/reports/3?x=1#a");
  });
  test("a percent-encoded tab stays an inert same-site path", () => {
    expect(safeNext("/%09/evil.example", origin)).toBe("/%09/evil.example");
  });
  test.each(["/.//evil.example", "/x/..//evil.example"])(
    "never returns a protocol-relative path for %p",
    (next) => {
      const out = safeNext(next, origin);
      expect(out.startsWith("//")).toBe(false);
      expect(out).toBe("/evil.example");
    },
  );
  test.each(["//evil.example", "/\\evil.example", "/\t/evil.example", "https://evil.example", "", null])(
    "rejects %p",
    (next) => {
      expect(safeNext(next, origin)).toBe("/today");
    },
  );
});
