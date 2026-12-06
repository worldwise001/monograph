"""Tests for the citation graph and relatedness ranking."""

from pathlib import Path

from sqlalchemy.orm import Session

from monograph.graph import Related, build_graph, related_papers
from monograph.library import add_pdf
from monograph.models import Paper


def _library(session: Session, tmp_path: Path, pdfs: dict[str, Path]) -> list[Paper]:
    return [add_pdf(session, tmp_path, pdfs[key].read_bytes(), f"{key}.pdf")[0] for key in "abc"]


def test_graph_nodes_and_edges(session: Session, tmp_path: Path, pdfs: dict[str, Path]) -> None:
    a, b, c = _library(session, tmp_path, pdfs)
    graph = build_graph(session)
    assert [(node.id, node.kind, node.citations) for node in graph.nodes] == [
        (f"paper:{a.id}", "paper", 2),
        (f"paper:{b.id}", "paper", 0),
        (f"paper:{c.id}", "paper", 0),
        ("work:doi:10.5555/measure.2018", "work", 2),
        ("work:title:gadget theory a survey of methods and open problems", "work", 2),
    ]
    assert graph.nodes[3].label == "Measuring widgets at scale"
    edges = {(edge.source, edge.target) for edge in graph.edges}
    assert (f"paper:{b.id}", f"paper:{a.id}") in edges and (f"paper:{c.id}", f"paper:{a.id}") in edges
    assert len(graph.edges) == 6
    everything = build_graph(session, min_shared=1)
    assert len([node for node in everything.nodes if node.kind == "work"]) == 4  # + sprockets + alpine flora


def test_related_ranking(session: Session, tmp_path: Path, pdfs: dict[str, Path]) -> None:
    a, b, c = _library(session, tmp_path, pdfs)
    ranked = related_papers(session, a.id)
    assert [(item.paper.id, item.shared, item.cites, item.cited_by, item.score) for item in ranked] == [
        (b.id, 2, False, True, 5),
        (c.id, 0, False, True, 3),
    ]
    from_b = related_papers(session, b.id)
    assert [(item.paper.id, item.cites, item.shared) for item in from_b] == [(a.id, True, 2)]
    assert Related(a).score == 0


def test_work_label_falls_back_to_raw(session: Session) -> None:
    from monograph.models import Reference

    for paper_id in (1, 2):
        paper = Paper(id=paper_id, sha256=str(paper_id), filename="f.pdf", title=f"Paper number {paper_id}")
        paper.references = [Reference(position=0, raw="An entry without a parsed title", doi="10.9/raw")]
        session.add(paper)
    session.flush()
    from monograph.matching import relink

    relink(session)
    works = [node for node in build_graph(session).nodes if node.kind == "work"]
    assert [node.label for node in works] == ["An entry without a parsed title"]
