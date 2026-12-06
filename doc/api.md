# API

All endpoints are under `/api` and return JSON unless noted. A running server has interactive docs
with full request and response schemas at `/docs`. The routes are defined in
[`api.py`](../src/monograph/api.py).

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/api/papers` | The library, newest first |
| `POST` | `/api/papers` | Upload a PDF (`multipart/form-data`, field `file`). 201 when new, 200 when already stored, 415 when not a PDF |
| `GET` | `/api/papers/{id}` | One paper: metadata, sections and references. Each reference has `matched_paper_id` when it cites a library paper |
| `DELETE` | `/api/papers/{id}` | Remove a paper and its PDF. Returns 204 |
| `GET` | `/api/papers/{id}/pdf` | The stored PDF (`application/pdf`) |
| `GET` | `/api/papers/{id}/related` | Related library papers, best first |
| `GET` | `/api/graph` | The citation graph |
| `GET` | `/api/search` | CrossRef search |

An unknown paper id returns 404.

## Query parameters

`GET /api/graph`

| Parameter | Default | Meaning |
| --- | --- | --- |
| `min_shared` | `2` | Outside works appear when at least this many library papers cite them. Minimum 1 |

`GET /api/search`

| Parameter | Default | Meaning |
| --- | --- | --- |
| `q` | *(required)* | Search text |
| `sort` | `relevance` | `relevance`, `published` or `citations`. Anything else returns 422 |
| `limit` | `20` | Maximum results, 1 to 100 |

Search returns 502 when the CrossRef request fails.
