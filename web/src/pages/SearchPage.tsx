import { useState, type SyntheticEvent } from "react";

import { searchWorks, type SearchResult, type SortOrder } from "../api";
import { authorList } from "../format";

/** Search CrossRef for published work, at /search. */
export function SearchPage() {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<SortOrder>("relevance");
  const [result, setResult] = useState<SearchResult>();
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function submit(event: SyntheticEvent) {
    event.preventDefault();
    setBusy(true);
    try {
      setResult(await searchWorks(query, sort));
      setError(undefined);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h1>Search publications</h1>
      <form className="search" onSubmit={(event) => void submit(event)}>
        <input
          type="search"
          required
          placeholder="Title words, authors, venue…"
          value={query}
          aria-label="Search text"
          onChange={(event) => {
            setQuery(event.target.value);
          }}
        />
        <select
          value={sort}
          aria-label="Sort by"
          onChange={(event) => {
            setSort(event.target.value as SortOrder);
          }}
        >
          <option value="relevance">Relevance</option>
          <option value="published">Newest</option>
          <option value="citations">Most cited</option>
        </select>
        <button type="submit" disabled={busy}>
          Search
        </button>
      </form>
      {error && <p className="error">{error}</p>}
      {result && (
        <>
          <p className="muted">{result.total.toLocaleString()} matches</p>
          <ul className="papers">
            {result.items.map((work) => (
              <li key={work.doi}>
                <a href={work.url ?? `https://doi.org/${work.doi}`} target="_blank" rel="noreferrer">
                  {work.title || work.doi}
                </a>
                <span className="muted">
                  {[authorList(work.authors), work.venue, work.year, `cited ${work.citations}×`]
                    .filter(Boolean)
                    .join(" · ")}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
