// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { Metadata } from "next";
import { Suspense } from "react";
import { CatalogMarkers } from "@/components/CatalogCross";

export const metadata: Metadata = { title: "What to measure — biohack.it" };

// Readable by anyone. The search is in the address, read after hydration.
export default function CatalogMarkersPage() {
  return (
    <Suspense>
      <CatalogMarkers />
    </Suspense>
  );
}
