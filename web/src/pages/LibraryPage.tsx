import { useState, type ChangeEvent, type DragEvent } from "react";
import { Link } from "react-router-dom";

import { listPapers, uploadPaper } from "../api";
import { authorList, displayTitle, plural } from "../format";
import { Status } from "../Status";
import { useAsync } from "../useAsync";

/** The library: every paper, newest first, and an upload area for adding PDFs. */
export function LibraryPage() {
  const papers = useAsync(listPapers);
  const [messages, setMessages] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);

  async function upload(files: File[]) {
    const results: string[] = [];
    for (const file of files) {
      try {
        const paper = await uploadPaper(file);
        results.push(`Added “${displayTitle(paper)}”`);
      } catch (error) {
        results.push(`${file.name}: ${error instanceof Error ? error.message : String(error)}`);
      }
    }
    setMessages(results);
    papers.reload();
  }

  function onDrop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    void upload(Array.from(event.dataTransfer.files));
  }

  function onPick(event: ChangeEvent<HTMLInputElement>) {
    void upload(Array.from(event.target.files ?? []));
    event.target.value = "";
  }

  return (
    <section>
      <h1>Library</h1>
      <label
        className={dragging ? "dropzone dragging" : "dropzone"}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => {
          setDragging(false);
        }}
        onDrop={onDrop}
      >
        Drop PDFs here or <u>choose files</u>
        <input type="file" accept="application/pdf,.pdf" multiple hidden onChange={onPick} aria-label="Upload PDFs" />
      </label>
      {messages.length > 0 && (
        <ul className="messages">
          {messages.map((message) => (
            <li key={message}>{message}</li>
          ))}
        </ul>
      )}
      <Status state={papers}>
        {(items) =>
          items.length === 0 ? (
            <p className="muted">No papers yet. Add some PDFs to start.</p>
          ) : (
            <ul className="papers">
              {items.map((paper) => (
                <li key={paper.id}>
                  <Link to={`/papers/${paper.id}`}>{displayTitle(paper)}</Link>
                  <span className="muted">
                    {authorList(paper.authors)} · {plural(paper.pages, "page")} ·{" "}
                    {plural(paper.reference_count, "reference")}
                  </span>
                </li>
              ))}
            </ul>
          )
        }
      </Status>
    </section>
  );
}
