// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { PublicProtocolList } from "@/components/PublicProtocolList";

// Readable by anyone: no sign-in guard, the public API reads no session.
export default function LibraryPage() {
  return <PublicProtocolList />;
}
