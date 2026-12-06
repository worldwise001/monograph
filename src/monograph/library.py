"""Adding, listing and removing papers: PDF in, parsed paper and linked references out."""

import hashlib
import re
from dataclasses import asdict
from pathlib import Path

from paperminer.classify import REFERENCE, classify
from paperminer.extract import Line, extract_lines
from paperminer.layout import reading_order
from paperminer.parser import assemble
from sqlalchemy import select
from sqlalchemy.orm import Session

from monograph.matching import relink
from monograph.models import Paper, Reference

DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)


class NotAPdfError(ValueError):
    """Raised when uploaded bytes are not a PDF."""


def first_page_doi(lines: list[Line]) -> str | None:
    """Find the paper's own DOI, which publishers print on the first page.

    Bibliography lines are skipped: on a short paper the references can start on page one, and their DOIs
    belong to the cited works, not to this paper.

    Args:
        lines: Classified lines in reading order.

    Returns:
        The first DOI on page one outside the bibliography, without trailing punctuation, or None.
    """
    for line in lines:
        if line.page > 0:
            break
        match = DOI.search(line.text) if line.role != REFERENCE else None
        if match:
            return match[1].rstrip(".,;)")
    return None


def _build_paper(digest: str, filename: str, pdf_path: Path) -> Paper:
    """Parse a stored PDF into an unsaved Paper with its references.

    Args:
        digest: SHA-256 of the PDF.
        filename: The name the user uploaded the file under.
        pdf_path: Where the PDF is stored.

    Returns:
        The new paper, not yet added to a session.
    """
    classification = classify(reading_order(extract_lines(pdf_path)))
    parsed = assemble(classification)
    lines = classification.lines
    paper = Paper(
        sha256=digest,
        filename=filename,
        title=parsed.title,
        authors=parsed.authors,
        abstract=parsed.abstract,
        keywords=parsed.keywords,
        doi=first_page_doi(lines),
        pages=parsed.pages,
        sections=[asdict(section) for section in parsed.sections],
    )
    paper.references = [
        Reference(
            position=position,
            raw=ref.raw,
            label=ref.label,
            title=ref.title,
            authors=ref.authors,
            venue=ref.venue,
            year=ref.year,
            doi=ref.doi,
            url=ref.url,
            cited=ref.cited,
        )
        for position, ref in enumerate(parsed.references)
    ]
    return paper


def add_pdf(session: Session, pdf_dir: Path, data: bytes, filename: str) -> tuple[Paper, bool]:
    """Store, parse and save a PDF, then relink the library.

    Uploading the same bytes twice returns the existing paper instead of a duplicate.

    Args:
        session: An open session; committed on success.
        pdf_dir: Directory where PDFs are stored by hash.
        data: The PDF bytes.
        filename: The original file name, for display.

    Returns:
        ``(paper, created)``; ``created`` is False when the PDF was already in the library.

    Raises:
        NotAPdfError: When the bytes are not a PDF.
    """
    digest = hashlib.sha256(data).hexdigest()
    existing = session.scalar(select(Paper).where(Paper.sha256 == digest))
    if existing is not None:
        return existing, False
    if not data.startswith(b"%PDF"):
        raise NotAPdfError(f"{filename} is not a PDF")
    pdf_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = pdf_dir / f"{digest}.pdf"
    pdf_path.write_bytes(data)
    paper = _build_paper(digest, filename, pdf_path)
    session.add(paper)
    session.flush()
    relink(session)
    session.commit()
    return paper, True


def delete_paper(session: Session, pdf_dir: Path, paper_id: int) -> bool:
    """Remove a paper, its references and its stored PDF, then relink the library.

    Args:
        session: An open session; committed on success.
        pdf_dir: Directory where PDFs are stored by hash.
        paper_id: The paper to remove.

    Returns:
        True when the paper existed.
    """
    paper = session.get(Paper, paper_id)
    if paper is None:
        return False
    (pdf_dir / f"{paper.sha256}.pdf").unlink(missing_ok=True)
    session.delete(paper)
    session.flush()
    relink(session)
    session.commit()
    return True


def list_papers(session: Session) -> list[Paper]:
    """Return every paper in the library, newest first.

    Args:
        session: An open session.

    Returns:
        The papers.
    """
    return list(session.scalars(select(Paper).order_by(Paper.added_at.desc(), Paper.id.desc())))
