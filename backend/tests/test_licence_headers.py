# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Every source file carries the licence header (tools/licence/headers.py, #673)."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "licence" / "headers.py"
_spec = importlib.util.spec_from_file_location("licence_headers", SCRIPT)
assert _spec is not None and _spec.loader is not None
headers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(headers)


# scenario: foundations-architecture::license-header-present
def test_every_source_file_has_the_header() -> None:
    names = headers.source_files()
    assert "backend/manage.py" in names
    missing = [
        name
        for name in names
        if not headers.has_header(
            name, (headers.ROOT / name).read_text(encoding="utf-8")
        )
    ]
    assert missing == [], "run: python3 tools/licence/headers.py --fix"


def test_fix_replaces_an_old_header_and_keeps_the_shebang() -> None:
    old = (
        "#!/usr/bin/env python3\n"
        "# SPDX-License-Identifier: AGPL-3.0-or-later\n"
        "# Copyright (C) HackingBiology 2026 — https://biohack.it\n"
        "# A comment of the file.\n"
    )
    new = headers.with_header("a.py", old)
    assert new == (
        "#!/usr/bin/env python3\n"
        + headers.header("a.py")
        + "# A comment of the file.\n"
    )
    assert headers.with_header("a.py", new) == new
