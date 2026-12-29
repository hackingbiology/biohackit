// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { RequireSignIn } from "@/components/RequireSignIn";

// This is where users without a username are sent, so it must not send them back.
export default function Layout({ children }: { children: React.ReactNode }) {
  return <RequireSignIn allowMissingUsername>{children}</RequireSignIn>;
}
