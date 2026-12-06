# How it works

```
PDF ─► paperminer ─► papers + references (SQLite) ─► matching ─► graph / related ranking
                                                   (DOI, title)
```

## Storage

[`library.py`](../src/monograph/library.py) stores each PDF under its SHA-256, so the same file is
never stored twice. It parses the PDF with paperminer and saves the paper and its references. It
records the paper's own DOI only when one is printed on the first page. DOIs in a
bibliography that starts on page one are skipped.

## Matching

[`matching.py`](../src/monograph/matching.py) decides which references point to the same work. A
reference resolves to a library paper by the first of these that succeeds:

1. Its DOI equals the paper's DOI.
2. Its normalised title equals the paper's normalised title (titles of at least three words).
3. Its raw text contains the paper's normalised title (titles of at least five words).

References to works outside the library are grouped by DOI, or by normalised title when there is no
DOI.

The whole library is relinked whenever a paper is added or removed. Links are therefore correct
whatever order papers arrive in.

## Graph and ranking

[`graph.py`](../src/monograph/graph.py) builds the citation graph: library papers, plus outside works
cited by several of them. It also ranks related papers. Each shared reference scores 1. A direct
citation in either direction scores 3.

## Web UI

[`web/`](../web) holds the React and TypeScript UI, built with Vite. `npm run dev` proxies `/api` to a
running `monograph serve`.

## Limitations

Parsing quality is whatever paperminer achieves on a layout. Two-column conference and journal papers
work well. Scanned PDFs have no text layer and yield nothing.
