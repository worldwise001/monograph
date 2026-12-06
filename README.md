# monograph

[![CI](https://github.com/worldwise001/monograph/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/worldwise001/monograph/actions/workflows/ci.yml?query=branch%3Amain)
[![Coverage](https://raw.githubusercontent.com/worldwise001/monograph/python-coverage-comment-action-data/badge.svg)](https://github.com/worldwise001/monograph/tree/python-coverage-comment-action-data)
[![CodeQL](https://github.com/worldwise001/monograph/actions/workflows/codeql-analysis.yml/badge.svg?branch=main)](https://github.com/worldwise001/monograph/actions/workflows/codeql-analysis.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](pyproject.toml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License](https://img.shields.io/github/license/worldwise001/monograph)](LICENSE)

Monograph finds relationships between research papers. Add PDFs to a library. Monograph parses each
one with [paperminer](https://github.com/worldwise001/paperminer) and links papers through their
references:

- **Direct citations.** Paper B's bibliography contains paper A, and both are in your library.
- **Shared references.** Papers A and B cite the same outside work. The more they share, the more
  closely related they are (*bibliographic coupling*).

> [!WARNING]
> **Experimental, and written almost entirely by an AI (Claude) under human direction.** It has unit tests, but it hasn't had a careful human review, and the paper linking hasn't been tried on a real set of papers that cite each other. Parsed references and the links built from them are guesses, so check anything important against the source papers. Read the code before pointing it at anything you care about, and don't expose it to the internet.

Each paper page lists related papers, ranked by those links. The graph view draws the whole library
with the outside works that several papers cite. A search page queries
[CrossRef](https://www.crossref.org/) for published work, from ACM and IEEE by default.

Everything runs locally. The library is a SQLite database plus a folder of PDFs.

## Quick start

```bash
uv sync
(cd web && npm ci && npm run build)   # optional: the web UI (Node 22, see .nvmrc)
uv run monograph import ~/papers/     # add PDFs from files or folders
uv run monograph serve                # http://127.0.0.1:8000, API docs at /docs
```

Without a built frontend, `serve` still provides the API and its interactive docs at `/docs`.

## Documentation

- [Configuration](doc/configuration.md): environment variables and the data directory.
- [API](doc/api.md): the REST endpoints.
- [How it works](doc/how-it-works.md): storage, reference matching and ranking.
- [CONTRIBUTING.md](CONTRIBUTING.md): setup, checks and conventions.

## Contributors

| Name | Username |
| --- | --- |
| Sarah Harvey | [worldwise001](https://github.com/worldwise001) |
| Emil Harvey | [emil-h-harvey](https://github.com/emil-h-harvey) |
