"""Search CrossRef for published works, limited to the configured publishers (CrossRef members)."""

from typing import Any

import httpx
from pydantic import BaseModel

SORTS = {"relevance": "relevance", "published": "published", "citations": "is-referenced-by-count"}


class Work(BaseModel):
    """A CrossRef search hit, reduced to what the UI shows.

    Attributes:
        doi: The work's DOI.
        title: Its title.
        authors: Author names, "Given Family".
        year: Year of publication, if known.
        venue: Journal or proceedings title.
        url: Landing page.
        citations: CrossRef's "is-referenced-by" count.
    """

    doi: str
    title: str
    authors: list[str]
    year: int | None
    venue: str | None
    url: str | None
    citations: int


class SearchResult(BaseModel):
    """One page of CrossRef search results.

    Attributes:
        items: The works on this page.
        total: Total number of matches CrossRef reports.
    """

    items: list[Work]
    total: int


def _year(item: dict[str, Any]) -> int | None:
    """Pull the publication year out of a CrossRef work record.

    Args:
        item: A work record.

    Returns:
        The year, or None.
    """
    for field in ("published", "published-print", "published-online", "issued"):
        parts = item.get(field, {}).get("date-parts", [[None]])
        if parts and parts[0] and parts[0][0]:
            return int(parts[0][0])
    return None


def to_work(item: dict[str, Any]) -> Work:
    """Convert a CrossRef work record into a Work.

    Args:
        item: A work record from the ``/works`` endpoint.

    Returns:
        The simplified work.
    """
    authors = [
        " ".join(part for part in (author.get("given"), author.get("family")) if part) or author.get("name", "")
        for author in item.get("author", [])
    ]
    return Work(
        doi=item["DOI"],
        title=(item.get("title") or [""])[0],
        authors=[author for author in authors if author],
        year=_year(item),
        venue=(item.get("container-title") or [None])[0],
        url=item.get("URL"),
        citations=item.get("is-referenced-by-count", 0),
    )


def search(
    client: httpx.Client, query: str, members: list[int], sort: str = "relevance", limit: int = 20, mailto: str = ""
) -> SearchResult:
    """Search CrossRef works by bibliographic text.

    Error statuses from CrossRef propagate as ``httpx.HTTPStatusError``, transport failures as other
    ``httpx.HTTPError`` subclasses.

    Args:
        client: HTTP client whose base URL is the CrossRef API.
        query: Free text: title words, authors, venue.
        members: CrossRef member ids to restrict results to; empty for all publishers.
        sort: ``relevance``, ``published`` or ``citations``.
        limit: Results per page (1-100).
        mailto: Contact address for CrossRef's polite pool; empty to omit.

    Returns:
        The matching works and the total count.

    Raises:
        ValueError: For an unknown sort order.
    """
    if sort not in SORTS:
        raise ValueError(f"unknown sort {sort!r}; expected one of {sorted(SORTS)}")
    params: dict[str, str | int] = {
        "query.bibliographic": query,
        "rows": max(1, min(limit, 100)),
        "sort": SORTS[sort],
        "order": "desc",
        "select": "DOI,title,author,published,published-print,published-online,issued,container-title,URL,"
        "is-referenced-by-count",
    }
    if members:
        params["filter"] = ",".join(f"member:{member}" for member in members)
    if mailto:
        params["mailto"] = mailto
    response = client.get("/works", params=params)
    response.raise_for_status()
    message = response.json()["message"]
    return SearchResult(items=[to_work(item) for item in message["items"]], total=message["total-results"])
