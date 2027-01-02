// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { Metadata } from "next";
import { TakingList } from "@/components/TakingList";

export const metadata: Metadata = { title: "What I take — biohack.it" };

export default function TakingPage() {
  return <TakingList />;
}
