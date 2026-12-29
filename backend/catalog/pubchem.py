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

`Client`, with the pauses and the repeated tries, is used by wikidata.py too.
"""

import json
import re
import time
from abc import ABC, abstractmethod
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
MAX_WAIT = 120  # seconds; a service that asks for a longer pause ends the run
RETRY_STATUS = {429, 500, 502, 503, 504}
# Replies about the service or about us, not about the name that was asked.
UNAVAILABLE_STATUS = RETRY_STATUS | {301, 302, 303, 307, 308, 401, 403}


class LookupFailedError(Exception):
    """The service gave no usable answer. This is not "not found"."""


class ServiceUnavailableError(LookupFailedError):
    """No connection, or a reply that any other name would get too."""


class AskedToWaitError(ServiceUnavailableError):
    """The service asks for a pause we do not make: ask nothing more in this run."""


@dataclass(frozen=True)
class Reply:
    status: int
    body: bytes
    throttling: str = ""
    retry_after: str = ""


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
        retry_after = response.headers.get("Retry-After", "")
        return Reply(response.status, body, throttling, retry_after)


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


def _asked_pause(reply: Reply | None) -> int:
    """Seconds the service asks us to wait (Retry-After); 0 when it does not say."""
    if reply is None or not reply.retry_after:
        return 0
    text = reply.retry_after.strip()
    if text.isascii() and text.isdigit() and int(text[:9]) <= MAX_WAIT:
        return int(text)
    raise AskedToWaitError(f"status {reply.status}, asks to wait: {text[:40]}")


class Client[Answer](ABC):
    """One request at a time, a pause before each, and a bounded number of tries."""

    min_interval = MIN_INTERVAL

    def __init__(
        self,
        fetch: Callable[[str], Reply] = fetch,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._fetch = fetch
        self._sleep = sleep

    @abstractmethod
    def read(self, reply: Reply) -> Answer:
        """The answer in a reply, or LookupFailedError."""

    def ask(self, url: str) -> Answer:
        for pause in RETRY_PAUSES:
            reply = self._request(url)
            if reply is not None and reply.status not in RETRY_STATUS:
                return self.read(reply)
            self._sleep(max(pause, _asked_pause(reply)))
        reply = self._request(url)
        if reply is None:
            raise ServiceUnavailableError("no connection")
        if reply.status in RETRY_STATUS and reply.retry_after:
            raise AskedToWaitError(f"status {reply.status}, asks to wait again")
        return self.read(reply)

    def _request(self, url: str) -> Reply | None:
        self._sleep(self.min_interval)
        try:
            reply = self._fetch(url)
        except (OSError, HTTPException):
            return None
        if re.search(r"\b(Red|Black)\b", reply.throttling):
            self._sleep(BUSY_PAUSE)
        return reply


class PubChem(Client[list[int]]):
    def read(self, reply: Reply) -> list[int]:
        return read_cids(reply)
