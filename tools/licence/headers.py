# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Check that every source file starts with the project's licence header.

Usage: python3 tools/licence/headers.py [--fix]
The copyright holder is the Associazione Hacking Biology (Fabio, 2026-12-29, #673).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINES = (
    "SPDX-License-Identifier: AGPL-3.0-or-later",
    "biohack.it — open-source biohacking platform",
    "Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it",
    "Full license text: https://www.gnu.org/licenses/agpl-3.0.html",
)
PATTERNS = ("*.py", "*.sh", "*.ts", "*.tsx", "*.js", "*.mjs", "*.css", "*Dockerfile")
# Header lines written before the present wording.
_OLD = re.compile(
    r"^(#|//) (SPDX-License-Identifier: AGPL-3\.0-or-later"
    r"|biohack\.it — open-source biohacking platform"
    r"|Copyright \(C\) .*Hacking ?Biology.*"
    r"|Full license text: https://www\.gnu\.org/licenses/agpl-3\.0\.html)$"
)


def header(name: str) -> str:
    if name.endswith(".css"):
        return "/*\n" + "".join(f" * {line}\n" for line in LINES) + " */\n"
    mark = "//" if name.endswith((".ts", ".tsx", ".js", ".mjs")) else "#"
    return "".join(f"{mark} {line}\n" for line in LINES)


def split_shebang(text: str) -> tuple[str, str]:
    if text.startswith("#!"):
        first, _, rest = text.partition("\n")
        return first + "\n", rest
    return "", text


def has_header(name: str, text: str) -> bool:
    return split_shebang(text)[1].startswith(header(name))


def with_header(name: str, text: str) -> str:
    """Return the text with the present header; an older header is replaced."""
    if has_header(name, text):
        return text
    shebang, body = split_shebang(text)
    lines = body.splitlines(keepends=True)
    while lines and _OLD.match(lines[0].rstrip("\n")):
        lines.pop(0)
    return shebang + header(name) + "".join(lines)


def source_files() -> list[str]:
    """Files git tracks, plus new ones it does not ignore."""
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *PATTERNS],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    names = {name for name in out.split("\0") if name and (ROOT / name).is_file()}
    # An empty file (most __init__.py) holds nothing to license.
    return sorted(name for name in names if (ROOT / name).stat().st_size)


def main(argv: list[str]) -> int:
    missing = 0
    for name in source_files():
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        if has_header(name, text):
            continue
        missing += 1
        if "--fix" in argv:
            path.write_text(with_header(name, text), encoding="utf-8")
        print(("fixed: " if "--fix" in argv else "no licence header: ") + name)
    return 1 if missing and "--fix" not in argv else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
