// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import { LabReportView } from "@/components/LabReportView";

// The static export pre-renders one placeholder shell. Any report id is served
// this shell and the view reads the real id from the URL (x04 c2 adds the
// server fallback).
export function generateStaticParams(): { id: string }[] {
  return [{ id: "shell" }];
}

export default function LabReportPage() {
  return <LabReportView />;
}
