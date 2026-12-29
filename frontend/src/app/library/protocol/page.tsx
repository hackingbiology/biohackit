// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { PublicProtocolDetail } from "@/components/PublicProtocolDetail";

// One static page for every published protocol; the view reads ?id= after hydration (Q2545).
export default function LibraryProtocolPage() {
  return <PublicProtocolDetail />;
}
