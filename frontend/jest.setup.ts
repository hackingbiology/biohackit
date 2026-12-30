// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import "@testing-library/jest-dom";
import { configure } from "@testing-library/react";

// How long findBy… and waitFor wait: the default 1 s is too short on a loaded machine.
// Below testTimeout (jest.config.js), so a missing element is still named in the failure.
configure({ asyncUtilTimeout: 10000 });
