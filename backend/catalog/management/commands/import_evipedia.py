# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""`manage.py import_evipedia [--dir PATH] [--accept-withdrawals]` (E01, design 3)."""

from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from catalog.importer import ImportRefusedError, import_release, read_files

BASE_URL = "https://evipedia.ai/"
FILES = ("evipedia-corpus.jsonl", "reviews.json", "categories.json")
MAX_BYTES = 500_000_000
USER_AGENT = "biohackit-catalog/1 (+https://biohack.it)"


def fetch(name: str) -> bytes:
    request = Request(BASE_URL + name, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=120) as response:  # noqa: S310  # fixed https address
        data: bytes = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise CommandError(f"{name} is larger than {MAX_BYTES} bytes")
    return data


class Command(BaseCommand):
    help = "Import the reviews Evipedia publishes (CC BY 4.0) as one dated release."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--dir", help=f"read {', '.join(FILES)} from this folder")
        parser.add_argument(
            "--accept-withdrawals",
            action="store_true",
            help="accept a file in which many known entries are missing",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        folder = options["dir"]
        try:
            corpus, index, categories = (
                (Path(folder) / name).read_bytes() if folder else fetch(name)
                for name in FILES
            )
            report = import_release(
                read_files(corpus, index, categories),
                timezone.now(),
                accept_withdrawals=options["accept_withdrawals"],
            )
        except (ImportRefusedError, OSError) as exc:
            raise CommandError(f"nothing was written: {exc}") from exc
        if report.release is None:
            self.stdout.write("same content as the last release: nothing to write")
            return
        for key, value in sorted(report.counts.items()):
            self.stdout.write(f"{key}: {value}")
        self.stdout.write(str(report.markers))
        for label, slugs in (
            ("shape not recognised", report.release.unknown_shape),
            ("kind unknown", report.release.unknown_kind),
        ):
            self.stdout.write(f"{label}: {len(slugs)} {' '.join(slugs)}".rstrip())
