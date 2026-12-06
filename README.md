# monograph

[![CI](https://github.com/worldwise001/monograph/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/worldwise001/monograph/actions/workflows/ci.yml?query=branch%3Amain)
[![Coverage](https://raw.githubusercontent.com/worldwise001/monograph/python-coverage-comment-action-data/badge.svg)](https://github.com/worldwise001/monograph/tree/python-coverage-comment-action-data)
[![CodeQL](https://github.com/worldwise001/monograph/actions/workflows/codeql-analysis.yml/badge.svg?branch=main)](https://github.com/worldwise001/monograph/actions/workflows/codeql-analysis.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](pyproject.toml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License](https://img.shields.io/github/license/worldwise001/monograph)](LICENSE)

Monograph finds relationships between research papers. Drop PDFs into a library; monograph parses each
one with [paperminer](https://github.com/worldwise001/paperminer) (title, authors, abstract, sections,
bibliography) and links them through their references:

- **Direct citations.** Paper B's bibliography contains paper A, and both are in your library.
- **Shared references.** Papers A and B both cite the same outside work. The more they share, the more
  closely related they are (this is *bibliographic coupling*).

References are matched by DOI first, then by normalised title. Each paper page lists related papers,
ranked by those links. The graph view draws the whole library, together with the outside works several
papers cite. A search page queries [CrossRef](https://www.crossref.org/) for published work from the
publishers you configure (ACM and IEEE by default).

Everything runs locally. The library is a SQLite database plus a folder of the PDFs.

## Quick start

```bash
uv sync
(cd web && npm ci && npm run build)   # optional: the web UI (Node 22, see .nvmrc)
uv run monograph import ~/papers/     # add PDFs from files or folders
uv run monograph serve                # http://127.0.0.1:8000, API docs at /docs
```

Without a built frontend, `serve` still provides the API and its interactive docs at `/docs`.

## Configuration

Settings come from environment variables, or from a `.env` file in the working directory:

| Variable | Default | Meaning |
| --- | --- | --- |
| `MONOGRAPH_DATA_DIR` | `data` | Where the database (`monograph.db`) and PDFs (`pdfs/`) live |
| `MONOGRAPH_FRONTEND_DIR` | `web/dist` | Built web UI to serve |
| `MONOGRAPH_CONTACT_EMAIL` | *(empty)* | Sent to CrossRef to join its [polite pool](https://api.crossref.org/swagger-ui/index.html) |
| `MONOGRAPH_CROSSREF_MEMBERS` | `[320, 263]` | CrossRef member ids to search (ACM, IEEE); `[]` for all publishers |

## API

| Method | Path | |
| --- | --- | --- |
| `GET` | `/api/papers` | List the library, newest first |
| `POST` | `/api/papers` | Upload a PDF (`multipart/form-data`, field `file`). 201 when new, 200 when already stored |
| `GET` | `/api/papers/{id}` | One paper: metadata, sections and references (each with `matched_paper_id`) |
| `DELETE` | `/api/papers/{id}` | Remove a paper and its PDF |
| `GET` | `/api/papers/{id}/pdf` | The stored PDF |
| `GET` | `/api/papers/{id}/related` | Related library papers, best first |
| `GET` | `/api/graph?min_shared=2` | Citation graph: papers, plus outside works cited by at least `min_shared` papers |
| `GET` | `/api/search?q=…&sort=relevance\|published\|citations` | CrossRef search |

## How it works

```
PDF ─► paperminer ─► papers + references (SQLite) ─► matching ─► graph / related ranking
                                                   (DOI, title)
```

- `src/monograph/library.py` stores PDFs by SHA-256, parses them, and records the paper's own DOI when
  it is printed on the first page (DOIs in the bibliography are skipped).
- `src/monograph/matching.py` computes a match key for every reference and paper. It relinks the whole
  library whenever a paper is added or removed, so the links are correct whatever order papers arrive in.
- `src/monograph/graph.py` builds the citation graph and the related ranking (each shared reference
  counts 1, a direct citation in either direction counts 3).
- `web/` holds the React + TypeScript UI (Vite). `npm run dev` proxies `/api` to a running `monograph serve`.

Parsing quality is whatever paperminer achieves on a layout. Two-column conference and journal papers
work well. Scanned PDFs have no text layer and yield nothing.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Contributors

| Name | Username |
| --- | --- |
| Sarah Harvey | [worldwise001](https://github.com/worldwise001) |
| Emil Harvey | [emil-h-harvey](https://github.com/emil-h-harvey) |
