/** Shorten an author list for display: "A", "A and B", or "A et al.". */
export function authorList(authors: string[]): string {
  if (authors.length <= 2) return authors.join(" and ");
  return `${authors[0] ?? ""} et al.`;
}

/** A paper's display title, falling back to its file name. */
export function displayTitle(paper: { title: string | null; filename: string }): string {
  return paper.title ?? paper.filename;
}

/** Pluralise a count: plural(1, "reference") is "1 reference", plural(2, ...) "2 references". */
export function plural(count: number, noun: string): string {
  return `${count} ${noun}${count === 1 ? "" : "s"}`;
}
