# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read official drug labels and keep their plain text (M05 r1, MVP1 design 5 step 1).

Usage: python3 tools/reference/fetch_label.py ADDRESS [ADDRESS ...]

Each text goes to data/vendor/labels/, which git ignores, beside a .json file with its
address, document version, day, SHA-256 and licence. Standard library only. The one format
read is the label in XML of DailyMed (HL7 SPL). Anything else is reported as "not read",
which is not the same as "not found". Exit code 1 if an address was not read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.parsers import expat

LABELS = Path(__file__).resolve().parents[2] / "data" / "vendor" / "labels"
USER_AGENT = "label-reader/1"
MAX_BYTES = 10_000_000
CHUNK = 65_536
SOCKET_TIMEOUT = 30  # seconds without an answer
MAX_SECONDS = 120  # for one whole answer
PAUSE = 1.0  # seconds between two addresses

# One host for each reference area, with its licence or terms. What was read, and where:
# docs/research/m05-reference-data.md, "Licences and terms".
HOSTS = {
    "dailymed.nlm.nih.gov": (
        "unknown: the text is written by the company, and NLM guarantees the copyright "
        "status of no item (https://www.nlm.nih.gov/web_policies.html)"
    ),
    "www.ema.europa.eu": (
        "reproduction allowed if EMA is acknowledged; not for content of third parties "
        "(https://www.ema.europa.eu/en/about-us/about-website/legal-notice)"
    ),
    "www.nmpa.gov.cn": "unknown: the site was not read",
}

NAMESPACE = "urn:hl7-org:v3"
# Elements inside a sentence. Any other one begins a new line.
INLINE = frozenset({"content", "sub", "sup", "linkHtml", "renderMultiMedia"})
WORDS_IN = frozenset({"title", "text"})


class NotReadError(Exception):
    """The source gave no text that can be used."""


@dataclass(frozen=True)
class Label:
    text: str
    version: str


@dataclass(frozen=True)
class Stored:
    """The .json file beside a text."""

    url: str
    version: str
    retrieved_at: str
    sha256: str
    licence: str


type Opener = Callable[[str], bytes]


# --- the address and the answer --------------------------------------------------------- #


def check_address(url: str) -> str:
    """The host of an address that may be asked; otherwise NotReadError."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise NotReadError(f"not an address: {exc}") from exc
    if parts.scheme != "https":
        raise NotReadError("only https addresses are read")
    if parts.username is not None or parts.password is not None or port is not None:
        raise NotReadError("an address with a user or a port is refused")
    if parts.hostname not in HOSTS:
        raise NotReadError(f"host {parts.hostname!r} is not in the list")
    return parts.hostname


class _NoRedirect(HTTPRedirectHandler):
    """A redirect could leave the list of hosts: it becomes an HTTPError."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def read_limited(response: Any, clock: Callable[[], float] = time.monotonic) -> bytes:
    """The whole answer, or NotReadError when it is too large or too slow."""
    end = clock() + MAX_SECONDS
    body = bytearray()
    while chunk := response.read1(CHUNK):
        body += chunk
        if len(body) > MAX_BYTES:
            raise NotReadError(f"the answer is larger than {MAX_BYTES} bytes")
        if clock() > end:
            raise NotReadError(f"the answer took more than {MAX_SECONDS} seconds")
    return bytes(body)


def download(url: str) -> bytes:
    check_address(url)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with build_opener(_NoRedirect).open(request, timeout=SOCKET_TIMEOUT) as reply:
            return read_limited(reply)
    except HTTPError as exc:
        raise NotReadError(f"the server answered {exc.code}") from exc
    except (OSError, HTTPException) as exc:
        raise NotReadError(f"no answer: {exc}") from exc


# --- the text --------------------------------------------------------------------------- #


