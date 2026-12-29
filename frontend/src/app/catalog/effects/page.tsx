// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { Metadata } from "next";
import { Suspense } from "react";
import { CatalogEffects } from "@/components/CatalogCross";

export const metadata: Metadata = { title: "Benefits and risks — biohack.it" };

// Readable by anyone. The search is in the address, read after hydration.
export default function CatalogEffectsPage() {
  return (
    <Suspense>
      <CatalogEffects />
    </Suspense>
  );
}
