"""Tests for the HTTP API and frontend serving."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from monograph.api import create_app
from monograph.config import Settings
from tests.conftest import TITLES

CROSSREF_ITEM = {"DOI": "10.1145/1", "title": ["A Paper"], "is-referenced-by-count": 3}


def _crossref(request: httpx.Request) -> httpx.Response:
    if request.url.params["query.bibliographic"] == "boom":
        return httpx.Response(500)
    return httpx.Response(200, json={"message": {"items": [CROSSREF_ITEM], "total-results": 1}})


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    crossref = httpx.Client(base_url="https://api.test", transport=httpx.MockTransport(_crossref))
    with TestClient(create_app(settings, crossref)) as test_client:
        yield test_client


def _upload(client: TestClient, path: Path) -> Any:
    return client.post("/api/papers", files={"file": (path.name, path.read_bytes(), "application/pdf")})


def test_paper_lifecycle(client: TestClient, pdfs: dict[str, Path]) -> None:
    created = _upload(client, pdfs["a"])
    assert created.status_code == 201
    paper = created.json()
    assert paper["title"] == TITLES["a"] and paper["reference_count"] == 3
    assert paper["sections"][0]["heading"] == "Introduction"
    assert _upload(client, pdfs["a"]).status_code == 200

    b = _upload(client, pdfs["b"]).json()
    assert b["references"][0]["matched_paper_id"] == paper["id"]
    listed = client.get("/api/papers").json()
    assert [item["id"] for item in listed] == [b["id"], paper["id"]]
    assert client.get(f"/api/papers/{paper['id']}").json()["doi"] == "10.5555/widget.found.2020"

    pdf = client.get(f"/api/papers/{paper['id']}/pdf")
    assert pdf.headers["content-type"] == "application/pdf" and pdf.content == pdfs["a"].read_bytes()

    related = client.get(f"/api/papers/{paper['id']}/related").json()
    assert [(item["paper"]["id"], item["shared"], item["cited_by"], item["score"]) for item in related] == [
        (b["id"], 2, True, 5)
    ]
    graph = client.get("/api/graph").json()
    assert len(graph["nodes"]) == 4 and len(graph["edges"]) == 5
    assert len(client.get("/api/graph", params={"min_shared": 1}).json()["nodes"]) == 5  # + sprockets

    assert client.delete(f"/api/papers/{paper['id']}").status_code == 204
    assert client.delete(f"/api/papers/{paper['id']}").status_code == 404


def test_errors(client: TestClient) -> None:
    for path in ("/api/papers/99", "/api/papers/99/pdf", "/api/papers/99/related"):
        assert client.get(path).status_code == 404
    bad = client.post("/api/papers", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert bad.status_code == 415
    assert client.get("/api/graph", params={"min_shared": 0}).status_code == 422


def test_search(client: TestClient) -> None:
    found = client.get("/api/search", params={"q": "widgets", "sort": "citations"})
    assert found.status_code == 200 and found.json()["items"][0]["doi"] == "10.1145/1"
    assert client.get("/api/search", params={"q": "widgets", "sort": "random"}).status_code == 422
    assert client.get("/api/search", params={"q": "boom"}).status_code == 502
    assert client.get("/api/search").status_code == 422


def test_frontend(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>shell</html>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("secret")
    settings = Settings(data_dir=tmp_path / "data", frontend_dir=dist)
    with TestClient(create_app(settings)) as client:
        assert client.get("/").text == "<html>shell</html>"
        assert client.get("/assets/app.js").text == "console.log(1)"
        assert client.get("/papers/3").text == "<html>shell</html>"
        assert client.get("/..%2Fsecret.txt").text == "<html>shell</html>"
        assert client.get("/api/nothing").status_code == 404
        assert client.get("/api/papers").json() == []


def test_no_frontend(client: TestClient) -> None:
    assert client.get("/").status_code == 404
