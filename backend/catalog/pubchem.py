# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Name to compound identifiers (CIDs) on PubChem PUG REST (E01, design 4).

Read on 2026-12-29 at https://pubchem.ncbi.nlm.nih.gov/docs/: "not make more than 5
requests per second" and 30 seconds per request (programmatic-access), the codes 404
PUGREST.NotFound and 503 PUGREST.ServerBusy (pug-rest), and the header
X-Throttling-Control (dynamic-request-throttling). Only the identifiers are read; no
synonym or description is requested.
"""

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

# The name goes in the query, so that "/" and other characters cannot change the path.
LOOKUP_URL = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/cids/JSON?name="
USER_AGENT = "catalog-name-lookup/1"
TIMEOUT = 35  # seconds; the server gives up after 30
MAX_BYTES = 1_000_000
MIN_INTERVAL = 0.5  # seconds before each request: at most 2 per second
RETRY_PAUSES = (5, 30, 60)  # seconds
BUSY_PAUSE = 60  # seconds, when the server says that we are near its limit
RETRY_STATUS = {429, 500, 502, 503, 504}
# Replies about the service or about us, not about the name that was asked.
UNAVAILABLE_STATUS = RETRY_STATUS | {301, 302, 303, 307, 308, 401, 403}


class LookupFailedError(Exception):
    """PubChem gave no usable answer. This is not "not found"."""


class ServiceUnavailableError(LookupFailedError):
    """No connection, or a reply that any other name would get too."""


@dataclass(frozen=True)
class Reply:
    status: int
    body: bytes
    throttling: str = ""


def address(name: str) -> str:
    return LOOKUP_URL + quote(name, safe="")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def fetch(url: str) -> Reply:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        response = build_opener(_NoRedirect).open(request, timeout=TIMEOUT)
    except HTTPError as exc:
        response = exc
    with response:
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise LookupFailedError(f"an answer is larger than {MAX_BYTES} bytes")
        throttling = response.headers.get("X-Throttling-Control", "")
        return Reply(response.status, body, throttling)


def valid_cids(value: Any) -> bool:
    return isinstance(value, list) and all(type(v) is int and v > 0 for v in value)


def read_cids(reply: Reply) -> list[int]:
    """The identifiers, or an empty list only when PubChem itself says "not found"."""
    if reply.status in UNAVAILABLE_STATUS:
        raise ServiceUnavailableError(f"status {reply.status}")
    try:
        data = json.loads(reply.body)
        if reply.status == 404 and data["Fault"]["Code"] == "PUGREST.NotFound":
            return []
        if reply.status == 200:
            cids = data["IdentifierList"]["CID"]
            if cids and valid_cids(cids):
                return sorted(set(cids))
    except (ValueError, KeyError, TypeError) as exc:
        raise LookupFailedError(f"status {reply.status}, unreadable answer") from exc
    raise LookupFailedError(f"status {reply.status}, unexpected answer")


class PubChem:
    def __init__(
        self,
        fetch: Callable[[str], Reply] = fetch,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._fetch = fetch
        self._sleep = sleep

    def ask(self, url: str) -> list[int]:
        """One lookup, with a pause before each request and a bounded number of tries."""
        for pause in RETRY_PAUSES:
            reply = self._request(url)
            if reply is not None and reply.status not in RETRY_STATUS:
                return read_cids(reply)
            self._sleep(pause)
        reply = self._request(url)
        if reply is None:
            raise ServiceUnavailableError("no connection")
        return read_cids(reply)

    def _request(self, url: str) -> Reply | None:
        self._sleep(MIN_INTERVAL)
        try:
            reply = self._fetch(url)
        except (OSError, HTTPException):
            return None
        if re.search(r"\b(Red|Black)\b", reply.throttling):
            self._sleep(BUSY_PAUSE)
        return reply
