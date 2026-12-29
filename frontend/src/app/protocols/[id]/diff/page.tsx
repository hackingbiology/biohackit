// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { ProtocolDiff } from "@/components/ProtocolDiff";

// One placeholder shell is pre-rendered; the view reads id, from and to from the URL.
export function generateStaticParams(): { id: string }[] {
  return [{ id: "shell" }];
}

export default function ProtocolDiffPage() {
  return <ProtocolDiff />;
}
