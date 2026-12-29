# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Portability gate (OpenSpec x04-self-contained-runtime, scenario "Portability gate").

Standard library only. Checks, from the repository root:

1. Backend Python files (backend/**/*.py, except .venv) do not import `django.contrib.postgres`
   and do not reference `RunSQL`, except in `backend/terminology/search_backends/` and in the
   fixed ALLOWLIST of historical migrations. Files are parsed with `ast`, so docstrings,
   comments and strings never trigger it.
2. No dependency file declares a package whose name contains "timescale".
3. docker-compose.yml and docker-compose.staging.yml have no service outside the baseline in
   `compose_services.json`. The baseline may only shrink.
4. With a base ref (`--base REF`), the baseline and `allowlist.json` must be subsets of the
   versions at the merge base with REF: neither may grow.

Usage: check.py [root] [--base REF]

Output: one `path:line: reason` per violation. Exit codes: 0 clean, 1 violations,
2 the repository root or a scanned file cannot be read (the gate never passes silently).
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterator, Sequence
from pathlib import Path

ADAPTER_DIR = "backend/terminology/search_backends"
COMPOSE_FILES = ("docker-compose.yml", "docker-compose.staging.yml")
HERE = Path(__file__).resolve().parent
BASELINE = HERE / "compose_services.json"
# Historical migrations that still use PostgreSQL features. This list may only shrink.
ALLOWLIST_PATH = HERE / "allowlist.json"
PG_MODULE = "django.contrib.postgres"
NODE_DEP_KEYS = (
    "dependencies",
    "devDependencies",
    "optionalDependencies",
    "peerDependencies",
)
NAME_RE = re.compile(r"[A-Za-z0-9._-]+")
SERVICE_RE = re.compile(r"^  ([A-Za-z0-9._-]+):\s*(#.*)?$")


class GateError(Exception):
    """The gate could not read something it must check."""


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise GateError(f"{path}: cannot be read: {exc}") from exc


def _is_pg(module: str) -> bool:
    return module == PG_MODULE or module.startswith(PG_MODULE + ".")


def _node_reasons(node: ast.AST) -> Iterator[str]:
    if isinstance(node, ast.Import):
        for alias in node.names:
            if _is_pg(alias.name):
                yield f"imports {alias.name}"
    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        if node.level == 0 and _is_pg(module):
            yield f"imports from {module}"
        elif node.level == 0:
            for alias in node.names:
                if _is_pg(f"{module}.{alias.name}"):
                    yield f"imports {module}.{alias.name}"
        if any(alias.name == "RunSQL" for alias in node.names):
            yield "imports RunSQL"
    else:
        name = node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")
        if name == "RunSQL":
            yield "uses RunSQL"


def load_allowlist(path: Path = ALLOWLIST_PATH) -> frozenset[str]:
    try:
        data = json.loads(_read(path))
    except json.JSONDecodeError as exc:
        raise GateError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        raise GateError(f"{path}: must be a JSON list of paths")
    return frozenset(data)


