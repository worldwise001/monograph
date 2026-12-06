# Contributing to monograph

## Setup

```bash
uv sync                            # or `direnv allow`: .envrc uses `layout uv`
cd web && nvm use && npm ci        # Node 22
```

For live development run `uv run monograph serve --reload` and `cd web && npm run dev`. Vite proxies
`/api` to port 8000.

## Checks (all must pass before committing; CI runs the same set)

Backend:

```bash
uv run ruff check src/ tests/
uv run ruff format src/ tests/
uv run mypy                     # --strict, src/ and tests/
uv run pydoclint src/           # docstrings match signatures
uv run xenon --max-absolute B --max-modules B --max-average A src/monograph
uv run pytest                   # fails under 90% branch coverage
uvx semgrep@1.188.0 scan --config p/python --config p/javascript --config p/github-actions --metrics=off --error
```

Frontend (in `web/`):

```bash
npm run lint                    # typescript-eslint strict-type-checked, complexity <= 10
npm run typecheck
npm test                        # vitest; coverage thresholds in vite.config.ts
npm run build
```

## Conventions

- **Layout:** the Python package is in `src/monograph/`, with tests in `tests/` as `test_<module>.py`.
  The web UI is in `web/src/`, with tests next to the code as `*.test.ts(x)`.
- **Docstrings:** every public Python module, class and function has a Google-style docstring. It has
  `Args:`, `Returns:` / `Yields:` and `Raises:` sections. Types go in annotations, not in docstrings.
  ruff (`D`) and pydoclint enforce this. TypeScript exports get a `/** … */` comment.
- **Complexity:** keep functions small. That means McCabe ≤ 10 (ruff `C90`, eslint `complexity`) and
  radon rank B or better (xenon). Split a function rather than raising a limit.
- **Tests:** `tests/conftest.py` draws a three-paper library with reportlab, and the papers in it have
  known citation links. Never commit third-party papers. API tests mock CrossRef with
  `httpx.MockTransport`. Frontend tests stub `fetch`.
- **paperminer** is a git dependency (`[tool.uv.sources]`). Run `uv lock --upgrade-package paperminer` to
  pick up its latest `main`.
- **Semgrep:** Community Edition (no account) runs in CI on pushes to `main`, pull requests and weekly.
  Fix findings; if one is a false positive, add a narrowly scoped `nosemgrep: <rule-id>` with a reason.
- **Workflow actions:** every `uses:` stays pinned to a full commit SHA with a `# vX.Y.Z` comment
  (resolve it from the real tag with `git ls-remote`); Dependabot's github-actions group updates them.
- **Commits:** small and scoped by concern (backend, web, CI, docs). Each commit passes the checks.
