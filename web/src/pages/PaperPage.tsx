import { useCallback } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { deletePaper, getPaper, getRelated, pdfUrl, type PaperDetail, type Reference, type Related } from "../api";
import { authorList, displayTitle, plural } from "../format";
import { Status } from "../Status";
import { useAsync } from "../useAsync";

/** One bibliography entry, linked to the library paper it refers to when there is one. */
function ReferenceItem({ reference }: { reference: Reference }) {
  const doi = reference.doi && (
    <a href={`https://doi.org/${reference.doi}`} target="_blank" rel="noreferrer">
      doi
    </a>
  );
  return (
    <li>
      {reference.label && <span className="label">[{reference.label}]</span>} {reference.raw} {doi}
      {reference.matched_paper_id !== null && (
        <Link className="badge" to={`/papers/${reference.matched_paper_id}`}>
          in library
        </Link>
      )}
    </li>
  );
}

/** Why a related paper is related, in words. */
export function relationText(item: Related): string {
  const parts: string[] = [];
  if (item.cites) parts.push("cited by this paper");
  if (item.cited_by) parts.push("cites this paper");
  if (item.shared) parts.push(plural(item.shared, "shared reference"));
  return parts.join(" · ");
}

/** Related library papers, best first. */
function RelatedList({ paperId }: { paperId: number }) {
  const related = useAsync(useCallback(() => getRelated(paperId), [paperId]));
  return (
    <Status state={related}>
      {(items) =>
        items.length === 0 ? (
          <p className="muted">No related papers in the library yet.</p>
        ) : (
          <ul className="papers">
            {items.map((item) => (
              <li key={item.paper.id}>
                <Link to={`/papers/${item.paper.id}`}>{displayTitle(item.paper)}</Link>
                <span className="muted">{relationText(item)}</span>
              </li>
            ))}
          </ul>
        )
      }
    </Status>
  );
}

/** Title block, abstract, sections and references of a paper. */
function PaperBody({ paper, onDelete }: { paper: PaperDetail; onDelete: () => void }) {
  return (
    <article>
      <h1>{displayTitle(paper)}</h1>
      <p className="muted">
        {authorList(paper.authors)} · {plural(paper.pages, "page")}
        {paper.doi && ` · doi:${paper.doi}`} · <a href={pdfUrl(paper.id)}>PDF</a> ·{" "}
        <button type="button" className="link" onClick={onDelete}>
          Remove
        </button>
      </p>
      {paper.abstract && (
        <>
          <h2>Abstract</h2>
          <p>{paper.abstract}</p>
        </>
      )}
      {paper.keywords.length > 0 && <p className="muted">Keywords: {paper.keywords.join(", ")}</p>}
      <h2>Related papers</h2>
      <RelatedList paperId={paper.id} />
      {paper.sections.map((section, index) => (
        <details key={index}>
          <summary>{[section.number, section.heading].filter(Boolean).join(" ")}</summary>
          {section.paragraphs.map((paragraph, number) => (
            <p key={number}>{paragraph}</p>
          ))}
        </details>
      ))}
      <h2>References ({paper.references.length})</h2>
      <ol className="references">
        {paper.references.map((reference) => (
          <ReferenceItem key={reference.position} reference={reference} />
        ))}
      </ol>
    </article>
  );
}

/** A paper's page, at /papers/:id. */
export function PaperPage() {
  const paperId = Number(useParams().id);
  const navigate = useNavigate();
  const paper = useAsync(useCallback(() => getPaper(paperId), [paperId]));

  async function remove() {
    if (!window.confirm("Remove this paper from the library?")) return;
    await deletePaper(paperId);
    void navigate("/");
  }

  return (
    <Status state={paper}>
      {(data) => (
        <PaperBody
          paper={data}
          onDelete={() => {
            void remove();
          }}
        />
      )}
    </Status>
  );
}
