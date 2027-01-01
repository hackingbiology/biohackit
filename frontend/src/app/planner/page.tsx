// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { Metadata } from "next";
import { PlannerView } from "@/components/planner/PlannerView";

export const metadata: Metadata = { title: "Your planner — biohack.it" };

export default function PlannerPage() {
  return <PlannerView />;
}
