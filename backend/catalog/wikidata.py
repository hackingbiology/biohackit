# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""PubChem CID to the Wikidata items that hold it (E01, design 4).

Read on 2026-12-29. Properties, at https://www.wikidata.org/wiki/Property:P662 and so on:
P662 "PubChem CID" (one to nine digits), P652 "UNII", P267 "ATC code". Limits, at
https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual: 60 seconds of
processing each 60 seconds, 5 queries at once, 429 with Retry-After. The data are CC0
(https://www.wikidata.org/wiki/Wikidata:Licensing).

A request holds the CID and the properties, never a name.
"""

import json
import re
from typing import Any, TypedDict
from urllib.parse import urlencode

from substances.models import CodeSystem

from .pubchem import (
    UNAVAILABLE_STATUS,
    Client,
    LookupFailedError,
    Reply,
    ServiceUnavailableError,
    valid_cids,
)

QUERY_URL = "https://query.wikidata.org/sparql?"
ITEM_URL = "https://www.wikidata.org/wiki/"
ENTITY = "http://www.wikidata.org/entity/"
DIRECT = "http://www.wikidata.org/prop/direct/"
CODE_PROPERTIES = {DIRECT + "P652": CodeSystem.UNII, DIRECT + "P267": CodeSystem.ATC}
LABEL = "http://www.w3.org/2000/01/rdf-schema#label"
ALIAS = "http://www.w3.org/2004/02/skos/core#altLabel"
# "zh" and its variants; not zh-classical, zh-min-nan and zh-yue, which are other languages.
CHINESE = (
    "zh",
    "zh-cn",
    "zh-hans",
    "zh-hant",
    "zh-hk",
    "zh-mo",
    "zh-my",
    "zh-sg",
    "zh-tw",
)
# English and "mul" (the default for all languages) only confirm a name of a review.
LANGUAGES = ("en", "mul", "it", *CHINESE)
# "wdt:" gives the statements of the best rank, never a deprecated one. Each item found
# has at least the row of its CID, so that no row at all means no item.
QUERY = (
    "SELECT ?item ?property ?value WHERE { "
    '?item wdt:P662 "%d" . '
    "VALUES ?property { wdt:P662 wdt:P652 wdt:P267 rdfs:label skos:altLabel } "
    "?item ?property ?value . "
    "FILTER(lang(?value) IN (%s)) }"
)
CID_FORMAT = re.compile(r"[1-9][0-9]{0,8}")
ITEM_FORMAT = re.compile(r"Q[1-9][0-9]*")


class Name(TypedDict):
    language: str
    name: str


class Item(TypedDict):
    item: str
    cids: list[int]
    unii: list[str]
    atc: list[str]
    # Labels before aliases, in each language.
    names: list[Name]


def query_url(cid: int) -> str:
    languages = ", ".join(f'"{code}"' for code in ("", *LANGUAGES))
    return QUERY_URL + urlencode({"format": "json", "query": QUERY % (cid, languages)})


def item_url(item: Item) -> str:
    return ITEM_URL + item["item"]


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


def _is_item(row: Any) -> bool:
    return (
        isinstance(row, dict)
        and row.keys() == Item.__required_keys__
        and isinstance(row["item"], str)
        and ITEM_FORMAT.fullmatch(row["item"]) is not None
        and valid_cids(row["cids"])
        and all(
            isinstance(row[key], list) and all(_is_text(code) for code in row[key])
            for key in ("unii", "atc")
        )
        and isinstance(row["names"], list)
        and all(
            isinstance(name, dict)
            and name.keys() == Name.__required_keys__
            and name["language"] in LANGUAGES
            and _is_text(name["name"])
            for name in row["names"]
        )
    )


def valid_items(value: Any) -> bool:
    return isinstance(value, list) and all(_is_item(row) for row in value)


def _read_item(item: str, rows: set[tuple[str, str, str]]) -> Item:
    codes: dict[str, list[str]] = {CodeSystem.UNII: [], CodeSystem.ATC: []}
    cids: list[int] = []
    names: list[tuple[str, bool, str]] = []
    for kind, language, text in sorted(rows):
        if kind == DIRECT + "P662":
            cids.append(int(text))
        elif kind in CODE_PROPERTIES:
            codes[CODE_PROPERTIES[kind]].append(text)
        elif kind in (LABEL, ALIAS):
            names.append((language, kind == ALIAS, text))
        else:
            raise ValueError(f"unexpected property {kind}")
    return {
        "item": item,
        "cids": cids,
        "unii": codes[CodeSystem.UNII],
        "atc": codes[CodeSystem.ATC],
        "names": [{"language": code, "name": text} for code, _, text in sorted(names)],
    }


def read_items(reply: Reply) -> list[Item]:
    """The items that hold the CID; an empty list only when Wikidata says there is none."""
    if reply.status in UNAVAILABLE_STATUS:
        raise ServiceUnavailableError(f"status {reply.status}")
    if reply.status != 200:
        raise LookupFailedError(f"status {reply.status}, unexpected answer")
    found: dict[str, set[tuple[str, str, str]]] = {}
    try:
        for row in json.loads(reply.body)["results"]["bindings"]:
            value = row["value"]
            fact = row["property"]["value"], value.get("xml:lang", ""), value["value"]
            found.setdefault(row["item"]["value"], set()).add(fact)
        items = [
            _read_item(address.removeprefix(ENTITY), rows)
            for address, rows in sorted(found.items())
        ]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise LookupFailedError("status 200, unreadable answer") from exc
    if not valid_items(items):
        raise LookupFailedError("status 200, unexpected answer")
    return items


class Wikidata(Client[list[Item]]):
    min_interval = 1  # second: one query at a time, far below the limits

    def read(self, reply: Reply) -> list[Item]:
        return read_items(reply)
