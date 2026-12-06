"""Relationships between papers: the citation graph and per-paper relatedness.

Two kinds of relationship come out of parsed references:

* **direct citation**: paper A's bibliography contains paper B, and both are in the library;
* **shared references** (bibliographic coupling): A and B both cite the same outside work. The more works
  they share, the more closely related they are.
"""

from collections import defaultdict
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from monograph.models import Paper, Reference


@dataclass
class Node:
    """A graph node: a library paper, or an outside work cited by several library papers.

    Attributes:
        id: ``"paper:<id>"`` or ``"work:<match key>"``.
        kind: ``"paper"`` or ``"work"``.
        label: Title to display.
        paper_id: The library paper id (papers only).
        citations: How many library papers cite this node.
    """

    id: str
    kind: str
    label: str
    paper_id: int | None = None
    citations: int = 0


@dataclass
class Edge:
    """A citation from a library paper to another node.

    Attributes:
        source: Citing node id (always a paper).
        target: Cited node id.
        weight: In-text citation count, at least 1.
    """

    source: str
    target: str
    weight: int


@dataclass
class Graph:
    """Nodes and edges of the library's citation graph.

    Attributes:
        nodes: Papers and shared outside works.
        edges: Citations between them.
    """

    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)


@dataclass
class Related:
    """How one library paper relates to another.

    Attributes:
        paper: The other paper.
        shared: Number of outside works both papers cite.
        cites: Whether the paper in question cites ``paper``.
        cited_by: Whether ``paper`` cites the paper in question.
    """

    paper: Paper
    shared: int = 0
    cites: bool = False
    cited_by: bool = False

    @property
    def score(self) -> int:
        """Ranking score: each shared work counts 1, a direct citation either way counts 3.

        Returns:
            The score.
        """
        return self.shared + 3 * (self.cites + self.cited_by)


def _work_label(references: list[Reference]) -> str:
    """Pick a display label for an outside work from the references that cite it.

    Args:
        references: References sharing one match key (at least one).

    Returns:
        The first parsed title, else the start of the first raw entry.
    """
    titled = next((reference.title for reference in references if reference.title), None)
    return titled or references[0].raw[:80]


def _add_work_nodes(graph: Graph, by_work: dict[str, list[Reference]], min_shared: int) -> None:
    """Add outside works cited by enough library papers, with their citation edges.

    Args:
        graph: The graph to extend.
        by_work: Unmatched references grouped by match key.
        min_shared: Minimum number of citing library papers for a work to appear.
    """
    for key, references in sorted(by_work.items()):
        citing = {reference.paper_id for reference in references}
        if len(citing) >= min_shared:
            graph.nodes.append(Node(f"work:{key}", "work", _work_label(references), citations=len(citing)))
            graph.edges += [Edge(f"paper:{r.paper_id}", f"work:{key}", max(r.cited, 1)) for r in references]


def build_graph(session: Session, min_shared: int = 2) -> Graph:
    """Build the citation graph of the library.

    Every library paper is a node. Outside works become nodes only when at least ``min_shared`` library
    papers cite them, so the graph shows connections rather than every bibliography entry.

    Args:
        session: An open session.
        min_shared: Minimum number of citing library papers for an outside work to appear.

    Returns:
        The graph.
    """
    graph = Graph()
    for paper in session.scalars(select(Paper).order_by(Paper.id)):
        graph.nodes.append(Node(f"paper:{paper.id}", "paper", paper.title or paper.filename, paper.id))
    by_work: dict[str, list[Reference]] = defaultdict(list)
    citing_papers: dict[int | None, set[int]] = defaultdict(set)
    for reference in session.scalars(select(Reference)):
        if reference.matched_paper_id is not None:
            citing_papers[reference.matched_paper_id].add(reference.paper_id)
            graph.edges.append(
                Edge(f"paper:{reference.paper_id}", f"paper:{reference.matched_paper_id}", max(reference.cited, 1))
            )
        elif reference.match_key:
            by_work[reference.match_key].append(reference)
    for node in graph.nodes:
        node.citations = len(citing_papers[node.paper_id])
    _add_work_nodes(graph, by_work, min_shared)
    return graph


def _relation(reference: Reference, paper_id: int, own_works: set[str]) -> tuple[int, str] | None:
    """Say how one reference relates its paper to the paper in question.

    Args:
        reference: Any reference in the library.
        paper_id: The paper in question.
        own_works: Match keys of the outside works the paper in question cites.

    Returns:
        ``(other paper id, "cites" | "cited_by" | "shared")``, or None when unrelated.
    """
    if reference.paper_id == paper_id:
        return None if reference.matched_paper_id is None else (reference.matched_paper_id, "cites")
    if reference.matched_paper_id == paper_id:
        return reference.paper_id, "cited_by"
    if reference.match_key in own_works:
        return reference.paper_id, "shared"
    return None


def related_papers(session: Session, paper_id: int) -> list[Related]:
    """Rank the other library papers by how closely they relate to one paper.

    Args:
        session: An open session.
        paper_id: The paper in question.

    Returns:
        Related papers with a positive score, best first.
    """
    references = list(session.scalars(select(Reference)))
    own_works = {
        r.match_key for r in references if r.paper_id == paper_id and r.match_key and r.matched_paper_id is None
    }
    related: dict[int, Related] = {}
    shared: dict[int, set[str]] = defaultdict(set)
    for reference in references:
        relation = _relation(reference, paper_id, own_works)
        if relation is None:
            continue
        other_id, kind = relation
        item = related.setdefault(other_id, Related(session.get_one(Paper, other_id)))
        if kind == "shared":
            shared[other_id].add(reference.match_key or "")
        else:
            setattr(item, kind, True)
    for other_id, works in shared.items():
        related[other_id].shared = len(works)
    return sorted(related.values(), key=lambda item: (-item.score, item.paper.id))
