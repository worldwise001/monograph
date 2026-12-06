"""Tests for adding and removing PDFs, against generated papers."""

from pathlib import Path

import pytest
from paperminer.extract import Line
from sqlalchemy.orm import Session

from monograph.library import NotAPdfError, add_pdf, delete_paper, first_page_doi, list_papers
from tests.conftest import TITLES


def test_add_parses_and_stores(session: Session, tmp_path: Path, pdfs: dict[str, Path]) -> None:
    paper, created = add_pdf(session, tmp_path, pdfs["a"].read_bytes(), "a.pdf")
    assert created
    assert paper.title == TITLES["a"]
    assert paper.authors == ["Ada Author", "Bob Writer"]
    assert paper.doi == "10.5555/widget.found.2020"
    assert paper.sections[0]["heading"] == "Introduction"
    assert [ref.label for ref in paper.references] == ["1", "2", "3"]
    assert (tmp_path / f"{paper.sha256}.pdf").read_bytes() == pdfs["a"].read_bytes()


def test_duplicate_upload_returns_existing(session: Session, tmp_path: Path, pdfs: dict[str, Path]) -> None:
    first, _ = add_pdf(session, tmp_path, pdfs["a"].read_bytes(), "a.pdf")
    again, created = add_pdf(session, tmp_path, pdfs["a"].read_bytes(), "renamed.pdf")
    assert not created and again.id == first.id
    assert len(list_papers(session)) == 1


def test_rejects_non_pdf(session: Session, tmp_path: Path) -> None:
    with pytest.raises(NotAPdfError):
        add_pdf(session, tmp_path, b"hello", "notes.txt")


def test_links_and_unlinks_across_papers(session: Session, tmp_path: Path, pdfs: dict[str, Path]) -> None:
    a, _ = add_pdf(session, tmp_path, pdfs["a"].read_bytes(), "a.pdf")
    b, _ = add_pdf(session, tmp_path, pdfs["b"].read_bytes(), "b.pdf")
    c, _ = add_pdf(session, tmp_path, pdfs["c"].read_bytes(), "c.pdf")
    assert b.references[0].matched_paper_id == a.id  # by title
    assert c.references[0].matched_paper_id == a.id  # by the DOI printed on A's first page
    assert b.doi is None and c.doi is None  # DOIs in their bibliographies are not their own
    assert [paper.id for paper in list_papers(session)] == [c.id, b.id, a.id]

    assert delete_paper(session, tmp_path, a.id)
    assert b.references[0].matched_paper_id is None
    assert not (tmp_path / f"{a.sha256}.pdf").exists()
    assert not delete_paper(session, tmp_path, a.id)


def test_first_page_doi_skips_references_and_later_pages() -> None:
    def line(text: str, page: int = 0, role: str = "") -> Line:
        made = Line(page, 0, 0, 0, 1, 1, text, "F", 10, 612, 792)
        made.role = role
        return made

    assert (
        first_page_doi([line("[1] cited doi:10.1111/cited", role="reference"), line("doi:10.2222/own.")])
        == "10.2222/own"
    )
    assert first_page_doi([line("no doi"), line("doi:10.3333/later", page=1)]) is None