def scan_python(root: Path, allowlist: frozenset[str]) -> list[str]:
    backend = root / "backend"
    if not backend.is_dir():
        raise GateError(f"{backend}: not a directory")
    out: list[str] = []
    for path in sorted(backend.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        if ".venv" in path.relative_to(backend).parts:
            continue
        if rel in allowlist or rel.startswith(ADAPTER_DIR + "/"):
            continue
        try:
            tree = ast.parse(_read(path), filename=rel)
        except SyntaxError as exc:
            raise GateError(f"{rel}: cannot be parsed: {exc}") from exc
        for node in ast.walk(tree):
            for reason in _node_reasons(node):
                line = getattr(node, "lineno", 0)
                out.append(f"{rel}:{line}: {reason} outside the search adapter")
    return out


def _toml_names(text: str, rel: str) -> list[str]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise GateError(f"{rel}: invalid TOML: {exc}") from exc
    specs: list[str] = []
    project = data.get("project", {})
    specs += project.get("dependencies", [])
    for group in project.get("optional-dependencies", {}).values():
        specs += group
    for group in data.get("dependency-groups", {}).values():
        specs += [s for s in group if isinstance(s, str)]
    names = [m.group(0) for s in specs if (m := NAME_RE.match(s.strip()))]
    names += [p["name"] for p in data.get("package", []) if "name" in p]
    return names


def _json_names(text: str, rel: str) -> list[str]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GateError(f"{rel}: invalid JSON: {exc}") from exc
    return [name for key in NODE_DEP_KEYS for name in data.get(key, {})]


def _txt_names(text: str) -> list[str]:
    lines = (line.split("#", 1)[0].strip() for line in text.splitlines())
    return [m.group(0) for line in lines if (m := NAME_RE.match(line))]


def scan_dependencies(root: Path) -> list[str]:
    required = [root / "backend/pyproject.toml", root / "frontend/package.json"]
    optional = [
        root / "backend/uv.lock",
        *sorted((root / "backend").glob("requirements*.txt")),
    ]
    out: list[str] = []
    for path in [*required, *optional]:
        if not path.exists():
            if path in required:
                raise GateError(f"{path}: missing")
            continue
        rel = path.relative_to(root).as_posix()
        text = _read(path)
        if path.suffix in (".toml", ".lock"):
            names = _toml_names(text, rel)
        elif path.suffix == ".json":
            names = _json_names(text, rel)
        else:
            names = _txt_names(text)
        out += [
            f"{rel}:1: declares {n}, a TimescaleDB dependency"
            for n in names
            if "timescale" in n.lower()
        ]
    return out


def compose_services(text: str) -> set[str]:
    services: set[str] = set()
    inside = False
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if re.match(r"^\S", line):
            inside = line.startswith("services:")
            continue
        if inside and (m := SERVICE_RE.match(line)):
            services.add(m.group(1))
    return services


def scan_compose(root: Path, baseline_path: Path = BASELINE) -> list[str]:
    try:
        baseline = json.loads(_read(baseline_path))
    except json.JSONDecodeError as exc:
        raise GateError(f"{baseline_path}: invalid JSON: {exc}") from exc
    out: list[str] = []
    for name in COMPOSE_FILES:
        path = root / name
        if not path.exists():
            continue
        allowed = set(baseline.get(name, []))
        for svc in sorted(compose_services(_read(path)) - allowed):
            out.append(f"{name}:1: new service {svc!r} is not in the baseline")
    return out


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise GateError(f"git {args[0]} could not run: {exc}") from exc


def _base_json(root: Path, base: str, path: Path) -> object | None:
    """JSON of `path` at the merge base with `base`; None if it did not exist there."""
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise GateError(f"{path}: is outside the repository {root}") from exc
    merge_base = _git(root, "merge-base", base, "HEAD")
    if merge_base.returncode != 0:
        raise GateError(f"no merge base with {base}: {merge_base.stderr.strip()}")
    commit = merge_base.stdout.strip()
    listed = _git(root, "ls-tree", "--name-only", commit, "--", rel)
    if listed.returncode != 0:
        raise GateError(f"git ls-tree failed: {listed.stderr.strip()}")
    if not listed.stdout.strip():
        return None
    shown = _git(root, "show", f"{commit}:{rel}")
    if shown.returncode != 0:
        raise GateError(f"git show failed: {shown.stderr.strip()}")
    try:
        return json.loads(shown.stdout)
    except json.JSONDecodeError as exc:
        raise GateError(f"{rel} at {base}: invalid JSON: {exc}") from exc


def scan_growth(
    root: Path, base: str, baseline_path: Path, allowlist_path: Path
) -> list[str]:
    """Entries of the allowlist or compose baseline that the merge base does not have."""
    out: list[str] = []
    old_list = _base_json(root, base, allowlist_path)
    if isinstance(old_list, list):
        out += [
            f"{allowlist_path.name}:1: {p!r} was added to the allowlist, "
            "which may only shrink"
            for p in sorted(load_allowlist(allowlist_path) - set(old_list))
        ]
    old_base = _base_json(root, base, baseline_path)
    if isinstance(old_base, dict):
        try:
            now = json.loads(_read(baseline_path))
        except json.JSONDecodeError as exc:
            raise GateError(f"{baseline_path}: invalid JSON: {exc}") from exc
        for name, services in sorted(now.items()):
            out += [
                f"{baseline_path.name}:1: service {s!r} was added to the baseline of "
                f"{name}, which may only shrink"
                for s in sorted(set(services) - set(old_base.get(name, [])))
            ]
    return out


def check(
    root: Path,
    baseline_path: Path = BASELINE,
    allowlist_path: Path = ALLOWLIST_PATH,
    base: str | None = None,
) -> list[str]:
    if not root.is_dir():
        raise GateError(f"{root}: repository root not found")
    out = (
        scan_python(root, load_allowlist(allowlist_path))
        + scan_dependencies(root)
        + scan_compose(root, baseline_path)
    )
    if base is not None:
        out += scan_growth(root, base, baseline_path, allowlist_path)
    return out


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    base: str | None = None
    if "--base" in args:
        i = args.index("--base")
        if i + 1 >= len(args):
            print("portability: --base needs a ref", file=sys.stderr)
            return 2
        base = args[i + 1]
        del args[i : i + 2]
    root = Path(args[0]) if args else Path(__file__).resolve().parents[2]
    try:
        violations = check(root, base=base)
    except GateError as exc:
        print(f"portability: cannot run: {exc}", file=sys.stderr)
        return 2
    for line in violations:
        print(line)
    if violations:
        print(f"portability: {len(violations)} violation(s)", file=sys.stderr)
        return 1
    print("portability: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
