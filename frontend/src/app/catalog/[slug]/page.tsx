// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { Suspense } from "react";
import { CatalogEntry } from "@/components/CatalogEntry";

// One placeholder shell is pre-rendered; the view reads the real slug and the version from the address.
export function generateStaticParams(): { slug: string }[] {
  return [{ slug: "shell" }];
}

export default function CatalogEntryPage() {
  return (
    <Suspense>
      <CatalogEntry />
    </Suspense>
  );
}
