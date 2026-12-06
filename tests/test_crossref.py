"""Tests for the CrossRef client, against a mock transport."""

import json
from typing import Any

import httpx
import pytest

from monograph.crossref import search, to_work

ITEM = {
    "DOI": "10.1145/1",
    "title": ["A Paper"],
    "author": [{"given": "Ada", "family": "Lovelace"}, {"name": "The Consortium"}, {}],
    "published": {"date-parts": [[2019, 5]]},
    "container-title": ["Proc. Things"],
    "URL": "https://doi.org/10.1145/1",
    "is-referenced-by-count": 7,
}


def test_to_work() -> None:
    work = to_work(ITEM)
    assert (work.title, work.authors, work.year, work.venue, work.citations) == (
        "A Paper",
        ["Ada Lovelace", "The Consortium"],
        2019,
        "Proc. Things",
        7,
    )
    bare = to_work({"DOI": "10.1/x", "issued": {"date-parts": [[None]]}})
    assert (bare.title, bare.year, bare.venue, bare.url, bare.citations) == ("", None, None, None, 0)
    assert to_work({"DOI": "d", "issued": {"date-parts": [[1999]]}}).year == 1999


def _client(handler: Any) -> httpx.Client:
    return httpx.Client(base_url="https://api.test", transport=httpx.MockTransport(handler))


def test_search_builds_query() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(dict(request.url.params))
        return httpx.Response(200, json={"message": {"items": [ITEM], "total-results": 42}})

    result = search(_client(handler), "widgets", [320, 263], sort="citations", limit=500, mailto="me@example.org")
    assert result.total == 42 and result.items[0].doi == "10.1145/1"
    assert seen["filter"] == "member:320,member:263" and seen["rows"] == "100"
    assert seen["sort"] == "is-referenced-by-count" and seen["mailto"] == "me@example.org"

    seen.clear()
    search(_client(handler), "widgets", [])
    assert "filter" not in seen and "mailto" not in seen


def test_search_errors() -> None:
    with pytest.raises(ValueError, match="unknown sort"):
        search(_client(lambda request: httpx.Response(200)), "q", [], sort="random")
    with pytest.raises(httpx.HTTPStatusError):
        search(_client(lambda request: httpx.Response(503, text=json.dumps({}))), "q", [])
