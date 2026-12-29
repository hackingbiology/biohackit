// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

// Mobile gate (docs/mobile-gate.md). tools/mobile/mobile_gate.py builds the app in a
// scratch copy and runs this configuration; the server below serves that build.

import { defineConfig } from "@playwright/test";
import { WIDTHS } from "./e2e/routes";

const port = Number(process.env.MOBILE_GATE_PORT ?? 3100);
const baseURL = `http://127.0.0.1:${port}`;
// Portrait heights; only the width is gated (Q502).
const HEIGHTS: Record<(typeof WIDTHS)[number], number> = { 320: 568, 375: 667, 768: 1024 };

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: true,
  retries: 0,
  reporter: "list",
  use: { baseURL, browserName: "chromium", isMobile: true, hasTouch: true },
  projects: WIDTHS.map((width) => ({
    name: `${width}px`,
    use: { viewport: { width, height: HEIGHTS[width] } },
  })),
  webServer: {
    command: `pnpm exec next start --hostname 127.0.0.1 --port ${port}`,
    url: baseURL,
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
