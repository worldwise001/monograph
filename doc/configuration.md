# Configuration

Settings come from environment variables, or from a `.env` file in the working directory. They are
defined in [`config.py`](../src/monograph/config.py).

| Variable | Default | Meaning |
| --- | --- | --- |
| `MONOGRAPH_DATA_DIR` | `data` | Holds the database (`monograph.db`) and the PDFs (`pdfs/`) |
| `MONOGRAPH_FRONTEND_DIR` | `web/dist` | Built web UI to serve at `/`. Ignored when it does not exist |
| `MONOGRAPH_CONTACT_EMAIL` | *(empty)* | Sent to CrossRef to join its [polite pool](https://api.crossref.org/swagger-ui/index.html). Leave empty to stay anonymous |
| `MONOGRAPH_CROSSREF_MEMBERS` | `[320, 263]` | CrossRef member ids to search (ACM, IEEE). Use `[]` for all publishers |
| `MONOGRAPH_CROSSREF_URL` | `https://api.crossref.org` | Base URL of the CrossRef REST API |

Relative paths are resolved against the working directory.

## Server options

`monograph serve` binds `127.0.0.1:8000` by default. Change it with `--host` and `--port`. `--reload`
restarts the server on code changes, for development.