class _Reader:
    """Collects the words of a label. A document type declaration is refused, so no
    entity can be defined: neither one that grows nor one that reads a file."""

    def __init__(self) -> None:
        self.path: list[str] = []
        self.words = 0  # how many open elements hold words
        self.parts: list[str] = []
        self.top: dict[str, str] = {}  # values of the elements directly in the root

    def start(self, tag: str, attributes: dict[str, str]) -> None:
        namespace, _, name = tag.rpartition(" ")
        if not self.path and (namespace, name) != (NAMESPACE, "document"):
            raise NotReadError("the XML is not a drug label (HL7 SPL)")
        if len(self.path) == 1 and "value" in attributes:
            self.top.setdefault(name, attributes["value"])
        self.path.append(name)
        self.words += name in WORDS_IN
        self._mark(name, "^" if name == "sup" else "")

    def end(self, tag: str) -> None:
        name = self.path.pop()
        self._mark(name, "")
        self.words -= name in WORDS_IN

    def _mark(self, name: str, sign: str) -> None:
        """A raised figure gets a "^": "10" and a raised "3" must not read as 103."""
        if self.words:
            self.parts.append(sign if name in INLINE else "\n")

    def data(self, text: str) -> None:
        if self.words:
            # A line break inside the XML is only a space; ours begin a new block.
            self.parts.append(re.sub(r"\s", " ", text))

    def doctype(self, *_: Any) -> None:
        raise NotReadError("the XML has a document type declaration")


def _version(top: dict[str, str]) -> str:
    number, day = top.get("versionNumber"), top.get("effectiveTime", "")
    if not number or re.fullmatch(r"\d{8}", day) is None:
        raise NotReadError("the label does not state its version and its date")
    return f"{number}, effective {day[:4]}-{day[4:6]}-{day[6:]}"


def read_label(body: bytes) -> Label:
    """The plain text of a label in XML, one block for each line, and its version."""
    if body.lstrip().startswith(b"%PDF"):
        raise NotReadError("the document is a PDF, which this program does not read")
    reader = _Reader()
    parser = expat.ParserCreate(namespace_separator=" ")
    parser.StartElementHandler = reader.start
    parser.EndElementHandler = reader.end
    parser.CharacterDataHandler = reader.data
    parser.StartDoctypeDeclHandler = reader.doctype
    try:
        parser.Parse(body, True)
    except (expat.ExpatError, ValueError, LookupError) as exc:
        raise NotReadError(f"not well-formed XML: {exc}") from exc
    lines = (" ".join(line.split()) for line in "".join(reader.parts).split("\n"))
    text = "\n".join(line for line in lines if line)
    if not text:
        raise NotReadError("the label holds no text")
    return Label(text, _version(reader.top))


# --- the store -------------------------------------------------------------------------- #


def stored_name(url: str) -> str:
    """The name of the files of an address: readable, and different for each address."""
    readable = re.sub(r"[^a-z0-9]+", "-", url.removeprefix("https://").lower())
    return f"{readable.strip('-')[:100]}-{sha256(url.encode()).hexdigest()[:8]}"


def store(url: str, label: Label, day: date, folder: Path) -> Stored:
    encoded = label.text.encode("utf-8")
    stored = Stored(
        url=url,
        version=label.version,
        retrieved_at=day.isoformat(),
        sha256=sha256(encoded).hexdigest(),
        licence=HOSTS[check_address(url)],
    )
    folder.mkdir(parents=True, exist_ok=True)
    name = stored_name(url)
    (folder / f"{name}.txt").write_bytes(encoded)
    (folder / f"{name}.json").write_text(
        json.dumps(asdict(stored), indent=2) + "\n", encoding="utf-8"
    )
    return stored


def load(url: str, folder: Path) -> tuple[str, Stored] | None:
    """A text kept before, with its .json file; None if it is not there."""
    name = stored_name(url)
    try:
        text = (folder / f"{name}.txt").read_bytes().decode("utf-8")
        about = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    return text, Stored(**about)


def fetch(
    url: str, folder: Path = LABELS, opener: Opener = download, day: date | None = None
) -> Stored:
    check_address(url)
    label = read_label(opener(url))
    return store(url, label, day or datetime.now(UTC).date(), folder)


def main(argv: list[str] | None = None, opener: Opener = download) -> int:
    parser = argparse.ArgumentParser(description="Read official drug labels.")
    parser.add_argument("address", nargs="+")
    parser.add_argument("--folder", type=Path, default=LABELS)
    args = parser.parse_args(argv)
    failed = 0
    for number, url in enumerate(args.address):
        if number:
            time.sleep(PAUSE)
        try:
            stored = fetch(url, args.folder, opener)
        except NotReadError as exc:
            failed += 1
            print(f"not read: {url}: {exc}", file=sys.stderr)
            continue
        print(f"read: {url}: version {stored.version}, sha256 {stored.sha256}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
