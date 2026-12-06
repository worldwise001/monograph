"""Unit tests for reference identity and library linking."""

from sqlalchemy.orm import Session

from monograph.matching import LibraryIndex, doi_key, reference_key, relink, title_key
from monograph.models import Paper, Reference


def test_keys() -> None:
    assert doi_key(" 10.1145/ABC.1 ") == "doi:10.1145/abc.1"
    assert doi_key(None) is None and doi_key("  ") is None
    assert title_key("Parsing with Derivatives!") == "title:parsing with derivatives"
    assert title_key("Short title") is None and title_key(None) is None
    assert reference_key("10.1/x", "Some Long Title Here") == "doi:10.1/x"
    assert reference_key(None, "Some Long Title Here") == "title:some long title here"


def _paper(paper_id: int, title: str, doi: str | None = None) -> Paper:
    return Paper(id=paper_id, sha256=str(paper_id), filename=f"{paper_id}.pdf", title=title, doi=doi)


def test_index_matches_by_doi_title_and_containment() -> None:
    index = LibraryIndex.build(
        [
            _paper(1, "Foundations of Widget Analysis for Practitioners", "10.5555/A"),
            _paper(2, "Gadget Theory Explained"),
            _paper(3, "Tiny"),
        ]
    )
    assert index.match(Reference(raw="x", doi="10.5555/a")) == 1
    assert index.match(Reference(raw="x", title="Gadget theory, explained.")) == 2
    garbled = Reference(raw="A. Author. Foundations of Widget Analysis for Practitioners. Conf.", title="A")
    assert index.match(garbled) == 1
    assert index.match(Reference(raw="Tiny", title="Tiny")) is None
    assert index.match(Reference(raw="nothing matches")) is None


def test_relink_never_matches_own_paper(session: Session) -> None:
    paper = _paper(1, "Gadget Theory Explained in Depth")
    paper.references = [Reference(position=0, raw="r", title="Gadget Theory Explained in Depth")]
    other = _paper(2, "Another Paper About Gadgets")
    other.references = [Reference(position=0, raw="r", title="Gadget theory explained in depth")]
    session.add_all([paper, other])
    session.flush()
    assert relink(session) == 1
    assert paper.references[0].matched_paper_id is None
    assert other.references[0].matched_paper_id == 1
    assert other.references[0].match_key == "title:gadget theory explained in depth"
