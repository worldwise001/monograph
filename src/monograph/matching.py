"""Recognise when a reference cites a paper that is in the library, and when two references cite the same work.

Identity is decided in this order:

1. the same DOI (case-insensitive);
2. the same normalised title (lowercase, punctuation and accents removed), for titles of three words or more;
3. the library paper's normalised title appearing inside the reference's raw text, for titles of five words
   or more. This catches references whose title field the parser split badly.

Links are recomputed for the whole library after every change. That keeps them consistent when a paper is
added (older papers may cite it) or removed (references to it must be unlinked), and is cheap at personal
library sizes.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from paperminer.text import normalize_for_match
from sqlalchemy import select
from sqlalchemy.orm import Session

from monograph.models import Paper, Reference

MIN_TITLE_WORDS = 3
MIN_CONTAINED_TITLE_WORDS = 5


def doi_key(doi: str | None) -> str | None:
    """Return the identity key for a DOI.

    Args:
        doi: A DOI such as ``10.1145/1234.5678``, or None.

    Returns:
        ``"doi:<lowercased doi>"``, or None when there is no DOI.
    """
    return f"doi:{doi.strip().lower()}" if doi and doi.strip() else None


def title_key(title: str | None) -> str | None:
    """Return the identity key for a title, if it is long enough to identify a work.

    Args:
        title: A title, or None.

    Returns:
        ``"title:<normalised title>"``, or None for missing or very short titles.
    """
    normalized = normalize_for_match(title) if title else ""
    return f"title:{normalized}" if len(normalized.split()) >= MIN_TITLE_WORDS else None


def reference_key(doi: str | None, title: str | None) -> str | None:
    """Return the key that groups references to the same cited work: DOI first, title otherwise.

    Args:
        doi: The reference's DOI, if parsed.
        title: The reference's title, if parsed.

    Returns:
        The grouping key, or None when the reference cannot be identified.
    """
    return doi_key(doi) or title_key(title)


@dataclass
class LibraryIndex:
    """Lookup tables from identity keys to library paper ids.

    Attributes:
        by_doi: DOI key to paper id.
        by_title: Title key to paper id.
        contained: ``(normalised title, paper id)`` pairs for raw-text containment, longest titles first.
    """

    by_doi: dict[str, int]
    by_title: dict[str, int]
    contained: list[tuple[str, int]]

    @classmethod
    def build(cls, papers: Iterable[Paper]) -> "LibraryIndex":
        """Index library papers by DOI and title.

        Args:
            papers: The library's papers.

        Returns:
            The index.
        """
        index = cls({}, {}, [])
        for paper in papers:
            if key := doi_key(paper.doi):
                index.by_doi.setdefault(key, paper.id)
            if key := title_key(paper.title):
                index.by_title.setdefault(key, paper.id)
            normalized = normalize_for_match(paper.title or "")
            if len(normalized.split()) >= MIN_CONTAINED_TITLE_WORDS:
                index.contained.append((normalized, paper.id))
        index.contained.sort(key=lambda item: -len(item[0]))
        return index

    def match(self, reference: Reference) -> int | None:
        """Return the id of the library paper a reference cites, if any.

        Args:
            reference: The reference to resolve.

        Returns:
            The matching paper id, or None.
        """
        for key, table in ((doi_key(reference.doi), self.by_doi), (title_key(reference.title), self.by_title)):
            if key and key in table:
                return table[key]
        raw = f" {normalize_for_match(reference.raw)} "
        return next((paper_id for title, paper_id in self.contained if f" {title} " in raw), None)


def relink(session: Session) -> int:
    """Recompute every reference's ``match_key`` and ``matched_paper_id`` across the whole library.

    A paper never matches its own references.

    Args:
        session: An open session; changes are flushed but not committed.

    Returns:
        How many references are linked to a library paper.
    """
    index = LibraryIndex.build(session.scalars(select(Paper)))
    linked = 0
    for reference in session.scalars(select(Reference)):
        reference.match_key = reference_key(reference.doi, reference.title)
        match = index.match(reference)
        reference.matched_paper_id = match if match != reference.paper_id else None
        linked += reference.matched_paper_id is not None
    session.flush()
    return linked
